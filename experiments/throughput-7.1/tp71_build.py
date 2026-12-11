"""Build the isolated exact queue executor and O96 counters over frozen X."""
from argparse import ArgumentParser
from pathlib import Path
import os
from runpy import run_path
import shutil
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.with_name("throughput-6")))
from tp6_config import ASSET,FLOOR,open_pin,pin,read,save,now
sys.path.insert(0,str(HERE.with_name("throughput-4")))
from build21 import compile_native

_overlay_helpers=run_path(str(HERE.with_name("throughput-4")/"build.py"))
once,rewrite=(_overlay_helpers[key] for key in ("once","rewrite"))

ROOT=ASSET/"experiment-logs/throughput-7.1"
OLD=ROOT.with_name("throughput-6")
BINARY="rep_tp71_pool"


def overlay(code):
    def edit(old,new):
        nonlocal code
        code=once(code,old,new)
    edit('#[path="tp6_actor.rs"] mod tp6_actor;','#[path="tp6_actor.rs"] mod tp6_actor;\n#[path="tp71_meter.rs"] mod tp71;')
    edit('let mut profile = ChanceClock::default();','''let mut profile = ChanceClock::default();
        let tp71_profile = job["perf21_search"]==true && tp71::trace_enabled() && live.is_none();
        let tp71_queue_profile = job["perf21_search"]==true && live.is_none();
        let mut tp71_roots = Vec::new();''')
    edit('let mut ledger=Ledger::default();','''let tp71_admit = tp71::queue_enabled() && outer_battle && live.is_none()
            && task=="A" && !train && !witness && !harvest && !assisted && !audit_capture && audit_at.is_none()
            && job["eval"]==true && job["open"]==true && job["search"]==true
            && job["force"].is_null() && job["audit_force"].is_null() && job["script"].is_null()
            && job["practice_build"].is_null() && !job["restore_c"].is_object()
            && ["audit_menu","detail","labels","observed","mechanism_policy","aux_only","chance_events",
                "one_step","sample"].iter().all(|flag| job[*flag]!=true);
        let mut ledger=Ledger::default();''')
    edit('            let encode_timer=Instant::now();\n            let s = enc.encode(v, a);','''            let queued_action = combat.then(|| queued.front().copied()).flatten();
            let meter_queue = tp71_queue_profile && queued_action.is_some();
            let fast_tick = meter_queue.then(tp71::cycles);
            let fast = tp71_admit && queued_action.is_some_and(|action| action < v.menu.len() && v.masked!=Some(action));
            let mut native;
            let record=!combat && fork.is_none() && job["record"]==true;
            let mut opts=Value::Null;
            let (p,g,pred,idx,key,measured,projections,baseline) = if fast {
                native=queued.pop_front().unwrap();
                if let Some(tick)=fast_tick {
                    perf21::external("tp71_queue_fast_cycles",tp71::cycles()-tick);
                    perf21::external("tp71_queue_skipped",1);
                }
                (Packed::default(),Graph::default(),None,0,String::new(),false,None,native)
            } else {
            if meter_queue {
                perf21::external("tp71_queue_reference",1);
                if tp71_admit { perf21::external("tp71_queue_fallback",1); }
            }
            let encode_cycles=meter_queue.then(tp71::cycles);
            let encode_timer=Instant::now();
            let s = enc.encode(v, a);''')
    edit('            let other=outside_policy.as_ref().filter(|_|!combat);','''            if let Some(tick)=encode_cycles {perf21::external("tp71_queue_encode_cycles",tp71::cycles()-tick);}
            let graph_cycles=meter_queue.then(tp71::cycles);
            let other=outside_policy.as_ref().filter(|_|!combat);''')
    edit('            let temp=job["temperature"].as_f64().unwrap_or(1.) as f32;', '''            if let Some(tick)=graph_cycles {perf21::external("tp71_queue_graph_cycles",tp71::cycles()-tick);}
            let temp=job["temperature"].as_f64().unwrap_or(1.) as f32;''')
    edit('            let actor_timer=Instant::now();','''            let forward_cycles=meter_queue.then(tp71::cycles);
            let actor_timer=Instant::now();''')
    edit('            profile.actor_calls+=1;', '''            profile.actor_calls+=1;
            if let Some(tick)=forward_cycles {perf21::external("tp71_queue_forward_cycles",tp71::cycles()-tick); }''')
    edit('            let best = (0..pred.logits.len())','''            let ranking_cycles=meter_queue.then(tp71::cycles);
            let best = (0..pred.logits.len())''')
    edit('''        let baseline=p.actions[idx][2] as usize;
        let record=!combat && fork.is_none() && job["record"]==true;''','''        let baseline=p.actions[idx][2] as usize;
        if let Some(tick)=ranking_cycles {perf21::external("tp71_queue_select_cycles",tp71::cycles()-tick);}''')
    edit('        let mut native=baseline;\n        let mut opts=Value::Null;','        native=baseline;')
    edit('''                let out=open_plan(&d,a,f,r,net,&ranked,salt,job["transition_limit"].as_u64().unwrap_or(32) as usize,
                                  memo.as_mut(),physical.as_mut());''','''                let mut process=tp71_profile.then(tp71::SearchTrace::default);
                let before=tp71_profile.then(|| (super::pool::cpu_ns(),tp71::cycles(),
                    perf21::current("actor_calls"),perf21::current("tp2_forward_calls")));
                let out=open_plan(&d,a,f,r,net,&ranked,salt,job["transition_limit"].as_u64().unwrap_or(32) as usize,
                                  memo.as_mut(),physical.as_mut(),process.as_mut());
                if let Some((ns,ticks,encodes,forwards))=before {
                    tp71_roots.push(tp71::root(steps,v.combat,v.masked,process.unwrap(),
                        super::pool::cpu_ns()-ns,tp71::cycles()-ticks,
                        perf21::current("actor_calls")-encodes,perf21::current("tp2_forward_calls")-forwards));
                }''')
    edit('''        let binding_timer=Instant::now();''','''        (p,g,Some(pred),idx,key,measured,projections,baseline)
        };
        let binding_timer=Instant::now();''')
    code=code.replace('let idx=p.actions.iter().position(|a|a[2] as usize==native).unwrap_or_else(||{assert!(job["eval"]==true && job["open"]==true);idx});',
                      'let idx=if fast {0} else {p.actions.iter().position(|a|a[2] as usize==native).unwrap_or_else(||{assert!(job["eval"]==true && job["open"]==true);idx})};',1)
    edit('''            if job["detail"]==true {
                let menus:''','''            if job["detail"]==true {
                let pred=pred.as_ref().expect("detail needs reference Actor");
                let menus:''')
    edit('''            if witness {
                let menu:Vec<_>=p.actions''','''            if witness {
                let pred=pred.as_ref().expect("witness needs reference Actor");
                let menu:Vec<_>=p.actions''')
    edit('''            if train && job["eval"]!=true {
                write_frame(''','''            if train && job["eval"]!=true {
                let pred=pred.as_ref().expect("training needs reference Actor");
                write_frame(''')
    edit('        if chance_events { episode["chance_events"]=json!(action_events); }',
         '''        if tp71_profile { episode["tp71_root_trace"]=json!(tp71_roots); }
        if chance_events { episode["chance_events"]=json!(action_events); }''')
    edit('mut physical:Option<&mut tp6_physical::Audit>)->OpenMenu{',
         'mut physical:Option<&mut tp6_physical::Audit>, mut process:Option<&mut tp71::SearchTrace>)->OpenMenu{')
    edit('out.prefixes.push(json!({"prefix":&actions[..actions.len()-1]',
         'if let Some(trace)=process.as_deref_mut(){trace.barrier_at.push(out.transitions);}out.prefixes.push(json!({"prefix":&actions[..actions.len()-1]')
    edit('if equivalent{out.duplicates+=1;continue}',
         'if equivalent{out.duplicates+=1;if let Some(trace)=process.as_deref_mut(){trace.duplicate_at.push(out.transitions);}continue}')
    edit('exact.push(state);out.choices.push(','''if let Some(trace)=process.as_deref_mut(){trace.admitted_at.push(out.transitions);}
            exact.push(state);out.choices.push(''')
    return code


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--build",default="native-v1")
    args=cli.parse_args()
    assert args.build.isascii() and args.build.replace("-","").isalnum()
    assert shutil.disk_usage(ASSET).free>=FLOOR+1_500_000_000
    out=ROOT/args.build
    manifest=open_pin(read(OLD/"frozen-plan.json")["candidate"])
    for ref in read(manifest)["source"]:
        open_pin(ref)
    out.mkdir(parents=True,exist_ok=False)
    save(out/"build-start.json",dict(time=now().isoformat(),parent=pin(manifest),pid=os.getpid()))
    dest=out/"source"
    shutil.copytree(manifest.parent/"source",dest)
    rewrite(dest/"Cargo.toml",lambda text:once(text,'name="rep_tp6_pool"',f'name="{BINARY}"'))
    src=dest/"src"
    rewrite(src/"bin/collect.rs",overlay)
    rewrite(src/"bin/pool.rs",lambda text:once(text,"fn cpu_ns() -> u64","pub(super) fn cpu_ns() -> u64"))
    rewrite(src/"perf21_clock.rs",lambda text:text+'''
pub fn current(key: &'static str) -> u64 {
    COUNTS.with_borrow(|c| c[key].as_u64().unwrap_or(0))
}
''')
    shutil.copyfile(HERE/"tp71_meter.rs",src/"bin/tp71_meter.rs")
    built=compile_native(dest/"Cargo.toml",BINARY,4,ROOT/"cargo-target")
    binary=out/built.name
    shutil.copyfile(built,binary)
    save(out/"artifact.json",dict(binary=pin(binary),parent=pin(manifest),finished=now().isoformat(),
        source=[pin(f) for f in sorted(dest.rglob("*")) if f.is_file()]))


if __name__=="__main__":
    main()
