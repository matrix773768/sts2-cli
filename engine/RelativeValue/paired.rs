//! Independent physical tape validation for the offline sampled combat world.
use super::{hp, maxhp, observe_c, BOUNDARIES, Driver, Outcome, RunAction, Value};
use serde_json::json;
use spire_engine::entity_input::Frame;

pub(super) fn verify(driver: &mut Driver, mut frame: Frame, tape: &[Value]) -> Value {
    let root = frame.view();
    let entry = hp(root);
    let mut boundaries = Vec::new();
    let mut actions = Vec::new();
    let mut potions = 0usize;
    for (step, action) in tape.iter().enumerate() {
        if frame.view().combat.is_none() || driver.environment().outcome().is_some() {
            return json!({"status":"early_settlement"});
        }
        let native = action.as_u64().unwrap() as usize;
        let view = frame.view();
        let Some(local) = (0..view.menu.len()).find(|&idx| frame.native_index(idx) == Some(native)) else {
            return json!({"status":"illegal","step":step});
        };
        let action = view.menu[native];
        potions += usize::from(matches!(action, RunAction::DrinkPotion{..}));
        actions.push(format!("{action:?}"));
        sts2_core::combat_loop::REP9B_PRE_DRAW.with(|tap| tap.set(Some(observe_c)));
        let result = driver.step(&frame,local);
        sts2_core::combat_loop::REP9B_PRE_DRAW.with(|tap| tap.set(None));
        BOUNDARIES.with(|rows| {
            boundaries.extend(rows.borrow_mut().drain(..).map(|board| json!([step,board])));
        });
        match result {
            Ok(next) => frame = next,
            Err(error) => return json!({"status":"failed", "error":format!("{error:?}"),"step":step}),
        }
    }
    let view = frame.view();
    let dead = driver.environment().outcome() == Some(Outcome::Death);
    if view.combat.is_some() && !dead {
        return json!({"status":"unresolved"});
    }
    json!({"status":"verified","hp":if dead{0}else{hp(view)},"win":!dead,"entry":entry,"potions":potions,
           "after":[maxhp(view),view.run.gold,view.run.relics,view.run.potions],"cs":boundaries,"actions":actions})
}
