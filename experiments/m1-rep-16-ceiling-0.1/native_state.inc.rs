impl Environment {
    // Compare native states, not the per-action observation revision token.
    pub fn ceiling01_matches(&self, other: &Self) -> bool {
        self.rm.run_state == other.rm.run_state && self.rm.combat == other.rm.combat
            && self.rm.phase() == other.rm.phase() && self.history == other.history
    }

    pub fn ceiling01_source_audit(&self) -> serde_json::Value {
        use serde_json::json;
        let run = &self.rm.run_state;
        let combat = self.rm.combat.as_ref();
        let active_map = run.current_act_map.as_ref().map(|map| {
            let mut active: std::collections::BTreeSet<_> = map.grid.values().copied().collect();
            active.extend([map.start, map.boss, map.second_boss].into_iter().flatten());
            active.iter().map(|&i| {
                let point = map.point(i);
                json!({"col": point.coord.col, "row": point.coord.row, "type": point.point_type,
                    "edges": point.children.iter().filter(|c| active.contains(c)).map(|&c| {
                        let coord = map.point(c).coord;
                        [coord.col, coord.row]
                    }).collect::<Vec<_>>()})
            }).collect::<Vec<_>>()
        });
        let neow = run.neow_offers.as_ref().map(|offer| [
            offer.positive_1.snake_case_id(), offer.positive_2.snake_case_id(), offer.cursed.snake_case_id()
        ]);
        let card = |state: &sts2_core::CombatState, id: &sts2_core::CardUid| {
            let canonical = sts2_core::card_by_uid(&state.cards, *id).expect("card exists in native store");
            json!({"uid": id.0, "kind": format!("{:?}", canonical.card_id),
                "upgrade": u16::from(canonical.upgraded) + u16::from(canonical.extra_upgrades),
                "enchantments": format!("{:?}", canonical.enchantments),
                "affliction": format!("{:?}", canonical.affliction), "runtime": format!("{canonical:?}")})
        };
        json!({"run_rng": format!("{:?}", run.rng), "active_map": active_map, "neow_offers": neow,
            "physical_combat": combat.map(|s| {
                let player = &s.player;
                let zones = [
                    ("hand", player.hand.as_slice()), ("draw", player.draw.as_slice()),
                    ("discard", player.discard.as_slice()), ("exhaust", player.exhaust.as_slice()),
                    ("play", player.play.as_slice()) ];
                let ordered = zones.iter().map(|(zone, ids)| (*zone, ids.iter()
                    .map(|id| card(s, id)).collect::<Vec<_>>())).collect::<std::collections::BTreeMap<_, _>>();
                json!({"zones": ordered, "relics": format!("{:?}", s.relics),
                    "potion_native_slots": player.potion_slot_indices.as_slice(),
                    "enemy_uids": s.enemy_uids.iter().map(|uid| uid.0).collect::<Vec<_>>(),
                    "phase": format!("{:?}", s.phase), "side": format!("{:?}", s.side),
                    "pending": format!("{:?}", s.pending_choice)})
            })
        })
    }
}
