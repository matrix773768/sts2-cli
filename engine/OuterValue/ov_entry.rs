//! Read-only public receipts, isolated exploration, and a fresh terminal-build assay.
use rand::{rngs::StdRng, Rng};
use serde_json::{json, Value};
use sts2_core::{GameVersion, RunAction, potions::CharacterId, run_rng_set::RunRngSet,
    runstate::{Room, RoomType}};
use crate::{entity_input::{Driver, Frame}, environment::Outcome, outer_build::inventory};

pub fn snapshot(driver: &Driver, frame: &Frame) -> Value {
    let v = frame.view();
    let mut state = inventory(driver.environment(), frame);
    state["pos"] = json!(v.run.route.last());
    state["phase"] = json!(v.run.phase);
    state["moves"] = json!(v.offers.map_moves.iter().map(|m| m.1).collect::<Vec<_>>());
    state
}

fn step(driver: &mut Driver, frame: &Frame, native: usize) -> Result<Frame, &'static str> {
    let local = (0..frame.view().menu.len()).find(|&i| frame.native_index(i) == Some(native))
        .ok_or("masked_or_absent_action")?;
    driver.step(frame, local).map_err(|_| "native_step_failed")
}

fn legal(frame: &Frame) -> Vec<usize> {
    let v = frame.view();
    (0..v.menu.len()).filter(|&i| v.masked != Some(i)).collect()
}

fn projected(driver: &Driver, frame: &Frame, i: usize) -> Option<Value> {
    let mut clone = driver.clone();
    let result = step(&mut clone, frame, i).ok()?;
    let mut public = snapshot(&clone, &result);
    // Only permanent deterministic fields may enter a candidate. A follow-up
    // reward or choice can be random, even when the immediate deck change is not.
    let map = public.as_object_mut()?;
    map.retain(|k, _| matches!(k.as_str(), "deck" | "hp" | "max" | "gold" | "relics" |
        "potions" | "potion_slots" | "belt"));
    Some(public)
}

pub fn public_projection(state: &Value) -> Value {
    let mut state = state.clone();
    state.as_object_mut().unwrap().retain(|k, _| matches!(k.as_str(), "deck" | "hp" | "max" | "gold" |
        "relics" | "potions" | "potion_slots" | "belt"));
    state
}

pub fn explore(driver: &Driver, frame: &Frame, base: usize, opts: &Value, cards: &Value, epsilon: u8,
    rng: &mut StdRng) -> (usize, Value) {
    let v = frame.view();
    let available = legal(frame);
    let base_action = v.menu[base];
    let mut candidates = Vec::new();
    let kind = match base_action {
        RunAction::PickCardReward { .. } if opts.is_array() => "card",
        RunAction::Move { .. } => "route",
        RunAction::RestOption { .. } => "rest",
        RunAction::SmithCard { .. } => "smith",
        _ => "fixed",
    };
    // Special camp options and relic effects can reveal randomness, so the
    // default policy owns those menus. Smith targets are separate legal roots.
    let special_rest = kind == "rest" && (available.iter().any(|&i| match v.menu[i] {
        RunAction::RestOption { idx } => !matches!(v.run.rest_options.get(idx).map(String::as_str),
            Some("Rest" | "Smith { enabled: true }")),
        _ => true,
    }) || v.run.relics.iter().any(|(r, _)| matches!(r.as_str(), "DreamCatcher" | "TinyMailbox")));
    if special_rest || kind == "fixed" {
        let reason = if special_rest { "special_camp" } else if matches!(base_action, RunAction::PickCardReward { .. }) {
            "card_projection_unavailable"
        } else { "fixed_scope" };
        return (base, json!({"kind":"fixed","base":base,"p":1,"reason":reason}));
    }
    for i in available {
        let action = v.menu[i];
        let action_label = format!("{action:?}");
        let mut projection = Value::Null;
        let mut route = Value::Null;
        match action {
            RunAction::PickCardReward { .. } if kind == "card" => {
                projection = public_projection(&snapshot(driver, frame));
                projection["deck"] = json!(opts[i]["deck"].as_array().unwrap().iter()
                    .map(|id| &cards[id.as_u64().unwrap() as usize]).collect::<Vec<_>>());
                projection["gold"] = opts[i]["gold"].clone();
            },
            RunAction::Move { col } if kind == "route" => {
                // The map binding is public; do not step into hypothetical rooms.
                let Some((_, node)) = v.offers.map_moves.iter().find(|(legal_col, _)| *legal_col == col) else {
                    return (base, json!({"kind":"fixed","base":base,"p":1,"reason":"map_binding_missing"}));
                };
                route = json!(node);
            },
            RunAction::RestOption { .. } if kind == "rest" => {
                projection = projected(driver, frame, i).unwrap_or(Value::Null);
            },
            RunAction::SmithCard { .. } if kind == "smith" => {
                projection = projected(driver, frame, i).unwrap_or(Value::Null);
            },
            RunAction::ConfirmDeckSelection if kind == "smith" => (),
            _ => continue,
        }
        candidates.push(json!({"id":i,"action":action_label,"projection":projection,"node":route}));
    }
    assert!(candidates.iter().any(|c| c["id"] == base));
    let n = candidates.len();
    let draw = rng.gen_range(0..100u8);
    let chosen = if draw < epsilon { candidates[rng.gen_range(0..n)]["id"].as_u64().unwrap() as usize } else { base };
    let denominator = 100 * n;
    let numerator = usize::from(epsilon) + if chosen == base { (100 - usize::from(epsilon)) * n } else { 0 };
    (chosen, json!({"kind":kind,"base":base,"p":numerator as f64/denominator as f64,
        "numerator":numerator,"denominator":denominator,"candidates":candidates}))
}

pub fn transcript(mut driver: Driver, tape: &[Value]) -> Result<Value, &'static str> {
    let mut frame = driver.observe();
    let mut outside = Vec::new();
    let mut natural = Vec::new();
    let mut prior_fight = None;
    for (i, item) in tape.iter().enumerate() {
        let id = item.as_u64().ok_or("native_index")? as usize;
        let before = frame.view();
        let combat = before.combat.is_some();
        let fight = if combat { driver.environment().encounter().map(|q| (before.run.floor, q.0, q.1)) } else { None };
        if let Some((floor, enc, room)) = fight.filter(|f| Some(*f) != prior_fight) {
            natural.push(json!({"step":i,"floor":floor,"enc":enc,"room":room,"entry":snapshot(&driver,&frame)}));
        }
        let pre = (!combat).then(|| snapshot(&driver, &frame));
        let menu = (!combat).then(|| before.menu.iter().map(|a| format!("{a:?}")).collect::<Vec<_>>());
        let mask = before.masked;
        frame = step(&mut driver, &frame, id)?;
        if let Some(state) = pre {
            outside.push(json!({"step":i,"pre":state,"post":snapshot(&driver,&frame),"menu":menu,"mask":mask}));
        }
        prior_fight = fight;
    }
    let end = snapshot(&driver, &frame);
    let status = match driver.environment().outcome() {
        Some(Outcome::Death) => "Death",
        Some(Outcome::Victory) => "Victory",
        _ => "Open",
    };
    Ok(json!({"outside":outside,"natural":natural,"end":end,"status":status,"steps":tape.len()}))
}

pub fn prepare_terminal(mut driver: Driver, q: &Value) -> Result<(Driver, Frame), &'static str> {
    let tape = q["prefix"].as_array().ok_or("terminal_tape")?;
    let mut frame = driver.observe();
    let mut anchor = driver.environment().clone();
    for action in tape {
        if frame.view().combat.is_none() {
            anchor = driver.environment().clone();
        }
        frame = step(&mut driver, &frame, action.as_u64().ok_or("native_index")? as usize)?;
    }
    if driver.environment().outcome() != Some(Outcome::Death) { return Err("verified_death_required"); }
    let end = &driver.environment().rm.run_state;
    let to = &mut anchor.rm.run_state;
    // Native combat exit commits consumed potions, theft, HP and counters into
    // RunState before declaring death. Copy permanent fields into a *live*
    // legal template; never copy the death flag, terminal combat, or rewards.
    if end.act_index != 1 || end.game_version != GameVersion::V0_113_0 || end.ascension_level != 10 ||
        end.character_id != CharacterId::Ironclad || to.is_over || end.max_hp <= 0 ||
        end.current_act_map != to.current_act_map { return Err("terminal_context_mismatch"); }
    to.master_deck = end.master_deck.clone();
    to.relics = end.relics.clone();
    to.relic_counters = end.relic_counters.clone();
    to.wax_relics = end.wax_relics.clone();
    to.melted_relics = end.melted_relics.clone();
    to.wuppy_max_hp = end.wuppy_max_hp;
    to.potions = end.potions.clone();
    to.potion_slot_indices = end.potion_slot_indices.clone();
    to.max_potion_slots = end.max_potion_slots;
    to.current_hp = end.max_hp;
    to.max_hp = end.max_hp;
    to.gold = end.gold;
    to.act_floor = end.act_floor;
    to.total_floor = end.total_floor;
    to.visited_map_coords = end.visited_map_coords.clone();
    to.monster_combats_this_act = end.monster_combats_this_act;
    to.elite_combats_this_act = end.elite_combats_this_act;
    to.pael_state = end.pael_state.clone();
    to.paels_tooth_stored = end.paels_tooth_stored.clone();
    to.event_combat = None;
    // Start a fully new native Boss fight, without playing the hidden map node.
    let enc = q["enc"].as_str().ok_or("boss_encounter")?;
    if to.generated_rooms.first().map(|r| r.boss_id) != Some(enc) { return Err("boss_not_public_map_boss"); }
    to.rng = RunRngSet::new_for(to.game_version, q["key"].as_u64().ok_or("boss_key")?);
    to.current_room = Some(Room::new(RoomType::Boss));
    to.in_ancient_room = false;
    let build = sts2_content::run_callbacks::ironclad_content_callbacks().build_combat_for_room
        .ok_or("native_initializer")?;
    let deck = to.master_deck.clone();
    let combat = build(to, 1, RoomType::Boss).ok_or("native_boss_initializer")?;
    if combat.is_over || to.master_deck != deck { return Err("illegal_boss_initialization"); }
    anchor.rm.debug_enter_combat(combat, RoomType::Boss);
    if anchor.encounter().map(|e| e.0) != Some(enc) { return Err("wrong_native_boss"); }
    let mut study = Driver::from_environment(anchor);
    let start = study.observe();
    Ok((study, start))
}
