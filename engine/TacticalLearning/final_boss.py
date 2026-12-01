"""Generate extra final Boss entrances from legal pre-victory continuations of training worlds."""
import gzip
import json
import os
import random
import shutil
import subprocess
import time
from collections import Counter
from contract import ROOT,OUT,HERE,BUILD,assets
from policy import base,parent
from course import groups_for,capacity,OBS,run_jobs,root_key

def anchors(src,dest):
    p=assets.resolve("engine-builds/rep7b-anchors");(p/"src").mkdir(parents=True,exist_ok=True)
    manifest=p/"Cargo.toml";dependency=(BUILD/"engine").as_posix()
    manifest.write_text('[package]\nname="rep7b-anchors"\nversion="0.1.0"\nedition="2021"\n[dependencies]\nserde_json="1"\nspire-engine={path='+json.dumps(dependency)+',features=["rep3-probe"]}\n')
    shutil.copyfile(HERE/"anchors.rs",p/"src/main.rs")
    infra=ROOT/"infra3a-tools";bindir=next((infra/"build-rustup/toolchains").glob("*/bin"))
    env=dict(os.environ,PATH=str(bindir)+os.pathsep+os.environ["PATH"],CARGO_HOME=str(infra/"build-cargo"),
             CARGO_TARGET_DIR=str(p/"target"),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bindir.parent.rglob("*gcc.exe"))))
    subprocess.run([bindir/"cargo.exe","--config",infra/"local.toml","build","--offline","--release","--manifest-path",manifest],env=env,check=True)
    subprocess.run([p/"target/release/rep7b-anchors.exe",src,dest],check=True)

def main(name,budget):
    work=assets.resolve("experiment-logs/"+name);work.mkdir(parents=True,exist_ok=False)
    state=parent()["state"];g=groups_for(state);boss=[r for xs in g["3/boss4"].values() for r in xs]
    all3=[r for xs in g["3/boss3"].values() for r in xs]
    rng=random.Random(710090);begin=time.perf_counter()
    src=work/"sources.json";dest=work/"anchors.json";base.save(src,boss)
    anchors(src,dest)
    starts=base.read(dest);assert starts
    for n in ("capacity.json","capacity.bin"):shutil.copyfile(base.OUTSIDE/n,work/n)
    sha=assets.sha(work/"capacity.bin");w=base.Workers(OBS,base.EXP.parent,work,8)
    seen=set();by_world=Counter();fresh=[];ids={r["id"] for r in boss}
    def jobs(rows):
        return [dict(r,task="A",sample=True,record_roots=True,donor=True,prune=True,temperature=1.5,eval=True,rng=rng.getrandbits(62)) for r in rows]
    def entry(r):
        for _ in range(3):
            rr,_=run_jobs(w,jobs([r]))
            if rr[0].get("entries"):return rr[0]["entries"][0]
        return None
    w.publish();blocked=set();attempts=0;sample_start=time.perf_counter()
    try:
        for i in range(0,len(boss),64):
            xs=boss[i:i+64];rs,_=run_jobs(w,jobs(xs))
            for x,o in zip(xs,rs):
                e=o["entries"][0] if o.get("entries") else entry(x)
                if e is None:blocked.add((x["seed"],x["enc"]));continue
                assert e["pos"]==0 and e["enc"]==x["enc"]
                seen.add((x["seed"],e["enc"],e["public"]))
        while len(fresh)<950 and time.perf_counter()-sample_start<budget:
            xs=[rng.choice(starts if rng.random()<.88 else all3) for _ in range(96)]
            rs,_=run_jobs(w,jobs(xs));attempts+=len(xs)
            for x,o in zip(xs,rs):
                if not o["valid"]:continue
                for e in o.get("entries",[]):
                    if e["boss"]!=4 or not e["pos"]:continue
                    k=(x["seed"],e["enc"],e["public"])
                    if k in seen or k[:2] in blocked or by_world[k[0]]>=64:continue
                    info={f:e[f] for f in ("act","enc","floor","room","boss")}
                    r=base.online_pool.identify(dict(info,seed=k[0],prefix=x["prefix"]+o["tape"][:e["pos"]]),sha)
                    seen.add(k)
                    if r["id"] in ids:continue
                    ids.add(r["id"]);by_world[k[0]]+=1;r.update(donor_parent=x.get("source",x.get("id")),public_signature=e["public"]);fresh.append(r)
        checked=[]
        for i in range(0,len(fresh),64):
            xs=fresh[i:i+64];rs,_=run_jobs(w,jobs(xs))
            for x,o in zip(xs,rs):
                e=o["entries"][0] if o.get("entries") else entry(x)
                if e is None:continue
                assert (e["pos"],e["enc"],e["public"])==(0,x["enc"],x["public_signature"])
                checked.append(x)
    finally:w.close()
    path=work/"entrances.json.gz"
    with gzip.open(path,"xt") as f:json.dump(checked,f,separators=(",",":"))
    base.save(OUT/"course-final.json",dict(file=assets.entry(path),anchors=assets.entry(dest),parent=assets.entry(src),
              frozen=sha,attempts=attempts,seconds=time.perf_counter()-begin,sampling_seconds=time.perf_counter()-sample_start,
              added=len(checked),worlds=len({r["seed"] for r in checked}),max_new_per_world=max(Counter(r["seed"] for r in checked).values(),default=0)))
if __name__=="__main__":
    import sys
    main(sys.argv[1],int(sys.argv[2]))
