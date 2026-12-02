"""Complete the frozen public projection with the shared map and observable combat prefix."""
import subprocess,shutil
from survey import *
DEST=assets.resolve("engine-builds/"+NAME+"-context")
CTX=DEST/"target/release/rep4a1.exe"
def build():
    engine=DEST/"engine"
    shutil.copytree(BUILD/"engine",engine,dirs_exist_ok=True)
    src=engine/"src/bin/collect.rs"
    replace(src,'        let mut callback_lock=None;', '        let mut callback_lock=None; let mut public_map=Value::Null;')
    replace(src,'            if witness && survey {detailed.last_mut().unwrap()["run_public"]=json!(v.run);}',
        '''            if witness && survey {
                if steps==0{public_map=json!(v.map);}
                let step=detailed.last_mut().unwrap();
                step["run_public"]=json!(v.run);step["history"]=json!(v.history);
            }''')
    replace(src,'        if survey {row["measured"]','        row["public_map"]=public_map;\n        if survey {row["measured"]')
    replace(engine/"src/setup.rs","CharacterId::Ironclad, 10,",
            'CharacterId::Ironclad, if std::env::var_os("REP9D1_A0_CONTEXT").is_some(){0}else{10},')
    infra=REPO.parent/"infra3a-tools";bins=next((infra/"build-rustup/toolchains").glob("*/bin"))
    env=dict(os.environ,PATH=str(bins)+os.pathsep+os.environ["PATH"],CARGO_HOME=str(infra/"build-cargo"),CARGO_TARGET_DIR=str(DEST/"target"),
             CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob("*gcc.exe"))))
    subprocess.run([bins/"cargo.exe","--config",infra/"local.toml","build","--offline","--release","--features","rep3-probe","--bin","rep4a1","--manifest-path",engine/"Cargo.toml"],env=env,check=True)
def collect(source):
    from candidates import task
    if source not in ("natural","historical"):raise ValueError(source)
    roots=gz(OUT/(source+".json.gz"))
    with workers(exe=CTX,scratch=OUT) as w:
        for p in ("learning","validation"):
            ss=sorted([s for s in roots if s["part"]==p],key=lambda s:(s["kind"],s["world"]))
            folder=OUT/"prefixes"/p;folder.mkdir(parents=True,exist_ok=True)
            for off in range(0,len(ss),8):
                block=ss[off:off+8];jobs=[task(s,"A",0) for s in block]
                saved={}
                for s,j,row in zip(block,jobs,run(w,jobs),strict=True):
                    cards=row["cards"];menus=row["menus"];n=len(j["script"]);events=[];path=[]
                    assert row["script_hits"]==n
                    for i,st in enumerate(row["detail"][:n]):
                        parts=st["events"]
                        if i==n-1:parts=parts[:j["restore_c"]["ordinal"]+1]
                        path.append(dict(board=expanded(st["board"],cards),legal=menus[st["full_menu"]],actor_menu=menus[st["menu"]],
                            physical=st["physical"],action=st["action"],native=st["native"],key=st["key"],history=st["history"],events=parts))
                    if n:
                        c=j["restore_c"];matches=[e for i,e in row["boundaries"] if i==n-1 and e["draw"]>=0]
                        raw=matches[c["ordinal"]];assert dict(raw,board=expanded(raw["board"],cards))==c["state"]
                    saved[str(s["world"])]=dict(map=row["public_map"],combat_prefix=path,anchor=s["anchor"])
                zipout(folder/(source+"-%04d.json.gz"%(off//8)),saved)
if __name__=="__main__":
    if sys.argv[1]=="build":build()
    else:collect(sys.argv[1])
