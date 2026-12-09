"""Matched Act I/II O96 timing on the same independently proven natural runs."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import shutil
import sys
from time import perf_counter

from act2_entry import HERE, named_run, open_pin, pin, read, save
from act2_build import write
from build21 import change, compile_native


def build(output, parent):
    sys.path.append(str(HERE.with_name("m1-rep-21-perf-1")))
    from native_build import search_collect, search_frame

    old=named_run(parent)
    upstream=read(old/"artifact.json")
    open_pin(upstream["binary"])
    tree=output/"source"
    shutil.copytree(old/"source",tree)
    cargo=tree/"Cargo.toml"
    name="rep22_act2_profile"
    write(cargo,change(cargo.read_text("utf8"),'name="rep22_act2_0"',f'name="{name}"'))
    src=tree/"src"
    collect=src/"bin/collect.rs"
    text=search_collect(collect.read_text("utf8"))
    text=change(text,"        let mut act2_fallbacks = Vec::new();",
        "        let mut act2_fallbacks = Vec::new();\n        let mut act_profiles:Vec<Value> = Vec::new();")
    text=change(text,"                perf21::set_active(false);",'''                perf21::set_active(false);
                if job["perf21_search"]==true {
                    let mut root=perf21::take();
                    root["act"]=json!(v.run.act);
                    root["step"]=json!(steps);
                    root["public_state_bytes"]=json!(serde_json::to_vec(&(v.run,v.combat)).unwrap().len());
                    act_profiles.push(root);
                }''')
    text=change(text,'        if job["perf21_search"]==true { episode["perf21_search"]=perf21::take(); }',
        '        if job["perf21_search"]==true { episode["perf21_search"]=json!(act_profiles); }')
    text=change(text,"    let g=net.graph(&local,&p,r);\n    drop(encode);",'''    perf21::count("actor_packed_bytes",p.bytes() as u64);
    let g=net.graph(&local,&p,r);
    drop(encode);''')
    write(collect,text)
    frame=src/"entity_input/frame.rs"
    write(frame,search_frame(frame.read_text("utf8")))
    clock=src/"perf21_clock.rs"
    shutil.copyfile(HERE.with_name("m1-rep-21-perf-1")/"native_clock.rs",clock)
    lib=src/"lib.rs"
    write(lib,lib.read_text("utf8")+"\npub mod perf21_clock;\n")
    executable=compile_native(cargo,name,4,output/"target")
    save(output/"artifact.json",dict(binary=pin(executable),upstream=upstream["binary"],act2_proof=upstream["act2_proof"],
        source=[pin(p) for p in (cargo,collect,frame,clock,lib)],sphere=upstream["sphere"]))


def work(request):
    import act2_play
    from native22 import digest

    seed,mode=request
    x=act2_play.LAB.cross_act(seed,act2_play.ARMS["Legacy-A2"],chance=True,match_legacy=False,profile=mode)
    assert x["verified"],x.get("error")
    world=x["world"]
    parts={}
    for row in world.get("perf21_search",()):
        act=str(row["act"])
        parts.setdefault(act,Counter()).update({k:v for k,v in row.items() if k not in ("act","step")})
    signature=digest(act2_play.without_times({k:world[k] for k in
                    ("tape","settled","search_log","ov_end","act2_milestones")}))
    return dict(seed=seed,status=x["status"],search=parts,seconds=x["service_s"],signature=signature,
                root_meters=world.get("perf21_search",[]))


def run(output,native,pilot,count="16",workers="6"):
    from act2_play import initialize

    artifact=read(named_run(native)/"artifact.json")
    old=read(named_run(pilot)/"plan.json")
    seeds=old["seeds"][:int(count)]
    binary=open_pin(artifact["binary"])
    proof=open_pin(artifact["act2_proof"]["binary"])
    save(output/"plan.json",dict(artifact=artifact,seeds=seeds,workers=int(workers),arm="Legacy-A2"))
    with ProcessPoolExecutor(max_workers=int(workers),initializer=initialize,initargs=(output,binary,proof)) as pool:
        results=[]
        for mode in (False,True):
            began=perf_counter()
            rows=list(pool.map(work,[(seed,mode) for seed in seeds]))
            results.append(dict(window_s=perf_counter()-began,rows=rows))
    off,on=results
    assert [r["signature"] for r in off["rows"]]==[r["signature"] for r in on["rows"]]
    measurements={}
    for row in on["rows"]:
        for act,phase in row["search"].items():
            measurements.setdefault(act,Counter()).update(phase)
    raw=output/"root-clocks.json.gz"
    save(raw,[dict(seed=row["seed"],roots=row.pop("root_meters")) for row in on["rows"]])
    for batch in results:
        for row in batch["rows"]:
            row.pop("root_meters",None)
    save(output/"result.json",dict(verified=len(seeds),measurements=measurements,off=off,on=on,raw=pin(raw)))
