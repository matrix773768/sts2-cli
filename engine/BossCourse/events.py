"""Replay the raw damage ledger using the engine's existing thread-local post-hit observer."""
import shutil
import subprocess
import time
from collections import defaultdict
from common import *
from native import edit
from replay import episode,script
from library import GROUPS
EVENT_BUILD=assets.resolve("engine-builds/rep9b-events-v1")
EVENT_EXE=EVENT_BUILD/"target/release/rep4a1.exe"

def build():
    engine=EVENT_BUILD/"engine"
    shutil.copytree(BUILD/"engine",engine,dirs_exist_ok=True)
    collect=engine/"src/bin/collect.rs"
    # Keep original sampled training collector compatibility as well as new greedy world generation.
    edit(collect,'(job["eval"] == true && task == "A"','((train || job["eval"] == true) && task == "A"')
    edit(collect,'fn boundary(s:', '''thread_local! {static EVENT_PARTS:std::cell::RefCell<Vec<Value>>=const{std::cell::RefCell::new(Vec::new())};}
fn event_part(label:i32){
    use sts2_core::damage_trace as tr;
    if !tr::armed(){return}
    assert_eq!(tr::dropped(),0);
    let rows:Vec<_>=tr::take().into_iter().map(|x|json!([x.target_uid,x.target_id,x.hp_before,x.hp_after,x.blocked,x.dealer,x.source,x.turn])).collect();
    EVENT_PARTS.with(|b|b.borrow_mut().push(json!([label,rows])));
}
fn boundary(s:''')
    edit(collect,'    let ids:Vec<_>=s.enemy_uids','    event_part(draw);\n    let ids:Vec<_>=s.enemy_uids')
    edit(collect,'            let step_result=d.step(&frame,local);','''            let events=job["effect_events"]==true;
            if events {assert!(witness);sts2_core::damage_trace::set_armed(true);}
            let step_result=d.step(&frame,local);
            if events{
                event_part(-2);sts2_core::damage_trace::set_armed(false);
                detailed.last_mut().unwrap()["events"]=EVENT_PARTS.with(|b|json!(std::mem::take(&mut *b.borrow_mut())));
            }''')
    infra=REPO.parent/"infra3a-tools";binpath=next((infra/"build-rustup/toolchains").glob("*/bin"))
    env=dict(os.environ,PATH=str(binpath)+os.pathsep+os.environ["PATH"],CARGO_HOME=str(infra/"build-cargo"),
             CARGO_TARGET_DIR=str(EVENT_BUILD/"target"),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(binpath.parent.rglob("*gcc.exe"))))
    subprocess.run([binpath/"cargo.exe","--config",infra/"local.toml","build","--offline","--release",
                    "--features","rep3-probe","--bin","rep4a1","--manifest-path",engine/"Cargo.toml"],env=env,check=True)

def collect():
    roots={r["id"]:r for r in read(WORK/"course-roots.json.gz")}
    costs={};exe_id=assets.sha(EVENT_EXE)
    for group in GROUPS:
        tick=time.monotonic();rows=read(WORK/("attempts-"+group+".json.gz"))["attempts"]
        # Score and replay recorded decisions from the same public menus only. The event buffer
        # is enabled inside d.step, after inference and after physical binding.
        with pool("latest","post-hit-"+group,exe=EVENT_EXE) as workers:
            for off in range(0,len(rows),8):
                eps=[episode(r["id"]) for r in rows[off:off+8]]
                tasks=[]
                for ep in eps:
                    p=ep["policy"]
                    j=fight(roots[ep["root"]],p["pct"],p["rng"],witness=True,effect_events=True)
                    j.update(script=script(ep,len(ep["steps"])),prune=False)
                    tasks.append(j)
                for ep,out in zip(eps,run(workers,tasks)):
                    n=len(ep["steps"])
                    assert out["script_hits"]==n and out["steps"]==n and out["actions_hash"]==ep["hash"] and out["reward"]==ep["reward"]
                    breaks=defaultdict(list)
                    for k,c in ep["boundaries"]:breaks[k].append(c["draw"])
                    events=[s["events"] for s in out["detail"]]
                    for k,parts in enumerate(events):
                        assert [label for label,rows in parts]==breaks[k]+[-2]
                    write(WORK/"events"/(ep["id"]+".json.gz"),dict(native=exe_id,episode=ep["id"],steps=events))
        costs[group]=time.monotonic()-tick;print(group,len(rows),costs[group],flush=True)
    write(WORK/"event-cost.json.gz",costs)

if __name__=="__main__":
    if sys.argv[1]=="build":build()
    else:collect()
