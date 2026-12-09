//! Observe a supplied native tape under the frozen ACT2-0 proof runtime.
use serde_json::{json, Value};
use spire_engine::{entity_input::{Driver, Frame}, environment::Outcome, outer_value::snapshot};
use sts2_core::RunAction;

fn hp(frame: &Frame) -> i32 {
    let view = frame.view();
    view.combat.map(|combat| combat.hp).unwrap_or(view.run.hp) as i32
}

fn public(driver: &Driver, frame: &Frame) -> Value {
    let view = frame.view();
    json!({"run":snapshot(driver, frame), "board":view.combat,
           "menu":view.menu.iter().map(|a|format!("{a:?}")).collect::<Vec<_>>(),
           "mask":view.masked, "map_boss":driver.environment().review_visible_boss()})
}

fn replay(job: &Value) -> Value {
    let seed = job["seed"].as_u64().expect("seed") as u32;
    let tape = job["tape"].as_array().expect("physical tape");
    let capture = job["capture"].as_u64().map(|x| x as usize);
    let depth = job["death_roster"].as_bool().unwrap_or(false);
    let until = job["until"].as_u64().map_or(tape.len(), |x| x as usize);
    assert!(until <= tape.len());
    let mut driver = Driver::new(seed);
    let mut frame = driver.observe();
    let mut fingerprint = 0u64;
    let mut previous = None;
    let mut entries = Vec::new();
    let mut settlements = Vec::new();
    let mut steps = Vec::new();
    let mut reward_faces = Vec::new();
    let mut opening = Value::Null;
    let mut ending = Value::Null;
    let mut maps = serde_json::Map::new();
    for (step, action) in tape.iter().take(until).enumerate() {
        let view = frame.view();
        let native = action.as_u64().expect("native action") as usize;
        let combat = view.combat.is_some();
        let fight = if combat { Some((view.run.floor, driver.environment().encounter())) } else { None };
        if let Some(boss) = driver.environment().review_visible_boss() {
            maps.entry(view.run.act.to_string()).or_insert_with(||json!({"first_step":step,"encounter":boss}));
        }
        if combat && previous != fight {
            let (encounter, room, boss) = fight.expect("combat").1.expect("encounter");
            entries.push(json!([step,view.run.floor,encounter,room,boss,hp(&frame)]));
        }
        if depth && capture == Some(step) {
            opening = json!(driver.environment().diagnostic_enemies());
        }
        if !depth && !combat && view.menu.iter().any(|a|matches!(a,RunAction::PickCardReward{..})) {
            reward_faces.push(json!({"step":step,"faces":driver.environment().review_reward_faces()}));
        }
        let (state, binding) = if capture.is_some_and(|begin| step >= begin) && combat && !depth {
            (Some(public(&driver,&frame)), Some(format!("{:?}",view.menu[native])))
        } else {
            (None, None)
        };
        let local = (0..view.menu.len()).find(|&i|frame.native_index(i)==Some(native)).expect("physical binding");
        let next = driver.step(&frame,local).expect("native tape step");
        fingerprint = fingerprint.rotate_left(7) ^ native as u64;
        let after = next.view();
        let next_fight = if after.combat.is_some() {
            Some((after.run.floor, driver.environment().encounter()))
        } else {
            None
        };
        let death = driver.environment().outcome()==Some(Outcome::Death);
        let settled = combat && (next_fight != fight || driver.environment().outcome().is_some());
        if settled {
            settlements.push(json!([step,if death {0} else {hp(&next)}]));
            if death && capture.is_some_and(|begin| step >= begin) {
                ending = json!(driver.environment().diagnostic_enemies());
            }
        }
        if let Some(before) = state {
            steps.push(json!({"step":step,"native":native,"action":binding,"before":before,
                             "after":public(&driver,&next),"settled":settled,"death":death}));
        }
        previous=fight;
        frame=next;
    }
    json!({"seed":seed,"steps":until,"hash":fingerprint,"entries":entries,"settlements":settlements,
           "death":driver.environment().outcome()==Some(Outcome::Death),"maps":maps,
           "opening_roster":opening,"death_roster":ending,"actions":steps,
           "reward_faces":reward_faces,"end":if depth {Value::Null} else {public(&driver,&frame)}})
}

fn main() {
    let args: Vec<_> = std::env::args_os().collect();
    assert_eq!(args.len(),3,"review_replay INPUT.json OUTPUT.json");
    let requests: Value = serde_json::from_slice(&std::fs::read(&args[1]).expect("read request")).expect("request JSON");
    let results: Vec<_> = requests.as_array().expect("request list").iter().map(replay).collect();
    std::fs::write(&args[2],serde_json::to_vec(&results).expect("result JSON")).expect("write result");
}
