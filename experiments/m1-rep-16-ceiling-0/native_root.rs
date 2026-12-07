//! Fixed v0.113.0 source bridge. Only the driver executes archived numeric actions.
use serde_json::{json, Value};
use spire_engine::entity_input::{Driver, Frame};
use spire_engine::rep3_witness;
use std::{env, fs};

fn public(frame: &Frame) -> Value {
    let v = frame.view();
    let menu: Vec<_> = v.menu.iter().enumerate()
        .filter(|(i, _)| Some(*i) != v.masked)
        .map(|(i, a)| json!([i, format!("{a:?}"), v.targets[i]]))
        .collect();
    json!({"board": v.combat, "map": v.map, "route": v.run.route,
        "deck": v.run.deck, "act": v.run.act, "floor": v.run.floor, "history": v.history,
        "potion_capacity": v.run.belt_capacity, "menu": menu, "phase": v.run.phase,
        "prompts": {"choice_positions": v.offers.choice_positions,
                     "grant_bounds": v.offers.grant_bounds, "deck_bounds": v.offers.deck_bounds}})
}

fn recover(job: &Value) -> (Value,Value) {
    let seed = job["seed"].as_u64().unwrap() as u32;
    let mut driver = Driver::new(seed);
    let mut frame = driver.observe();
    for action in job["prefix"].as_array().unwrap() {
        let action = action.as_u64().unwrap() as usize;
        let i = (0..frame.view().menu.len()).find(|&i| frame.native_index(i) == Some(action))
            .expect("archived native action must resolve");
        frame = driver.step(&frame, i).expect("archived native action must execute");
    }
    let (enc, room, boss) = driver.environment().encounter().expect("boss entrance");
    let view = frame.view();
    assert_eq!(job["enc"], enc);
    assert_eq!(job["floor"], view.run.floor);
    assert_eq!((room,boss,view.run.act),("Boss",1,1));
    assert!(driver.environment().outcome().is_none());
    let elapsed = std::time::Instant::now();
    let base = public(&frame);
    let raw = driver.environment().ceiling0_private();
    let reorder = view.combat.unwrap().bag.iter().map(|(_,n)|n).sum::<usize>() >= 2;
    let mut trials = Vec::new();
    for (name, order, rng) in [("order",reorder,false),("rng",false,true)] {
        let mut copy = driver.environment().clone();
        rep3_witness::hidden(&mut copy,order,rng);
        let mut perturbed = Driver::from_environment(copy);
        let f = perturbed.observe();
        let expected = public(&f);
        let changed = perturbed.environment().ceiling0_private();
        trials.push(json!({"mode":name,"tested": (order||rng), "equal":base==expected,
            "private_draw_changed":raw["physical_draw"]!=changed["physical_draw"],
            "private_combat_rng_changed":raw["combat_rng_exact_debug"]!=changed["combat_rng_exact_debug"],
            "private_legacy_rng_changed":raw["legacy_rng_exact_debug"]!=changed["legacy_rng_exact_debug"]}));
    }
    (json!({"observation":base,"encounter":enc}),json!({
        "seed":seed,"seed_text":format!("INFRA3A{seed}"),"snapshot":raw,
        "fairness":trials,"snapshot_us":elapsed.elapsed().as_micros()
    }))
}

fn main() {
    let args: Vec<_> = env::args_os().collect();
    assert_eq!(args.len(), 4);
    let input: Value = serde_json::from_slice(&fs::read(&args[1]).unwrap()).unwrap();
    let (public, private): (Vec<_>,Vec<_>) = input.as_array().unwrap().iter().map(recover).unzip();
    fs::write(&args[2],serde_json::to_vec(&public).unwrap()).unwrap();
    fs::write(&args[3],serde_json::to_vec(&private).unwrap()).unwrap();
}
