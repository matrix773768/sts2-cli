#[path = "l0/encode.rs"]
mod encode;
#[path = "l0/network.rs"]
mod network;
use network::Net;
use serde_json::json;
use spire_engine::{
    environment::{Environment, Menu},
    inference::{Lightweight, Model},
};
use sts2_core::{run_manager::RunAction, Action};
fn binding(a: &Action) -> Option<RunAction> {
    Some(match a {
        Action::PlayCard { hand_index, target } => RunAction::PlayCard {
            hand_idx: *hand_index as usize,
            target: target.map(u32::from),
        },
        Action::EndTurn => RunAction::EndTurn,
        Action::DrinkPotion {
            potion_slot,
            target,
        } => RunAction::DrinkPotion {
            potion_slot: *potion_slot as usize,
            target: target.map(u32::from),
        },
        Action::ResolveChoice { selection } if selection.len() <= 1 => {
            RunAction::CombatResolveChoice {
                option: selection.first().map(|s| *s as usize),
            }
        }
        _ => return None,
    })
}
fn main() {
    let a = std::env::args().collect::<Vec<_>>();
    let model = Net::load(&a[1]);
    for seed in 840000..840012 {
        let mut env = Environment::new(seed);
        let mut steps = 0;
        let start = std::time::Instant::now();
        let result = loop {
            let o = env.observe();
            if let Some(s) = env.outcome() {
                break format!("{s:?}");
            }
            if steps == 2500 {
                break "Truncated".into();
            }
            let idx = if let Some(board) = &o.combat {
                let menu = env.combat_checkpoint().unwrap().legal();
                if menu.is_empty() {
                    break "EmptyCombat".into();
                }
                let (logits, _) = model.forward(&encode::encode(board, &o.run, &menu));
                let best = (0..menu.len())
                    .reduce(|i, j| if logits[j] > logits[i] { j } else { i })
                    .unwrap();
                let Menu::Run(actions) = &o.bindings else {
                    unreachable!()
                };
                binding(&menu[best]).and_then(|b| actions.iter().position(|r| *r == b))
            } else {
                Lightweight.batch(&[&o])[0].best()
            };
            let Some(index) = idx else {
                break "NoBinding".into();
            };
            if let Err(s) = env.step(&o, index) {
                break format!("{s:?}");
            }
            steps += 1;
        };
        println!(
            "{}",
            json!({"seed":seed,"floor":env.observe().run.floor,"status":result,"steps":steps,"wall_s":start.elapsed().as_secs_f64()})
        );
    }
}
