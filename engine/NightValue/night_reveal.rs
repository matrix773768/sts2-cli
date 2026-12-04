//! Identify immediate unknown events through the original speculative barriers.
use super::{planning_boundary, Driver, RunAction, Value, PLAN_C};
use serde_json::json;
use std::panic::{catch_unwind, AssertUnwindSafe};

fn trial(branch: &mut Driver, position: usize) -> (&'static str,bool) {
    let frame = branch.observe();
    let Some(local) = (0..frame.view().menu.len()).find(|&idx|frame.native_index(idx)==Some(position)) else {
        return ("unbound",false);
    };
    sts2_core::combat_loop::REP9B_PRE_DRAW.with(|v|v.set(Some(planning_boundary)));
    sts2_core::REP12_OPEN.with(|v|v.set(true));
    sts2_core::REP12_SPECULATIVE.with(|v|v.set(true));
    let step = catch_unwind(AssertUnwindSafe(||branch.step(&frame,local)));
    sts2_core::REP12_SPECULATIVE.with(|v|v.set(false));
    sts2_core::REP12_OPEN.with(|v|v.set(false));
    sts2_core::combat_loop::REP9B_PRE_DRAW.with(|v|v.set(None));
    let _ = sts2_core::REP12_KNOWN.with(|v|v.replace(0));
    PLAN_C.with(|v|v.borrow_mut().take());
    match step {
        Err(e) if e.downcast_ref::<sts2_core::OpenSettled>().is_some() => ("settled",false),
        Err(e) => match e.downcast_ref::<&str>() {
            Some(&"rep12-draw") => ("unknown_draw",true),
            Some(&"rep12-chance") => ("unknown_rng",true),
            Some(&"rep12-c") => ("complete_C",false),
            _ => ("exception",false),
        },
        Ok(Ok(_)) => ("deterministic",false),
        Ok(Err(_)) => ("execution_error",false),
    }
}

pub(super) fn classify(root: &Driver, salt: u64, limit: usize) -> (Vec<Value>,Value) {
    let mut shell = Driver::from_environment(root.environment().search_copy(salt));
    let frame=shell.observe();
    let view=frame.view();
    let before=view.combat.expect("random scan requires combat");
    let admitted:Vec<_> = view.menu.iter().enumerate().filter(|(i,_)|view.masked!=Some(*i)).collect();
    let mut result=vec![];
    let mut statuses=std::collections::BTreeMap::new();
    for &(idx,action) in admitted.iter().take(limit) {
        let mut branch=shell.clone();
        let (code,unknown)=trial(&mut branch,idx);
        *statuses.entry(code).or_insert(0usize)+=1;
        if !unknown {continue;}
        let (kind,card,target)=match *action {
            RunAction::PlayCard{hand_idx,target} => ("card",Some(hand_idx as usize),target.map(|v|v as usize)),
            RunAction::DrinkPotion{target,..} => ("potion",None,target.map(|v|v as usize)),
            RunAction::EndTurn => ("end_turn",None,None),
            _ => ("other",None,None),
        };
        let partial=branch.environment().night_partial_public().map(|b| {
            let enemy:Vec<_>=before.enemies.iter().zip(&b.enemies).map(|(x,y)|vec![y.hp-x.hp,y.block-x.block]).collect();
            json!({"player":[b.hp-before.hp,b.block-before.block,b.energy-before.energy],"enemy":enemy})
        });
        result.push(json!({"action":idx,"binding":format!("{action:?}"),"event":code,"kind":kind,
            "card":card,"target":target,"partial":partial}));
    }
    (result,json!({"eligible":admitted.len(),"tried":admitted.len().min(limit),
        "capped":admitted.len().saturating_sub(limit),"status":statuses}))
}
