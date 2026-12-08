"""Make two isolated native builds, retaining the normal collect and proof paths."""
from pathlib import Path
import shutil

from paths20 import BUILD, HERE, OUT, ROUTE, open_pin, pin, read, save, sha
from build21 import change, compile_native


def entry(code, proof):
    anchor = "        let mut frame = d.observe();"
    hook = """
        let mut outer_root=Value::Null;
        if let Some(tape)=job["outer_inspect"].as_array() {
            let checked=spire_engine::outer_build::inspect(d,tape)
                .unwrap_or_else(|e|json!({"status":"UnsupportedEntry","reason":e}));
            report.push(json!({"outer_inspect":checked,"search_log":[]}));
            continue;
        }
        if job["outer_query"].is_object() {
            let prefix=job["outer_battle_prefix"].as_array().map_or(&[][..],|a|a.as_slice());
            match spire_engine::outer_build::prepare(d,&job["outer_query"],prefix) {
                Ok((new,new_frame,root)) => {d=new;frame=new_frame;outer_root=root;},
                Err(reason) => {
                    report.push(json!({"status":"UnsupportedEntry","reason":reason,"search_log":[]}));
                    continue;
                }
            }
        }
"""
    code=change(code,anchor,anchor+hook)
    if proof:
        code=change(code,'            report.push(paired::verify(&mut d,frame,tape,job["chance_first_c"]==true));',
            '''            let mut replay=paired::verify(&mut d,frame,tape,job["chance_first_c"]==true);
            if job["outer_query"].is_object() {
                replay["outer_root"]=outer_root;
                if job["chance_first_c"]!=true {
                    let end=d.observe();
                    replay["outer_after"]=spire_engine::outer_build::inventory(d.environment(),&end);
                }
            }
            report.push(replay);''')
        return code
    code=change(code,'        let practice = task == "C";',
                     '        let practice = task == "C";\n        let outer_battle = job["outer_query"].is_object();')
    code=change(code,'            let fight_end=practice && ended;',
                     '            let fight_end=(practice || outer_battle) && ended;')
    code=change(code,'        episode["search_log"]=Value::Array(menu_log); episode["settled"]=Value::Array(settled);',
        '''        episode["search_log"]=Value::Array(menu_log); episode["settled"]=Value::Array(settled);
        if outer_battle {
            episode["outer_root"]=outer_root;
            episode["outer_after"]=spire_engine::outer_build::inventory(d.environment(),&frame);
        }''')
    return code


def build(role):
    if role=="collector":
        prior=read(ROUTE/"build.json")["binary"]
        source=open_pin(read(ROUTE/"build.json")["source"]).parents[2]
    else:
        prior=read(ROUTE/"cached-proof-build.json")["binary"]
        source=BUILD.parent/"rep18-chance-2.2/cached-proof"
    previous=open_pin(prior)
    root=BUILD/role
    attempt=1
    while root.exists():
        attempt+=1
        root=BUILD/f"{role}-{attempt}"
    shutil.copytree(source,root)
    collector=root/"src/bin/collect.rs"
    collector.write_bytes(entry(collector.read_text("utf8"),role=="proof").encode("utf8"))
    lib=root/"src/lib.rs"
    with lib.open("ab") as f:
        f.write(b"\npub mod outer_build;\n")
    module=root/"src/outer_build.rs"
    module.write_bytes((HERE/"entry20.rs").read_text("utf-8-sig").encode("utf8"))
    cargo=root/"Cargo.toml"
    name=f"rep20_outer_{role}"
    original=previous.stem if role=="collector" else "rep18_chance22_cached_proof"
    cargo.write_bytes(change(cargo.read_text("utf8"),f'name="{original}"',f'name="{name}"').encode("utf8"))
    output=compile_native(cargo,name,4,BUILD/"collector-target")
    save(OUT/f"native-{role}.json",dict(binary=pin(output),source=pin(collector),entry=pin(module),
         prior=prior,recipe=sha(HERE/"build20.py"),attempt=attempt))


if __name__=="__main__":
    import sys
    build(sys.argv[1])
