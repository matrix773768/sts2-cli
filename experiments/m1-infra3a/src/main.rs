mod battle;
mod fixture;
use infra3a::{belief, policy, probe};
thread_local! {static BOUNDARIES:std::cell::RefCell<Vec<Value>>=const{std::cell::RefCell::new(Vec::new())};}
fn predraw(s: &sts2_core::CombatState, count: i32) {
    BOUNDARIES.with(|v| v.borrow_mut().push(json!([count, policy::public_board(s)])));
}

use serde_json::{json, Value};
use std::io::{BufWriter, Write};
use std::time::Instant;
use sts2_core::run_manager::{ActionResult, Phase};

fn run(seed: u32, mode: &str, out: &mut impl Write, diagnostics: bool) -> Value {
    let start = Instant::now();
    let mut rm = infra3a::environment::new_run(seed);
    let mut ns = [0u64; 5];
    let mut steps = 0usize;
    let mut fights = [0; 3];
    let mut forwards = 0;
    let mut pairs = 0;
    let mut combat_steps = 0;
    let mut checks = Vec::new();
    let mut sampled = [false; 3];
    let mut rules = std::collections::BTreeMap::<String, Vec<u64>>::new();
    let mut map_checked = false;
    let mut battles = Vec::new();
    let generator = if mode.starts_with("L2") { "B" } else { mode };
    let mut boundaries = 0;
    let mut combat_ns = 0u64;
    let mut fight_start = None;
    let mut fight_times = Vec::new();
    if diagnostics {
        checks.push(fixture::draw_two());
        checks.push(belief::regression());
    }
    sts2_core::combat_loop::INFRA_PRE_DRAW.with(|h| h.set(Some(predraw)));
    BOUNDARIES.with(|v| v.borrow_mut().clear());
    let reason = loop {
        if rm.is_over() {
            break if rm.run_state.player_won {
                "won".into()
            } else {
                "lost".into()
            };
        }
        if steps >= 4000 {
            break "cap".into();
        }
        if rm.phase() == Phase::Combat && fight_start.is_none() {
            if let Some(m) = mode.strip_prefix("L2") {
                battles.push(battle::produce(&rm, m, seed, battles.len(), out));
            }
            fight_start = Some(Instant::now());
        }
        let tick = Instant::now();
        rm.bind_pending_event();
        let menu = rm.get_available_actions();
        ns[0] += tick.elapsed().as_nanos() as u64;
        if menu.is_empty() {
            break "empty".into();
        }
        let tick = Instant::now();
        let rows = policy::observe(&rm, &menu);
        let board = rm
            .combat
            .as_ref()
            .filter(|_| rm.phase() == Phase::Combat)
            .map(policy::public_board);
        ns[1] += tick.elapsed().as_nanos() as u64;
        let tick = Instant::now();
        let (idx, n, k) = policy::choose(generator, &rows, steps);
        forwards += n;
        pairs += k;
        ns[2] += tick.elapsed().as_nanos() as u64;
        let a = menu[idx];
        let phase = rm.phase();
        if phase == Phase::Event
            && rm.run_state.current_event == Some(sts2_core::events::EventId::CrystalSphere)
            && matches!(a, sts2_core::run_manager::RunAction::EventChoice { .. })
        {
            break "unresolved_crystal_sphere".into();
        }
        let act = rm.run_state.act_index as usize;
        if diagnostics {
            sts2_core::combat_loop::INFRA_PRE_DRAW.with(|h| h.set(None));
        }
        if diagnostics && phase == Phase::MapChoice && menu.len() > 1 && !map_checked {
            checks.push(probe::map_fork(&rm, &menu));
            map_checked = true;
        }
        if diagnostics && phase == Phase::Combat && !sampled[act - 1] && rm.run_state.act_floor >= 5
        {
            checks.push(probe::measure(&rm));
            sampled[act - 1] = true;
        }
        if diagnostics {
            probe::action_cost(&rm, &menu, idx, &mut rules);
            sts2_core::combat_loop::INFRA_PRE_DRAW.with(|h| h.set(Some(predraw)));
        }
        let tick = Instant::now();
        writeln!(
            out,
            "{}",
            json!([
                seed,
                steps,
                act,
                rm.run_state.total_floor,
                format!("{phase:?}"),
                rm.run_state.current_hp,
                rm.run_state.gold,
                board,
                menu.iter().map(|a| format!("{a:?}")).collect::<Vec<_>>(),
                rows,
                idx,
                if phase==Phase::Combat {Value::Null} else {json!({
                    "deck":rm.run_state.master_deck.iter().map(|c|(format!("{:?}",c.card_id),c.upgraded)).collect::<Vec<_>>(),
                    "relics":format!("{:?}",rm.run_state.relics),"potions":format!("{:?}",rm.run_state.potions),
                    "event":if phase==Phase::Event{rm.run_state.current_event.map(|e|format!("{e:?}"))}else{None},
                    "reward":if phase==Phase::CardReward{Some(format!("{:?}",rm.card_reward_options()))}else{None}
                })}
            ])
        )
        .unwrap();
        ns[3] += tick.elapsed().as_nanos() as u64;
        let tick = Instant::now();
        let result = rm.take_action(a);
        let dt = tick.elapsed().as_nanos() as u64;
        ns[4] += dt;
        if diagnostics {
            rules
                .entry(format!("{a:?}").split([' ', '{']).next().unwrap().into())
                .or_default()
                .push(dt);
        }
        let t = Instant::now();
        BOUNDARIES.with(|v| {
            for c in v.borrow_mut().drain(..) {
                boundaries += 1;
                writeln!(out, "{}", json!([seed, steps, "pre_draw", c])).unwrap();
            }
        });
        ns[3] += t.elapsed().as_nanos() as u64;
        steps += 1;
        if phase == Phase::Combat {
            combat_steps += 1;
            if rm.phase() != phase {
                fights[act - 1] += 1;
                let dt = fight_start.take().unwrap().elapsed().as_nanos() as u64;
                combat_ns += dt;
                fight_times.push((act, dt));
            }
        }
        if !matches!(result, ActionResult::Advanced | ActionResult::RunOver) {
            break format!("rejected:{result:?}");
        }
    };
    let t = Instant::now();
    writeln!(
        out,
        "{}",
        json!([
            seed,
            "terminal",
            reason,
            rm.run_state.current_hp,
            rm.run_state.gold
        ])
    )
    .unwrap();
    out.flush().unwrap();
    ns[3] += t.elapsed().as_nanos() as u64;
    let costs: Vec<_> = rules
        .into_iter()
        .map(|(k, mut v)| {
            v.sort_unstable();
            json!([
                k,
                v.len(),
                v.iter().sum::<u64>(),
                v[v.len() / 2],
                v[v.len() * 95 / 100]
            ])
        })
        .collect();
    json!({"seed":seed,"mode":mode,"reason":reason,"act":rm.run_state.act_index,"floor":rm.run_state.total_floor,"hp":rm.run_state.current_hp,"gold":rm.run_state.gold,"deck":rm.run_state.master_deck.len(),"relics":rm.run_state.relics.len(),"potions":rm.run_state.potions.len(),"steps":steps,"boundaries":boundaries,"combat_ns":combat_ns,"fight_times":fight_times,"battles":battles,"combat_steps":combat_steps,"fights":fights,"forwards":forwards,"pairs":pairs,"ns":ns,"elapsed_ns":start.elapsed().as_nanos() as u64,"checks":checks,"rule_ns":costs})
}
fn main() {
    let args: Vec<_> = std::env::args().collect();
    assert!(args.len() >= 5, "MODE FIRST COUNT TRACE [probe]");
    let mut out = BufWriter::new(std::fs::File::create_new(&args[4]).unwrap());
    let start: u32 = args[2].parse().unwrap();
    for seed in start..start + args[3].parse::<u32>().unwrap() {
        let result = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
            run(seed, &args[1], &mut out, args.len() > 5)
        }));
        println!(
            "{}",
            result.unwrap_or_else(|_| json!({"seed":seed,"reason":"panic"}))
        );
    }
}
