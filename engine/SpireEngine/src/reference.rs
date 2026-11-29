//! Small migration cases included in the CORE export.
use crate::belief::PublicRoot;
use serde_json::{json, Value};
use sts2_core::{cards::CardId::*, Action};
pub(crate) fn cases() -> Result<Value, String> {
    let n = PublicRoot::laboratory(
        &[
            (Headbutt, false),
            (PommelStrike, true),
            (SwordBoomerang, false),
            (InfernalBlade, false),
        ],
        &[
            (DefendIronclad, false),
            (DefendIronclad, false),
            (StrikeIronclad, true),
        ],
        &[(StrikeIronclad, false), (DefendIronclad, true)],
    )?;
    let menu = n.legal();
    let mut rows = vec![];
    for (i, a) in menu.iter().enumerate() {
        let Action::PlayCard { hand_index, target } = a else {
            continue;
        };
        if *target == Some(1) {
            continue;
        }
        let edge = n.expand(i);
        let mut decisions = vec![];
        for (_, c) in &edge.children {
            if c.observe().choice.is_some() {
                let legal = c.legal();
                for (j, action) in legal.iter().enumerate() {
                    let reply = c.expand(j);
                    decisions.push(json!({"action":format!("{action:?}"),"unresolved":reply.unresolved,"tops":reply.children.iter().map(|(_,b)|b.observe().top).collect::<Vec<_>>()}));
                }
            }
        }
        rows.push(json!({"hand_slot":hand_index,"action":format!("{a:?}"),"physical":edge.physical_steps,"outcomes":edge.children.len(),"mass":edge.children.iter().map(|c|c.0).sum::<f64>(),"unresolved":edge.unresolved,"decisions":decisions}));
    }
    Ok(json!(rows))
}
