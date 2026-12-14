"""Versioned entry adapters on immutable TP8 sources, no core or search change."""
from os0_env import *

# Exact outside policy path used at SmithCard, without running a future battle.
SMITH = '''
        if let Some(tape)=job["os0_smith"].as_array() {
            let (driver,observed)=spire_engine::outer_build::os0_replay(d,tape).unwrap();
            let v=observed.view();
            assert!(v.combat.is_none() && v.run.act==2 && v.run.floor==30);
            let mut encoder=Encoder::default();
            let state=encoder.encode(v,a);
            let packed=prepare(&state,a,f);
            let pol=outside_policy.as_ref().expect("REP-5");
            let graph=pol.graph(&state,&packed,r);
            let pred=tp4_main_actor(pol,&packed,&graph,true,1.,false);
            let best=(0..pred.logits.len()).reduce(|i,j|if pred.logits[j]>pred.logits[i]{j}else{i}).unwrap();
            let native=packed.actions[best][2] as usize;
            report.push(json!({"os0_action":native, "legal":format!("{:?}",v.menu[native]),
                "source":spire_engine::outer_build::inventory(driver.environment(),&observed),
                "search_log":[]}));
            continue;
        }
'''


def transform(tree,mode):
    proof=mode=="s"
    src=tree/"src"
    path=src/"outer_build.rs"
    text=path.read_text("utf8")
    origin='    let source = q["prefix"].as_array().ok_or("source_prefix")?;' if proof else '    let (driver,frame)=replay(driver,q["prefix"].as_array().ok_or("source_prefix")?)?;'
    text=once(text,origin,'''    let driver=if let Some(origin)=os0_origin(q)?{Driver::new(origin)}else{driver};
'''+origin)
    anchor='    if q["tp8_natural"] == true {'
    replay="perf21_replay_battle" if proof else "replay"
    stage='''    if q["os0_move"].is_number() {
        let (driver,_,root)=os0_move(driver,frame,q)?;
        let (driver,frame)=REPLAY(driver,prefix)?;
        return Ok((driver,frame,root));
    }
'''
    text=once(text,anchor,stage.replace("REPLAY",replay)+anchor)
    path.write_bytes((text+"\n"+(HERE/"os0_move.rs").read_text("utf8")).encode())
    if proof:
        path=src/"bin/perf21_proof.rs"
        text=once(path.read_text("utf8"),"crate::ancestor::recover(seed, query, window)?",
            "crate::ancestor::recover(outer_build::os0_origin(query)?.unwrap_or(seed), query, window)?")
    else:
        path=src/"bin/collect.rs"
        anchor='        if let Some(tape)=job["outer_inspect"].as_array() {'
        text=once(path.read_text("utf8"),anchor,SMITH+anchor)
    path.write_bytes(text.encode())


def build(mode,tag):
    safe()
    upstream=TP8/MODELS[mode]
    manifest=read(upstream/"artifact.json")
    for ref in (manifest["binary"],*manifest["source"]):
        open_pin(ref)
    target=ROOT/(tag+mode)
    src=target/"source"
    shutil.copytree(upstream/"source",src)
    transform(src,mode)
    binary="rep_tp8_pool" if mode=="q" else "rep_tp8_proof"
    exe=compile_native(src/"Cargo.toml",binary,4,ROOT/"cargo-target")
    dest=target/exe.name
    shutil.copyfile(exe,dest)
    save(target/"artifact.json",dict(binary=pin(dest),parent=pin(upstream/"artifact.json"),
         source=[pin(f) for f in sorted(src.rglob("*")) if f.is_file()],
         adapter=sha256((HERE/"os0_move.rs").read_bytes()).hexdigest()))
    print(mode,pin(dest),flush=True)


if __name__=="__main__":
    for kind in sys.argv[2]:
        build(kind,sys.argv[1])
