"""Instrumentation-only worker built under a distinct Cargo binary name."""
from build import *
def main():
    dst=WORK/"profile-engine"
    if not dst.exists():shutil.copytree(ENGINE,dst)
    with (dst/"Cargo.toml").open("w",encoding="utf8") as f:
        f.write((ENGINE/"Cargo.toml").read_text(encoding="utf8")+'\n[[bin]]\nname="rep6prof"\npath="src/bin/rep6prof.rs"\nrequired-features=["rep3-probe"]\n')
    shutil.copyfile(ENGINE/"src/bin/rep4a1.rs",dst/"src/bin/rep6prof.rs")
    code=(ENGINE/"src/bin/collect.rs").read_text(encoding="utf8")
    code=once(code,"let mut detailed=vec![];","let mut cpu=[0u64;3]; let mut detailed=vec![];")
    code=once(code,"let s = enc.encode(v, a);","let c=std::time::Instant::now(); let s = enc.encode(v, a);")
    code=once(code,"let pred=net.1.borrow_mut().run_phase(&p,&g,!combat","cpu[0]+=c.elapsed().as_nanos() as u64; let c=std::time::Instant::now(); let pred=net.1.borrow_mut().run_phase(&p,&g,!combat")
    code=once(code,'if job["audit_menu"]==true {menus.push','cpu[1]+=c.elapsed().as_nanos() as u64; if job["audit_menu"]==true {menus.push')
    code=once(code,"let next = match d.step","let c=std::time::Instant::now(); let next = match d.step")
    code=once(code,"fingerprint = fingerprint.rotate_left","cpu[2]+=c.elapsed().as_nanos() as u64;fingerprint = fingerprint.rotate_left")
    code=once(code,'report.push(row);','row["profile_ns"]=json!(cpu);report.push(row);')
    code=once(code,'detailed.push(json!({"board":v.combat,','''let legal:Vec<_>=v.menu.iter().enumerate().filter(|(i,_)|Some(*i)!=v.masked)
                    .map(|(i,a)|json!([i,format!("{a:?}")])).collect();
                detailed.push(json!({"all_legal":legal,"board":v.combat,''')
    (dst/"src/bin/collect.rs").write_text(code,encoding="utf8")
    tools=ROOT/"infra3a-tools";bindir=next((tools/"build-rustup/toolchains").glob("*/bin"))
    linker=next((tools/"build-rustup/toolchains").rglob("*gcc.exe"))
    env=dict(os.environ,PATH=str(bindir)+os.pathsep+os.environ["PATH"],CARGO_HOME=str(tools/"build-cargo"),
             CARGO_TARGET_DIR=str(WORK/"target"),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(linker))
    subprocess.run([bindir/"cargo.exe","--config",str(tools/"local.toml"),"build","--offline","--release","--features","rep3-probe","--bin","rep6prof","--manifest-path",str(dst/"Cargo.toml")],env=env,check=True)
if __name__=="__main__":main()
