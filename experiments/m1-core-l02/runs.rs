#[path = "l0/encode.rs"]
mod encode;
#[path = "l0/network.rs"]
mod network;
use serde_json::{json, Value};
use spire_engine::{
    environment::{Environment, Menu},
    inference::{Lightweight, Model},
};
use std::{
    collections::BTreeMap,
    io::{self, BufRead, Write},
    time::Instant,
};
use sts2_core::{
    cards::{card_model_entry, CardId},
    run_manager::RunAction,
    GameVersion,
};

fn binding(a: &RunAction) -> Value {
    match a {
        RunAction::PlayCard { hand_idx, target } => json!(["play", hand_idx, target]),
        RunAction::EndTurn => json!(["end"]),
        RunAction::CombatResolveChoice { option } => json!(["choice", option]),
        RunAction::DrinkPotion {
            potion_slot,
            target,
        } => json!(["drink", potion_slot, target]),
        _ => json!(["other"]),
    }
}
fn main() {
    let a = std::env::args().collect::<Vec<_>>();
    if a[1] == "ids" {
        let ids: BTreeMap<_, _> = CardId::all_for(GameVersion::V0_113_0)
            .into_iter()
            .map(|id| (format!("{id:?}"), card_model_entry(id)))
            .collect();
        println!("{}", json!(ids));
        return;
    }
    let mode = &a[1];
    let mut env = Environment::new(a[2].parse().unwrap());
    let net = network::Net::load(&a[3]);
    let audit = a[4] == "audit";
    let mut prior_combat = false;
    let mut steps = 0;
    let mut input = io::stdin().lock().lines();
    let mut err = None;
    let start = Instant::now();
    loop {
        let o = env.observe();
        let b = o.combat.as_ref();
        let fresh = b.is_some() && !prior_combat;
        let r = &o.run;
        let end = env
            .outcome()
            .or(err.take())
            .map(|s| format!("{s:?}"))
            .or_else(|| (steps >= 2500).then(|| "Truncated".into()))
            .or_else(|| o.menu.is_empty().then(|| "EmptyMenu".into()));
        let light = Lightweight.batch(&[&o])[0].best();
        let Menu::Run(acts) = &o.bindings else {
            unreachable!()
        };
        let bindings = acts.iter().map(binding).collect::<Vec<_>>();
        let control = mode == "replay" || (matches!(mode.as_str(), "g2" | "guide") && b.is_some());
        let mut selected = light;
        if mode == "l0" && b.is_some() && end.is_none() {
            let menu = env.combat_checkpoint().unwrap().legal();
            let (v, _) = net.forward(&encode::encode(b.unwrap(), r, &menu));
            let j = (0..v.len())
                .reduce(|i, j| if v[j] > v[i] { j } else { i })
                .unwrap();
            use sts2_core::Action;
            let bind = match &menu[j] {
                Action::PlayCard { hand_index, target } => json!(["play", hand_index, target]),
                Action::EndTurn => json!(["end"]),
                Action::DrinkPotion {
                    potion_slot,
                    target,
                } => json!(["drink", potion_slot, target]),
                Action::ResolveChoice { selection } if selection.len() <= 1 => {
                    json!(["choice", selection.first()])
                }
                _ => panic!("unbound L0 action"),
            };
            selected = bindings.iter().position(|v| *v == bind);
            assert!(selected.is_some());
        }
        let supports = if audit && fresh {
            // Checkpoint is restored at the same decision, before any action.
            let cp = env.checkpoint();
            env.restore(&cp);
            assert_eq!(env.observe().menu, o.menu);
            Some(env.public_root().err().unwrap_or("supported"))
        } else {
            None
        };
        let room = r
            .route
            .last()
            .and_then(|xy| r.map.iter().find(|p| &p.0 == xy))
            .map(|p| &p.1);
        let deck: Vec<_> = r
            .deck
            .iter()
            .map(|c| (&c.kind, c.level, &c.enchantments, &c.affliction))
            .collect();
        let state = json!({"hp":b.map_or(r.hp,|b|b.hp),"max_hp":b.map_or(r.max_hp,|b|b.max_hp),"gold":b.map_or(r.gold,|b|b.gold),"potions":b.map_or(&r.potions,|b|&b.potions),"relics":b.map_or(&r.relics,|b|&b.relics),"deck":deck,"floor":r.floor,"act":r.act,"phase":r.phase,"room":room});
        let packet = json!({"step":steps,"state":state,"combat":b.is_some(),"opening":fresh,"board":if control||audit||fresh{b}else{None},"menu":o.menu,"bindings":bindings,"suggested":selected,"query":control && end.is_none(),"stop":end,"probe":supports,"wall":start.elapsed().as_secs_f64()});
        println!("{packet}");
        io::stdout().flush().unwrap();
        if end.is_some() {
            break;
        }
        let index = if control {
            input
                .next()
                .expect("missing action")
                .unwrap()
                .parse()
                .unwrap()
        } else {
            selected.unwrap()
        };
        if let Err(e) = env.step(&o, index) {
            err = Some(e);
        } else {
            steps += 1;
        }
        prior_combat = b.is_some();
    }
}
