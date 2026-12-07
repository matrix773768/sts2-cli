impl Environment {
    // The validation wire is never connected to either model.
    pub fn ceiling02_audit(&self, opening: bool) -> serde_json::Value {
        use serde_json::json;
        let r = &self.rm.run_state;
        let s = self.rm.combat.as_ref();
        let source = self.ceiling01_source_audit();
        let monsters = s.map(|battle| battle.enemy_uids.iter().filter_map(|uid| {
            battle.creatures.iter().find(|unit| unit.id == uid.0).map(|unit| json!({
                "uid": uid.0, "model": format!("{:?}", unit.monster_id),
                "current": unit.ai.as_ref().map(|a| a.current_state_id()),
                "ai": format!("{:?}", unit.ai), "history": format!("{:?}", unit.intent_history)
            }))
        }).collect::<Vec<_>>());
        json!({
            "version": format!("{}", r.game_version),
            "opening": if opening {source.clone()} else {serde_json::Value::Null},
            "run_rng": source["run_rng"], "combat_rng": s.map(|combat| format!("{:?}", combat.run_rng)),
            "physical_combat": source["physical_combat"], "monsters": monsters,
            "choice_uids": s.and_then(|battle| battle.pending_choice.as_ref()).map(|choice|
                choice.options.iter().map(|option| option.card_uid.map(|uid| uid.0)).collect::<Vec<_>>()),
            "encounter": self.encounter(), "ended": self.outcome().map(|x| format!("{x:?}"))
        })
    }
}
