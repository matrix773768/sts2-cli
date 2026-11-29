//! Isolated per-component measurements. Clone outside the pure rule timer.
use crate::{
    environment::{Environment, Observation},
    inference::{Lightweight, Model},
    public::board,
};
use serde_json::{json, Value};
use std::{hint::black_box, time::Instant};
fn median(mut call: impl FnMut(), reps: usize) -> u64 {
    let mut ns = vec![];
    for _ in 0..15 {
        let t = Instant::now();
        for _ in 0..reps {
            call()
        }
        ns.push(t.elapsed().as_nanos() as u64 / reps as u64);
    }
    ns.sort_unstable();
    ns[7]
}
fn measure(e: &Environment, o: &Observation) -> Value {
    let state = e.rm.combat.as_ref().unwrap();
    let actions = sts2_core::legal_actions(state);
    let first = actions
        .iter()
        .find(|a| a.card_play().is_some())
        .unwrap_or(&actions[0])
        .clone();
    let mut isolated = vec![];
    for _ in 0..31 {
        let mut copy = state.clone();
        let a = first.clone();
        let t = Instant::now();
        black_box(sts2_core::apply(&mut copy, a));
        isolated.push(t.elapsed().as_nanos() as u64);
    }
    isolated.sort_unstable();
    let menu = median(
        || {
            black_box(sts2_core::legal_actions(black_box(state)));
        },
        32,
    );
    let projection = median(
        || {
            black_box(board(black_box(state)));
        },
        16,
    );
    let clone = median(
        || {
            black_box(black_box(state).clone());
        },
        32,
    );
    let run_clone = median(
        || {
            black_box(e.checkpoint());
        },
        16,
    );
    let model = median(
        || {
            black_box(Lightweight.batch(&[black_box(o)]));
        },
        32,
    );
    let feature = median(
        || {
            black_box(Lightweight::feature_key(black_box(o)));
        },
        32,
    );
    let tick = Instant::now();
    let mut fight = e.combat_checkpoint().unwrap();
    let mut steps = 0;
    while fight.outcome().is_none() && steps < 1200 {
        let q = fight.model_input();
        let Some(a) = Lightweight.batch(&[&q])[0].best() else {
            break;
        };
        if fight.step(a).is_err() {
            break;
        }
        steps += 1
    }
    let detached_ns = tick.elapsed().as_nanos() as u64;
    json!({"detached_outcome":fight.outcome(),"detached_steps":steps,"detached_ns":detached_ns,"act":o.run.act,"floor":o.run.floor,"deck":o.run.deck.len(),"round":o.combat.as_ref().unwrap().round,"actions":actions.len(),"rule":format!("{first:?}"),"rule_ns":isolated[15],"legal_ns":menu,"public_board_ns":projection,"combat_clone_drop_ns":clone,"run_checkpoint_drop_ns":run_clone,"batch1_model_ns":model,"feature_key_ns":feature})
}
pub fn profile(seed: u32) -> Result<Value, String> {
    let mut e = Environment::new(seed);
    let mut rows = vec![];
    let mut batches = vec![];
    let mut seen = [false; 3];
    let mut root_data = None;
    for _ in 0..4000 {
        if e.outcome().is_some() {
            break;
        }
        let o = e.observe();
        if let Some(b) = &o.combat {
            if root_data.is_none() {
                if let Ok(root) = e.public_root() {
                    let end = root
                        .legal()
                        .iter()
                        .position(|a| matches!(a, sts2_core::Action::EndTurn))
                        .unwrap();
                    let c = root.expand(end).children.pop().unwrap().1;
                    let s = c.sample(55);
                    let key = root.semantic_key("hp/1");
                    let first = root
                        .legal()
                        .iter()
                        .position(|a| a.card_play().is_some())
                        .unwrap();
                    let child = root.expand(first).children.pop().unwrap().1;
                    let replies = (0..child.legal().len()).collect::<Vec<_>>();
                    let successors = child.expand_many(&replies);
                    let local: usize = successors.iter().map(|e| e.physical_steps).sum();
                    let direct = median(
                        || {
                            let child = root.expand(first).children.pop().unwrap().1;
                            black_box(child.expand_many(&replies));
                        },
                        8,
                    );
                    let replay = median(
                        || {
                            for &i in &replies {
                                let child = root.expand(first).children.pop().unwrap().1;
                                black_box(child.expand(i));
                            }
                        },
                        8,
                    );
                    root_data = Some(
                        json!({"shared_parent_steps":1+local,"root_replay_steps":replies.len()+local,"shared_parent_ns":direct,"replay_ns":replay,"root_ns":median(||{black_box(e.public_root().unwrap());},16),"semantic_key_and_equal_ns":median(||{black_box(root.semantic_key("hp/1")==key);},32),"C_make_ns":median(||{black_box(root.expand(end));},16),"C_sample_ns":median(||{black_box(c.sample(55));},16),"sample_resume_ns":median(||{black_box(s.resume().unwrap());},16),"C_exact_500_ns":median(||{black_box(c.resume());},1)}),
                    );
                }
            }
            let a = usize::from(o.run.act) - 1;
            if !seen[a] && b.round >= 2 && o.run.floor >= 5 && o.menu.len() > 2 {
                rows.push(measure(&e, &o));
                seen[a] = true;
            }
            if batches.len() < 32 && o.menu.len() > 2 {
                batches.push(o.clone());
            }
        }
        if o.menu.is_empty() {
            return Err("empty menu".into());
        }
        let index = Lightweight.batch(&[&o])[0].best().unwrap();
        e.step(&o, index).map_err(|v| format!("{v:?}"))?;
    }
    let inputs: Vec<_> = batches.iter().collect();
    Ok(
        json!({"seed":seed,"unit":"nanoseconds","natural_turns":rows,"root":root_data,"batch_n":inputs.len(),"batch_wall_ns":median(||{black_box(Lightweight.batch(black_box(&inputs)));},16)}),
    )
}
