//! Evidence from the original physical action tape. Archived action IDs are resolved by the driver.
use serde_json::{json, Value};
use spire_engine::entity_input::{Driver, Frame};
use sts2_core::run_manager::RunAction;
use std::{env, fs};

fn snapshot(frame: &Frame, record_map: bool) -> Value {
    let v = frame.view();
    let actions: Vec<_> = v.menu.iter().enumerate()
        .map(|(i, action)| json!({"native_id": i, "action": format!("{action:?}"), "target": v.targets[i]}))
        .collect();
    json!({
        "run": v.run, "board": v.combat, "actions": actions, "actor_mask": v.masked,
        "offers": format!("{:?}", v.offers),
        "map_moves": v.offers.map_moves.iter().map(|&(col, idx)| (col, v.map[idx].0)).collect::<Vec<_>>(),
        "map": if record_map { json!(v.map) } else { Value::Null }
    })
}

// The key is assembled from visible slots and facts. It carries no internal Arena ID.
fn action_key(frame: &Frame, action: RunAction) -> Value {
    let view = frame.view();
    let board = view.combat.expect("combat public observation");
    let target = |index: Option<u32>| index.map(|i| (i, &board.enemies[i as usize].kind));
    match action {
        RunAction::PlayCard { hand_idx, target: enemy } => json!({
            "verb": "play_card", "slot": hand_idx, "card": board.hand[hand_idx], "target": target(enemy)
        }),
        RunAction::DrinkPotion { potion_slot, target: enemy } => json!({
            "verb": "use_potion", "slot": board.potion_slots[potion_slot],
            "potion": board.potions[potion_slot], "target": target(enemy)
        }),
        RunAction::DiscardPotion { potion_slot } => json!({
            "verb": "discard_potion", "slot": board.potion_slots[potion_slot], "potion": board.potions[potion_slot]
        }),
        RunAction::EndTurn => json!({"verb": "end_turn"}),
        RunAction::CombatResolveChoice { option } => {
            let select = board.choice.as_ref().expect("native choice has a prompt");
            match option {
                Some(i) => json!({"verb": "select", "option": i, "fact": select.options[i],
                                  "public_instance_slot": view.offers.choice_positions[i]}),
                None => json!({"verb": "finish_selection", "prompt": select.kind, "picked": select.picked})
            }
        }
        RunAction::CombatResolveChoiceTakeFirst { count } => {
            let select = board.choice.as_ref().expect("native multi-choice has a prompt");
            json!({"verb": "select_first", "count": count, "facts": select.options[..usize::from(count)]})
        }
        _ => Value::Null,
    }
}

fn binding_trial(root: &Driver, frame: &Frame, actor_id: usize, test_next_choice: bool) -> Value {
    let source = frame.view();
    let native_id = frame.native_index(actor_id).expect("live actor row");
    let expected = action_key(frame, source.menu[native_id]);
    assert_ne!(expected, Value::Null, "unmapped legal action");
    let mut indexed = Driver::from_environment(root.environment().clone());
    let mut semantic = Driver::from_environment(root.environment().clone());
    let left = indexed.observe();
    let right = semantic.observe();
    let matching: Vec<_> = (0..right.view().menu.len())
        .filter_map(|i| right.native_index(i).map(|n| (i, n)))
        .filter(|(_, n)| action_key(&right, right.view().menu[*n]) == expected)
        .collect();
    assert_eq!(matching, vec![(actor_id, native_id)]);
    let lhs = indexed.step(&left, actor_id).expect("indexed native action is legal");
    let rhs = semantic.step(&right, matching[0].0).expect("semantically bound native action is legal");
    assert!(indexed.environment().ceiling01_matches(semantic.environment()));
    assert_eq!(snapshot(&lhs, false), snapshot(&rhs, false));
    let after = lhs.view().combat.and_then(|b| b.choice.as_ref());
    let followup = if test_next_choice && after.is_some() {
        (0..lhs.view().menu.len()).filter(|&i| lhs.native_index(i).is_some())
            .map(|i| binding_trial(&indexed, &lhs, i, false)).collect::<Vec<_>>()
    } else { Vec::new() };
    json!({"native_id": native_id, "binding": expected, "physical_match": true,
        "choice_after": after.map(|q| &q.kind), "followup": followup})
}

fn recover(job: &Value) -> Value {
    let seed = job["seed"].as_u64().unwrap() as u32;
    let label = sts2_core::canonicalize_seed(&format!("INFRA3A{seed}"));
    let mut driver = Driver::new(seed);
    let mut frame = driver.observe();
    let opening = driver.environment().ceiling01_source_audit();
    let mut prefix = Vec::new();
    let mut first_combat = None;
    for action in job["prefix"].as_array().unwrap() {
        let native_id = action.as_u64().unwrap() as usize;
        let actor_id = (0..frame.view().menu.len()).find(|&i| frame.native_index(i) == Some(native_id))
            .expect("archived native action must resolve against the live menu");
        if first_combat.is_none() && frame.view().combat.is_some() {
            first_combat = Some(json!({"index": prefix.len(), "native": driver.environment().ceiling01_source_audit()}));
        }
        prefix.push(json!({"state": snapshot(&frame, prefix.is_empty()), "chosen": native_id}));
        frame = driver.step(&frame, actor_id).expect("archived native action must execute");
    }
    let (encounter, room, boss) = driver.environment().encounter().expect("Boss entry");
    assert_eq!((room, boss, frame.view().run.act), ("Boss", 1, 1));
    assert_eq!(job["enc"], encounter);
    assert_eq!(job["floor"], frame.view().run.floor);
    assert!(driver.environment().outcome().is_none());
    let initial_key = driver.environment().physical_key();
    let bindings: Vec<_> = (0..frame.view().menu.len())
        .filter(|&actor_id| frame.native_index(actor_id).is_some())
        .map(|actor_id| binding_trial(&driver, &frame, actor_id, true)).collect();
    assert!(initial_key == driver.environment().physical_key());
    json!({"seed": seed, "canonical_seed": label, "encounter": encounter, "prefix": prefix,
        "root": snapshot(&frame, true), "bindings": bindings, "opening_private": opening, "first_combat": first_combat,
        "source_audit": driver.environment().ceiling01_source_audit(),
        "oracle_private": driver.environment().ceiling0_private()})
}

fn main() {
    let args: Vec<_> = env::args_os().collect();
    assert_eq!(args.len(), 3);
    let jobs: Value = serde_json::from_slice(&fs::read(&args[1]).unwrap()).unwrap();
    let results: Vec<_> = jobs.as_array().unwrap().iter().map(recover).collect();
    fs::write(&args[2], serde_json::to_vec(&results).unwrap()).unwrap();
}
