"""Replay the entity policy's native choices through the independently frozen FW5 reward path."""
import hashlib
import os
import shutil
import struct
import subprocess
import json
import numpy as np
from pathlib import Path
from ppo import WORK,REPO,EXE,EXP,call,episodes,COMBAT
from credit import read
from verify import save

def build():
    core=REPO.parent/"fw5-build/spire-engine/src/bin"
    root=WORK/"reward-audit";src=root/"src";src.mkdir(exist_ok=True,parents=True)
    data=(core/"fw5.rs").read_text(encoding="utf8")
    golden=json.loads((REPO/"experiments/m1-core-fw5/runtime.json").read_bytes())
    assert hashlib.sha256((core/"fw5.rs").read_bytes()).hexdigest()==golden["src/bin/fw5.rs"]
    # The frozen collector keeps its own observation, mask, step, reward and raw ledger.
    # Replace only actor selection, accepting the native choice from the test episode.
    for old,new in [('struct Job {seed:u32','struct Job {forced: Vec<usize>, seed:u32'),
                    ('let actor_idx=idx;','let idx=indices.iter().position(|&k|k==job.forced[acts.len()]).unwrap(); let actor_idx=idx;')]:
        assert data.count(old)==1;data=data.replace(old,new)
    (src/"main.rs").write_text(data,encoding="utf8")
    # Replay the two retained REP-2 boss trajectories with the unmodified new
    # collection/reward code, injecting the same native menu choices in tests only.
    shutil.copyfile(REPO/"engine/Capacity/early_reward.rs",src/"early_reward.rs")
    collector=(Path(__file__).with_name("collect.rs")).read_text(encoding="utf8")
    mark="let native = frame.native_index(idx).unwrap();"
    assert collector.count(mark)==1
    override='let ix=job["forced"][steps].as_u64().unwrap() as i32; let idx=p.actions.iter().position(|row|row[2]==ix).unwrap(); '
    (src/"boss_collect.rs").write_text(collector.replace(mark,override+mark),encoding="utf8")
    harness=Path(__file__).with_name("probe.rs").read_text(encoding="utf8").split("fn stats(")[0]
    harness=harness.replace("mod fixtures;","").replace("mod witness;","").replace("mod collect;",'#[path="boss_collect.rs"] mod collect;')
    harness+='fn main(){let arg=std::env::args().nth(1).unwrap();let w=Path::new(&arg);let a=Assets::load();let f=Features::frozen(&a);let r=Rules::load();let m=Policy::load(w,"P2",&f,&r);collect::run(&a,&f,&r,&m,w,&read_json(&w.join("boss.json")));}'
    (src/"boss.rs").write_text(harness,encoding="utf8")
    for name in ["fw4_features.inc","fw4_rest.inc"]:shutil.copyfile(core/name,src/name)
    (root/"Cargo.toml").write_text(f'''[package]
name="rep3b-credit-audit"
version="0.1.0"
edition="2021"
[[bin]]
name="rep3b-credit-audit"
path="src/main.rs"
[[bin]]
name="rep3b-boss-replay"
path="src/boss.rs"
[dependencies]
spire-engine={{path="{(WORK/'engine').as_posix()}"}}
sts2-core={{path="{(REPO.parent/'fw5-build/crates/sts2-core').as_posix()}"}}
rand="0.8"
serde={{version="1",features=["derive"]}}
serde_json="1"
[profile.release]
opt-level=2
codegen-units=16
''',encoding="utf8")
    subprocess.run(["cargo","--config",str(REPO.parent/"infra3a-tools/local.toml"),"build","--offline","--release","-j","1","--manifest-path",str(root/"Cargo.toml")],check=True)
    return Path(os.environ["CARGO_TARGET_DIR"])/"release/rep3b-credit-audit.exe"
def main():
    exe=build()
    work=WORK/"audit-episodes";work.mkdir(exist_ok=True)
    for f in ("weights.bin","extra.bin"):shutil.copyfile(WORK/"P2"/f,work/f)
    ds=json.loads((WORK/"dataset.json").read_bytes());mask=np.array([r[1] for r in ds["rows"]])
    seeds=range(91500000,91500032)
    jobs=[dict(seed=s,rng=s+73,sample=True) for s in seeds]
    outcomes=call(work,"P2",jobs)
    training=episodes(work,outcomes,mask);valid=[r for r in outcomes if r["valid"]]
    boss=json.loads((EXP/"boss-replay.json").read_bytes())
    save(work/"boss.json",boss)
    subprocess.run([exe.with_name("rep3b-boss-replay.exe"),work],check=True)
    group=json.loads((work/"episodes.json").read_bytes())
    assert all(r["valid"] and r["boss"]==b["boss"] for r,b in zip(group,boss))
    training.extend(episodes(work,group,mask));valid.extend(group)
    audits=[];pos=0
    for row in valid:
        n=row["steps"]
        ids=[int(d[1].act[d[4],2]) for d in training[pos:pos+n]]
        audits.append(dict(seed=row["seed"],rng=1,task="A",prefix=[],mode="sample",contract="repair",forced=ids))
        pos+=n
    assert pos==len(training);save(work/"forced.json",audits)
    zero=work/"neutral.bin";zero.write_bytes(bytes((8192*40+3*40+1)*4))
    stream=work/"legacy.bin"
    result=subprocess.run([exe,zero,work/"forced.json",stream],capture_output=True,check=True)
    replay=[json.loads(line) for line in result.stdout.splitlines()]
    for actual,old,job in zip(valid,replay,audits):
        assert actual["status"]==old["status"] and actual["floor"]==old["floor"] and actual["pass"]==old["boss_pass"]
        assert old["actions"]==job["forced"] and abs(sum(old["components"])-actual["reward"])<1e-4
    raw=bytearray(stream.read_bytes());off=0;pos=0
    for row in valid:
        n,practice=struct.unpack_from("<IB",raw,off);off+=5;assert not practice and n==row["steps"]
        for _ in range(n):
            ns,na,idx,_,_,reward=struct.unpack_from("<3H3f",raw,off);d=training[pos];pos+=1
            assert reward==d[7] and idx==d[4] and na==d[1].m
            struct.pack_into("<f",raw,off+10,d[6]);off+=18+2*ns
            for _ in range(na):
                k,=struct.unpack_from("<H",raw,off);off+=6+2*k
    assert off==len(raw);path=work/"with_values.bin";path.write_bytes(raw)
    ref=read(path,1.,[("A",r["steps"]) for r in valid],"outside")
    assert all((d[0][0]==COMBAT)==(r[0][0]==COMBAT) for d,r in zip(training,ref))
    err=max(abs(d[8]-r[8]) for d,r in zip(training,ref));assert err<1e-7
    save(EXP/"credit-audit.json",dict(first_seed=seeds.start,unselected_attempts=len(seeds),fixed_boss_replays=len(boss),valid_replayed=len(valid),decisions=len(ref),
         outside=int(sum(d[0][0]!=COMBAT for d in ref)),boss_encounters=sum(len(r["boss"]) for r in valid),
         reward_max_error=0,advantage_max_error=err,matched_native_actions=len(ref),source=hashlib.sha256((REPO.parent/"fw5-build/spire-engine/src/bin/fw5.rs").read_bytes()).hexdigest()))
if __name__=="__main__":main()
