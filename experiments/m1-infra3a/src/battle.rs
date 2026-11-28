use crate::{policy, BOUNDARIES};
use serde_json::{json, Value};
use std::{io::Write, time::Instant};
use sts2_core::run_manager::{ActionResult, Phase, RunManager};

// The source trajectory continues with B. Combat producers only mutate a detached checkpoint.
pub fn produce(
    parent: &RunManager,
    mode: &str,
    seed: u32,
    id: usize,
    out: &mut impl Write,
) -> Value {
    let start = Instant::now();
    let mut rm = parent.clone();
    let mut steps = 0;
    let mut calls = 0;
    let mut pairs = 0;
    let mut cs = 0;
    let reason = loop {
        if rm.phase() != Phase::Combat {
            break if rm.run_state.current_hp <= 0 {
                "lost"
            } else {
                "survived"
            };
        }
        if steps >= 1200 {
            break "cap";
        }
        let menu = rm.get_available_actions();
        if menu.is_empty() {
            break "empty";
        }
        let rows = policy::observe(&rm, &menu);
        let (i, n, k) = policy::choose(mode, &rows, steps);
        calls += n;
        pairs += k;
        let board = policy::public_board(rm.combat.as_ref().unwrap());
        writeln!(
            out,
            "{}",
            json!([
                "battle",
                seed,
                id,
                steps,
                board,
                menu.iter().map(|a| format!("{a:?}")).collect::<Vec<_>>(),
                rows,
                i
            ])
        )
        .unwrap();
        let res = rm.take_action(menu[i]);
        steps += 1;
        BOUNDARIES.with(|v| {
            for c in v.borrow_mut().drain(..) {
                cs += 1;
                writeln!(out, "{}", json!(["battle_C", seed, id, steps, c])).unwrap();
            }
        });
        if !matches!(res, ActionResult::Advanced | ActionResult::RunOver) {
            break "rejected";
        }
    };
    writeln!(
        out,
        "{}",
        json!([
            "battle_end",
            seed,
            id,
            reason,
            rm.run_state.current_hp,
            rm.run_state.gold
        ])
    )
    .unwrap();
    out.flush().unwrap();
    json!({"floor":parent.run_state.total_floor,"act":parent.run_state.act_index,"reason":reason,"steps":steps,"c":cs,"forward":calls,"pairs":pairs,"elapsed_ns":start.elapsed().as_nanos() as u64})
}
