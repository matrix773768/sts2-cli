//! Capture the starting enemy identities, and read just those identities at settlement.
use crate::environment::Environment;
use serde_json::{json, Value};

pub fn opening(env: &Environment) -> Value {
    let c = env.rm.combat.as_ref().expect("new Boss combat");
    json!(c.creatures.iter().filter(|x| c.enemy_uids.iter().any(|id| id.0 == x.id)).filter_map(|x|
        x.species.map(|kind| (x.id.get(), format!("{kind:?}"), x.current_hp.max(0), x.max_hp)))
        .collect::<Vec<_>>())
}

pub fn remaining(env: &Environment, opening: &Value) -> Value {
    let c = env.rm.combat.as_ref().expect("settled Boss combat");
    let roster = opening.as_array().expect("frozen enemy identities");
    json!(roster.iter().map(|r| {
        let id = r[0].as_u64().expect("native creature id");
        if let Some(x) = c.creatures.iter().find(|x| u64::from(x.id.get()) == id) {
            json!([id, x.species.map(|kind| format!("{kind:?}")), x.current_hp.max(0), x.max_hp])
        } else {
            // Defeated enemies that leave the store still contribute their opening bar.
            json!([id, r[1], 0, r[3]])
        }
    }).collect::<Vec<_>>())
}
