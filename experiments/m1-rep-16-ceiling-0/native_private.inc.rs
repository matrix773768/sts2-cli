// Injected only in the isolated bridge build. This method is never called by the public wire.
impl Environment {
    pub fn ceiling0_private(&self) -> serde_json::Value {
        let s = self.rm.combat.as_ref().expect("combat root");
        let r = &self.rm.run_state;
        let draw: Vec<_> = s.player.draw.iter().map(|uid| {
            let card = sts2_core::card_by_uid(&s.cards, *uid).expect("live draw instance");
            serde_json::json!([uid.0, format!("{:?}", card.card_id), card.upgraded])
        }).collect();
        let state = sts2_core::parity::combat_state_to_bridge_state(s);
        let monsters: Vec<_> = s.enemy_uids.iter()
            .map(|uid| format!("{:?}", s.creatures.iter().find(|c| c.id == uid.0)))
            .collect();
        serde_json::json!({
            "publicly_unavailable": true, "game": format!("{:?}", s.game_version),
            "physical_draw": draw, "run_rng_exact_debug": format!("{:?}", r.rng),
            "combat_rng_exact_debug": format!("{:?}", s.run_rng),
            "legacy_rng_exact_debug": format!("{:?}", s.rng),
            "combat_parity_format": state, "monsters_exact_debug": monsters,
            "pending_choice_exact_debug": format!("{:?}", s.pending_choice)
        })
    }
}
