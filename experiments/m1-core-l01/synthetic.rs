#[path = "l0/encode.rs"]
mod encode;
#[path = "l0/network.rs"]
mod network;
use serde::Deserialize;
use serde_json::{json, Value};
use spire_engine::{l01_board, l01_run};
use std::{collections::BTreeMap, fs, panic::catch_unwind, time::Instant};
use sts2_content::{
    cards::{spec_index, v0111},
    encounters::{find, EncounterTier},
    run_callbacks::{
        enter_combat_for_encounter, new_run_manager_for_character_from_string_seed_for,
    },
};
use sts2_core::{
    cards::{card_model_entry, CardId},
    potions::CharacterId,
    runstate::RoomType,
    ActVariant, GameVersion, StepResult,
};

#[derive(Deserialize)]
struct Card {
    id: String,
    upgrade: u8,
}
#[derive(Deserialize)]
struct Spec {
    schema: u8,
    character: String,
    ascension: u8,
    seed: String,
    encounter: String,
    act: u8,
    act_variant: String,
    hp: i32,
    max_hp: i32,
    deck: Vec<Card>,
    relics: Vec<String>,
    potions: Vec<Value>,
}
#[derive(Deserialize)]
struct Job {
    family: String,
    spec: Spec,
}
fn battle(
    job: &Job,
    net: &network::Net,
    cards: &BTreeMap<&str, CardId>,
    floor_shift: i32,
    trace: bool,
    fixture: bool,
) -> Result<Value, String> {
    let s = &job.spec;
    if s.schema != 3
        || s.character != "Ironclad"
        || s.ascension != 0
        || !s.relics.is_empty()
        || !s.potions.is_empty()
    {
        return Err("unsupported spec/resources".into());
    }
    let version = GameVersion::V0_113_0;
    let enc = find(&s.encounter).ok_or(format!("unknown encounter {}", s.encounter))?;
    let room = match enc.tier {
        EncounterTier::Boss => RoomType::Boss,
        EncounterTier::Elite => RoomType::Elite,
        _ => RoomType::Monster,
    };
    let mut rm =
        new_run_manager_for_character_from_string_seed_for(version, &s.seed, CharacterId::Ironclad);
    let rs = &mut rm.run_state;
    match (s.act, s.act_variant.as_str()) {
        (1, "UNDERDOCKS") => rs.act1 = ActVariant::Underdocks,
        (1, "OVERGROWTH") => rs.act1 = ActVariant::Overgrowth,
        (2, "HIVE") | (3, "GLORY") => {}
        _ => return Err("act mismatch".into()),
    }
    rs.act_index = s.act;
    rs.current_hp = s.hp;
    rs.max_hp = s.max_hp;
    rs.gold = 99;
    rs.total_floor = 16 * (s.act as i32 - 1) + 8;
    rs.relics.clear();
    rs.relic_counters.clear();
    rs.potions.clear();
    rs.potion_slot_indices.clear();
    rs.master_deck.clear();
    let mut mp = vec![];
    let mut deck = vec![];
    for c in &s.deck {
        let id = *cards
            .get(c.id.as_str())
            .ok_or(format!("unknown card {}", c.id))?;
        if c.upgrade > 1 {
            return Err(format!("unsupported level {}", c.id));
        }
        let card = v0111::card_pod_for(id, c.upgrade == 1, version)
            .ok_or(format!("missing card POD {}", c.id))?;
        if card.card_id != id || card.upgrade_level() != c.upgrade {
            return Err(format!("card identity/upgrade mismatch {}", c.id));
        }
        if spec_index::is_multiplayer_only(id) {
            mp.push(&c.id);
        }
        deck.push((card_model_entry(card.card_id), card.upgrade_level(), format!("{id:?}")));
        rs.master_deck.push(card);
    }
    let mut st = enter_combat_for_encounter(rs, &s.encounter, room).ok_or("encounter build")?;
    let mut run = l01_run(&rm);
    run.floor += floor_shift;
    let opening = l01_board(&st);
    let enemies = opening
        .enemies
        .iter()
        .map(|e| (&e.kind, e.hp))
        .collect::<Vec<_>>();
    let mut events = vec![];
    let mut probe = Value::Null;
    let mut count = 0;
    let mut inference = 0.;
    let mut encode_s = 0.;
    let status = loop {
        if st.is_over {
            break if st.player_won { "Victory" } else { "Defeat" };
        }
        if count == 512 {
            break "truncated";
        }
        let tick = Instant::now();
        let board = l01_board(&st);
        let legal = sts2_core::legal_actions(&st);
        if legal.is_empty() {
            break "empty_menu";
        }
        let input = encode::encode(&board, &run, &legal);
        encode_s += tick.elapsed().as_secs_f64();
        let tick = Instant::now();
        let (logits, value) = net.forward(&input);
        assert!(
            logits.len() == legal.len()
                && value.is_finite()
                && logits.iter().all(|x| x.is_finite())
        );
        let ix = (0..legal.len())
            .reduce(|i, j| if logits[j] > logits[i] { j } else { i })
            .unwrap();
        inference += tick.elapsed().as_secs_f64();
        if trace {
            events.push(json!({"turn":board.turn,"hp":board.hp,"board":board,"menu":legal.iter().map(|x|format!("{x:?}")).collect::<Vec<_>>(),"logits":logits,"index":ix}));
        }
        if fixture && count == 0 {
            probe = json!({"rows":input.rows,"state_len":input.state_len,"links":input.actions,"logits":logits,"value":value,"hand_offset":2});
        }
        match sts2_core::apply(&mut st, legal[ix].clone()) {
            StepResult::IllegalPlay | StepResult::InvalidTarget => break "engine_rejected",
            _ => count += 1,
        }
    };
    let end = l01_board(&st);
    let terminal = st.is_over;
    Ok(
        json!({"status":status,"terminal":terminal,"opening":opening.hp,"opening_max":opening.max_hp,"end":terminal.then_some(end.hp),"last_observed_hp":end.hp,"end_max":end.max_hp,"turn":end.turn,"steps":count,"infer_s":inference,"encode_s":encode_s,"enemies":enemies,"multiplayer":mp,"context_floor":run.floor,"deck":deck,"trace":events,"fixture":probe}),
    )
}
fn main() {
    let args = std::env::args().collect::<Vec<_>>();
    assert_eq!(
        args.len(),
        6,
        "weights jobs floor_shift trace_count fixture"
    );
    let net = network::Net::load(&args[1]);
    let jobs: Vec<Job> = serde_json::from_slice(&fs::read(&args[2]).unwrap()).unwrap();
    sts2_content::relics::dispatch::ensure_installed();
    sts2_core::relic_effects::ensure_installed();
    sts2_content::potions::dispatch::ensure_installed();
    let ids = CardId::all_for(GameVersion::V0_113_0);
    let cards = ids
        .iter()
        .map(|id| (card_model_entry(*id), *id))
        .collect::<BTreeMap<_, _>>();
    for (i, job) in jobs.iter().enumerate() {
        let start = Instant::now();
        let res = catch_unwind(|| {
            battle(
                job,
                &net,
                &cards,
                args[3].parse().unwrap(),
                i < args[4].parse().unwrap(),
                i == 0 && args[5] == "fixture",
            )
        });
        let mut row = match res {
            Ok(Ok(row)) => row,
            Ok(Err(reason)) => json!({"status":"unsupported","reason":reason,"terminal":false}),
            Err(e) => {
                json!({"status":"panic","reason":e.downcast_ref::<String>().map(String::as_str).or_else(||e.downcast_ref::<&str>().copied()).unwrap_or("engine panic"),"terminal":false})
            }
        };
        row["family"] = json!(job.family);
        row["seed"] = json!(job.spec.seed);
        row["seconds"] = json!(start.elapsed().as_secs_f64());
        println!("{row}");
    }
}
