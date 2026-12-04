"""Observation bridges for crossing frozen heads and schedulers in diagnostic-only builds."""
from common import *
import shutil
CROSS=ASSET/"engine-builds/rep12d-cross-diagnostic-v1"
CROSS_EXE=CROSS/"target/release/rep12d_cross.exe"
def build():
    target=CROSS/"engine"
    shutil.copytree(BUILD/"engine",target,dirs_exist_ok=True)
    manifest=target/"Cargo.toml"
    s=manifest.read_text();assert 'name="rep12d"' in s
    manifest.write_text(s.replace('name="rep12d"','name="rep12d_cross"'))
    src=target/"src/bin/collect.rs"
    text=src.read_text()
    marker='println!("{}",json!({"organize":obs,"explore_key":key}));'
    assert text.count(marker)==1
    text=text.replace(marker,'''if job["cross_actor"]==true {
        println!("{}",json!({"organize":obs,"explore_key":key,"full_organization":full_obs(&d,v,false)}));
    }else{println!("{}",json!({"organize":obs,"explore_key":key}));}''')
    marker='let mut base=night_obs(d,v);'
    assert text.count(marker)==1
    text=text.replace(marker,'''let mut base=night_obs(d,v);
    let mut legacy=base.clone();
    legacy.as_object_mut().unwrap().remove("uids");
    legacy.as_object_mut().unwrap().remove("enemy_ids");''')
    marker='m.insert("deck".into(),json!(v.run.deck));'
    assert text.count(marker)==1
    text=text.replace(marker,marker+'m.insert("legacy".into(),legacy);')
    src.write_text(text)
    tools=REPO.parent/"infra3a-tools";bins=next((tools/"build-rustup/toolchains").glob("*/bin"))
    env=dict(os.environ,PATH=str(bins)+os.pathsep+os.environ["PATH"],CARGO_HOME=str(tools/"build-cargo"),CARGO_TARGET_DIR=str(CROSS/"target"),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob("*gcc.exe"))))
    subprocess.run([bins/"cargo.exe","--config",tools/"local.toml","build","--offline","--release","-j","8","--features","rep3-probe","--bin","rep12d_cross","--manifest-path",target/"Cargo.toml"],env=env,check=True)
if __name__=="__main__":build()
