"""Diagnostic-only B switches isolate active reveal, deterministic commitment and preflight budget charge."""
from common import *
import shutil
BROOT=ASSET/"engine-builds/rep12d-gate-diagnostic-v1"
BEXE=BROOT/"target/release/rep12d_gate_diag.exe"
def build():
    dest=BROOT/"engine";shutil.copytree(BUILD/"engine",dest,dirs_exist_ok=True)
    p=dest/"Cargo.toml";s=p.read_text();assert 'name="rep12d"' in s;p.write_text(s.replace('name="rep12d"','name="rep12d_gate_diag"'))
    p=dest/"src/bin/collect.rs";s=p.read_text()
    substitutions=[
      ('if contract["commit"].as_u64()==Some(i as u64) {reveal=Some(i);}', 'if contract["commit"].as_u64()==Some(i as u64) && job["diag_no_active"]!=true {reveal=Some(i);}'),
      ('let result=open_plan(d,a,f,r,net,&ranked,salt,limit.saturating_sub(pre.steps));','let plan_limit=if job["diag_no_charge"]==true {limit}else{limit.saturating_sub(pre.steps)};let result=open_plan(d,a,f,r,net,&ranked,salt,plan_limit);'),
      ('let may=contract["commit"].as_u64();','let may=if job["diag_no_commit"]==true{None}else{contract["commit"].as_u64()};'),
      ('}else if !reference {\n        if let Some(i)=contract["commit"]','}else if !reference && job["diag_no_commit"]!=true {\n        if let Some(i)=contract["commit"]')
    ]
    for old,new in substitutions:
        assert old in s,old
        s=s.replace(old,new)
    p.write_text(s)
    tools=REPO.parent/"infra3a-tools";bins=next((tools/"build-rustup/toolchains").glob("*/bin"))
    env=dict(os.environ,PATH=str(bins)+os.pathsep+os.environ["PATH"],CARGO_HOME=str(tools/"build-cargo"),CARGO_TARGET_DIR=str(BROOT/"target"),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob("*gcc.exe"))))
    subprocess.run([bins/"cargo.exe","--config",tools/"local.toml","build","--offline","--release","-j","8","--features","rep3-probe","--bin","rep12d_gate_diag","--manifest-path",dest/"Cargo.toml"],env=env,check=True)
if __name__=="__main__":build()
