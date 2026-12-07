//! Replay fixed action paths on a detached physical or public-belief Rust branch.
use serde_json::{json, Value};
use spire_engine::{entity_input::Driver, public::boundary_board};
use std::{cell::RefCell, panic::{catch_unwind, resume_unwind, AssertUnwindSafe}};
use sts2_core::{CombatState, OpenSettled, REP12_KNOWN, REP12_OPEN, REP12_SPECULATIVE};
use sts2_core::combat_loop::REP9B_PRE_DRAW;

thread_local! {
    static BEFORE_DRAW: RefCell<Option<Value>> = const { RefCell::new(None) };
}

fn boundary(state: &CombatState, mark: i32, _: bool) {
    if mark != -12 {
        return;
    }
    BEFORE_DRAW.with(|slot| *slot.borrow_mut() = Some(json!({
        "end": boundary_board(state),
        "draw_uids": state.player.draw.iter().map(|uid| uid.0).collect::<Vec<_>>(),
        "top_uids": state.player.pinned_top.iter().filter(|uid| state.player.draw.contains(uid)).map(|uid| uid.0).collect::<Vec<_>>(),
        "bottom_uids": state.player.pinned_bottom.iter().filter(|uid| state.player.draw.contains(uid)).map(|uid| uid.0).collect::<Vec<_>>(),
        "rng": format!("{:?}", state.run_rng),
    })));
    resume_unwind(Box::new("ceiling03-boundary"));
}

pub fn probe(source: &Driver, actions: &[Value], salt: Option<u64>) -> Value {
    let environment = match salt {
        Some(value) => source.environment().search_copy(value),
        None => source.environment().clone(),
    };
    let mut trial = Driver::from_environment(environment);
    let mut frame = trial.observe();
    let mut known = 0;
    for (index, action) in actions.iter().enumerate() {
        let native = action.as_u64().unwrap() as usize;
        let Some(row) = (0..frame.view().menu.len()).find(|&i| frame.native_index(i) == Some(native)) else {
            return json!({"status":"illegal_action", "index":index,"native":native});
        };
        REP12_OPEN.with(|flag| flag.set(salt.is_some()));
        REP12_SPECULATIVE.with(|flag| flag.set(salt.is_some()));
        REP9B_PRE_DRAW.with(|tap| tap.set(Some(boundary)));
        let stepped = catch_unwind(AssertUnwindSafe(|| trial.step(&frame, row)));
        REP9B_PRE_DRAW.with(|tap| tap.set(None));
        REP12_OPEN.with(|flag| flag.set(false));
        REP12_SPECULATIVE.with(|flag| flag.set(false));
        known += REP12_KNOWN.with(|t| t.replace(0));
        frame = match stepped {
            Err(error) => {
                if let Some(settled) = error.downcast_ref::<OpenSettled>() {
                    return json!({"status":"terminal","hp":settled.0,"actions":index+1,"known_draws":known});
                }
                let tag = error.downcast_ref::<&str>().copied().unwrap_or("unknown_panic");
                if tag == "ceiling03-boundary" {
                    let mut result = BEFORE_DRAW.with(|slot| slot.borrow_mut().take().unwrap());
                    result["status"] = json!("pre_draw_c");
                    result["actions"] = json!(index+1);
                    result["known_draws"] = json!(known);
                    return result;
                }
                return json!({"status":tag,"actions":index+1,"known_draws":known,"native":native});
            }
            Ok(Err(error)) => return json!({"status":"native_error","detail":format!("{error:?}"),"actions":index+1}),
            Ok(Ok(next)) => next,
        };
        if frame.view().combat.is_none() || trial.environment().outcome().is_some() {
            return json!({"status":"terminal","hp":frame.view().run.hp,"actions":index+1,"known_draws":known});
        }
    }
    json!({"status":"incomplete_action_tape","actions":actions.len(),"known_draws":known})
}
