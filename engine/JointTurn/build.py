"""Build a research-only binary on the unchanged REP-12A.1 rules source."""
from common import *
import shutil
BASE=ASSET/"engine-builds/rep12b-cached-v1"
def subst(text,a,b):
    assert text.count(a)==1,(a,text.count(a))
    return text.replace(a,b)
def build():
    e=BUILD/"engine"
    shutil.copytree(BASE/"engine",e,dirs_exist_ok=True)
    p=e/"Cargo.toml";p.write_text(subst(p.read_text(),'name="rep12b"','name="rep12d"'))
    env_source=e/"src/environment.rs"
    env_source.write_text(env_source.read_text()+"\nimpl Environment {\n"+(HERE/"forecast.rs").read_text()+"\n}\n")
    p=e/"src/bin/collect.rs";s=p.read_text()
    # Archived trajectories invoke teacher_worlds, which emits a complete public board for each decision.
    s=subst(s,'if combat{\n                rows.push(json!([step,floor,v.combat.unwrap().round,native,night_obs(&d,v)]));',
        'if combat{\n                rows.push(json!([step,floor,v.combat.unwrap().round,native,full_obs(&d,v,true)]));')
    if (HERE/"search.rs").is_file():
        s=subst(s,'if job["combo"]==true && combat && queued.is_empty()', '''if job["rep12d"].is_string() && combat && queued.is_empty() && steps>=job["night_forced_steps"].as_u64().unwrap_or(0) as usize {
            revised_dispatch(&d,v,a,f,r,net,&p,&pred.logits,job,steps,&mut queued,&mut expected,&mut menu_log);
        } else if job["combo"]==true && combat && queued.is_empty()''')
        s+='\n'+(HERE/"search.rs").read_text()
    s+='\n'+(HERE/"observe.rs").read_text()
    p.write_text(s)
    tools=REPO.parent/"infra3a-tools";bins=next((tools/"build-rustup/toolchains").glob("*/bin"))
    env=dict(os.environ,PATH=str(bins)+os.pathsep+os.environ["PATH"],CARGO_HOME=str(tools/"build-cargo"),CARGO_TARGET_DIR=str(BUILD/"target"),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob("*gcc.exe"))))
    subprocess.run([bins/"cargo.exe","--config",tools/"local.toml","build","--offline","--release","-j","8","--features","rep3-probe","--bin","rep12d","--manifest-path",e/"Cargo.toml"],env=env,check=True)
if __name__=="__main__":build()
