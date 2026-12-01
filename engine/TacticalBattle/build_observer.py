"""Read-only episode instrumentation for internal donor continuations and run confirmation."""
from build_worker import ROOT,ENGINE,WORK,once
import os
import shutil
import subprocess

OBS=WORK/"observer-engine"
def main():
    if not OBS.exists():shutil.copytree(ENGINE,OBS)
    manifest=(ENGINE/"Cargo.toml").read_text(encoding="utf8")
    (OBS/"Cargo.toml").write_text(once(manifest,"name='rep4a1'","name='rep6b_observer'"),encoding="utf8")
    p="src/bin/collect.rs"
    s=(ENGINE/p).read_text(encoding="utf8")
    s=once(s,'train && task == "A" && job.get("prefix").is_none()','train && task == "A" && (job.get("prefix").is_none() || job["donor"]==true)')
    s=once(s,'let mut facts=vec![];','let mut facts=vec![];let mut fights=vec![];let mut entry_hp=0;')
    s=once(s,'if harvest {','''entry_hp=hp(v);
                if harvest {''')
    s=once(s,'"enc":id,"room":room,"boss":b','''"enc":id,"room":room,"boss":b,
                        "public":if job["donor"]==true{let mut h=std::collections::hash_map::DefaultHasher::new();
                        use std::hash::{Hash,Hasher};format!("{:?}{:?}",v.combat,v.run.deck).hash(&mut h);format!("{:016x}",h.finish())}else{String::new()}''')
    s=once(s,'let won_stage=if ended','''if ended{fights.push(json!([fight.unwrap().0,encounter.unwrap().0,stage,entry_hp,if death{0}else{hp(v)},!death]));}
            let won_stage=if ended''')
    s=once(s,'row["task"] = json!(task);','row["task"] = json!(task);row["fights"]=json!(fights);')
    (OBS/p).write_text(s,encoding="utf8")
    t=ROOT/"infra3a-tools";bindir=next((t/"build-rustup/toolchains").glob("*/bin"))
    linker=next((t/"build-rustup/toolchains").rglob("*gcc.exe"))
    env=dict(os.environ,PATH=str(bindir)+os.pathsep+os.environ["PATH"],CARGO_HOME=str(t/"build-cargo"),
             CARGO_TARGET_DIR=str(WORK/"target"),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(linker))
    subprocess.run([bindir/"cargo.exe","--config",str(t/"local.toml"),"build","--offline","--release","--features","rep3-probe",
                    "--bin","rep6b_observer","--manifest-path",str(OBS/"Cargo.toml")],env=env,check=True)
if __name__=="__main__":main()
