"""Observe draw/trigger events, arm at the exact pre-draw callback and stop at its successor."""
import subprocess,shutil
from survey import *
def main():
    source=FROZEN.parents[2];engine=BUILD/"engine";sim=BUILD/"simulation"
    shutil.copytree(source/"engine",engine,dirs_exist_ok=True)
    shutil.copytree(source/"simulation",sim,dirs_exist_ok=True)
    manifest=engine/"Cargo.toml"
    s=manifest.read_text();assert source.as_posix() in s
    manifest.write_text(s.replace(source.as_posix(),BUILD.as_posix()))
    event=sim/"crates/sts2-core/src/event_log.rs"
    replace(event,"    state.combat_log.event_log.recording()","    state.combat_log.event_log.recording() || crate::damage_trace::armed()")
    replace(event,"pub fn record(state: &mut crate::CombatState, entry: EventLogEntry) {",'''thread_local! { pub static SURVEY_EVENTS: std::cell::RefCell<Vec<String>> = const {std::cell::RefCell::new(Vec::new())}; }
pub fn record(state: &mut crate::CombatState, entry: EventLogEntry) {
    if crate::damage_trace::armed(){SURVEY_EVENTS.with(|v|v.borrow_mut().push(format!("{entry:?}")));}
''')
    src=engine/"src/bin/collect.rs"
    replace(src,"fn event_part(label:i32){",'''thread_local! {
      static PENDING:std::cell::RefCell<Value>=const{std::cell::RefCell::new(Value::Null)};
      static COMMITTED:std::cell::RefCell<Option<Value>>=const{std::cell::RefCell::new(None)};
    }
fn event_part(label:i32){''')
    replace(src,"json!([label,rows])","json!([label,rows,sts2_core::event_log::SURVEY_EVENTS.with(|v|std::mem::take(&mut *v.borrow_mut()))])")
    replace(src,"pending.take();","COMMITTED.with(|v| *v.borrow_mut()=Some(PENDING.with(|p|p.borrow().clone())));pending.take();")
    replace(src,"        let mut closed=false;",'''        let mut closed=false;
        let survey=job["survey"]==true;
        PENDING.with(|p|*p.borrow_mut()=job["goal"].clone());
        COMMITTED.with(|v|*v.borrow_mut()=None);
        let start_at_c=job["restore_c"].is_object();
        let mut callback_lock=None;
''')
    replace(src,"            let idx = if train {",'''            let idx = if survey && job["survey_sample"]==true && steps>=begin && !closed {
                let mut p=pred.logits.iter().map(|z|((z-pred.logits[best])/temp).exp()).collect::<Vec<_>>();
                let sum:f32=p.iter().sum();
                for v in &mut p{*v/=sum;}
                let mut u=rng.gen::<f32>();
                p.iter().position(|v|{u-=v;u<0.}).unwrap_or(p.len()-1)
            } else if train {''')
    replace(src,'            if job["restore_c"]["step"]','''            if witness && survey {detailed.last_mut().unwrap()["run_public"]=json!(v.run);}
            if job["restore_c"]["step"]''')
    p=src.read_text(encoding="utf8")
    lo=p.index("            if let Some(dem)=demand {");hi=p.index("            assert!(EXPECT_C.with",lo)
    p=p[:lo]+'''            if survey && (steps>=begin || (start_at_c && steps+1==begin)) && !closed {
                let s=detailed.last_mut().unwrap();
                if let Some(dem)=demand{s["remaining"]=json!(dem);}
                let edges=BOUNDARIES.with(|b|b.borrow().clone());
                let crossing=start_at_c && steps+1==begin;
                let skip=if crossing {job["restore_c"]["ordinal"].as_u64().unwrap() as usize+1}else{0};
                if crossing {
                    let locked=COMMITTED.with(|b|b.borrow_mut().take()).expect("goal not locked before draw");
                    assert_eq!(locked,job["goal"]);callback_lock=Some(json!({"step":steps,"cut":skip-1,"goal":locked}));
                }
                if start_at_c && steps>=begin {assert!(callback_lock.is_some());}
                let before=if crossing{&edges[skip-1]["ids"]}else{&s["enemy_ids"]};
                let live=json!(d.environment().roster_identity().unwrap_or_default());
                for (part,segment) in s["events"].as_array().unwrap().iter().enumerate().skip(skip){
                    let boundary=segment[0].as_i64().unwrap()!=-2;
                    let after=if boundary{&edges[part]["ids"]}else{&live};
                    for hit in segment[1].as_array().unwrap(){
                        let amount=(hit[2].as_i64().unwrap().max(0)-hit[3].as_i64().unwrap().max(0)).max(0);
                        if hit[1]=="rep9d_hp"{loss+=amount;}
                        else if hit[1]!="player" && (before.as_array().unwrap().contains(&hit[0]) ||
                             after.as_array().unwrap().contains(&hit[0])) {damage+=amount;}
                    }
                    if boundary {closed=true;break;}
                }
            }
'''+p[hi:];src.write_text(p,encoding="utf8")
    replace(src,"            frame = next; if measured","""            frame = next;
            if survey && closed && !fight_end {break "CapacityBoundary".into();}
            if measured""")
    replace(src,'        row["prefix_transitions"]','''        if survey {row["measured"]=json!([damage,loss]);row["callback_lock"]=json!(callback_lock);}
        row["prefix_transitions"]''')
    infra=REPO.parent/"infra3a-tools";bins=next((infra/"build-rustup/toolchains").glob("*/bin"))
    env=dict(os.environ,PATH=str(bins)+os.pathsep+os.environ["PATH"],CARGO_HOME=str(infra/"build-cargo"),CARGO_TARGET_DIR=str(BUILD/"target"),
             CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob("*gcc.exe"))))
    subprocess.run([bins/"cargo.exe","--config",infra/"local.toml","build","--offline","--release","--features","rep3-probe","--bin","rep4a1","--manifest-path",manifest],env=env,check=True)
if __name__=="__main__":main()
