    pub fn visible_boss(&self) -> Option<&'static str> {
        let s=&self.rm.run_state;
        if s.act_index!=1 || s.current_act_map.as_ref()?.boss.is_none() {return None;}
        s.generated_rooms.first().map(|r|r.boss_id)
    }
    pub fn card_projection(&self, actions:&[RunAction],extended:bool) -> Option<Vec<(Vec<public::CardFact>,i32)>> {
        let r=&self.rm;
        let s=&r.run_state;
        if r.phase()!=Phase::CardReward || r.card_offer_choose_screen() || actions.is_empty()
            || (!extended && !actions.iter().all(|a|matches!(a,RunAction::PickCardReward{..}))) || !actions.iter().any(|a|matches!(a,RunAction::PickCardReward{..})) {return None;}
        // These listeners can change other resources, counters, or the deck on add.
        use sts2_core::RelicId::*;
        if s.owns_active_relic(BookOfFiveRings) {return None;}
        if !extended && [DarkstonePeriapt,BingBong,LuckyFysh,FresnelLens].iter().any(|id|s.owns_active_relic(*id)){return None;}
        if s.owns_active_relic(LuckyFysh) && [Ectoplasm,BowlerHat,DragonFruit].iter().any(|id|s.owns_active_relic(*id)){return None;}
        let mut choices=Vec::new();
        for action in actions {
            let mut additions=Vec::new();
            if let RunAction::PickCardReward{idx:Some(i)}=*action {
                let bundle=r.card_reward_bundles();
                let single=[*r.card_reward_options().get(i)?];
                let ids=bundle.map_or(&single[..],|b|&b[i][..]);
                for id in ids {
                    let up=bundle.is_none() && r.card_reward_upgraded_flags().get(i)==Some(&true);
                    let mut card=sts2_core::build_card_for_version(*id,up,s.game_version)?;
                    if bundle.is_none(){if let Some(e)=r.card_reward_enchantments().get(i){card.enchantments=*e;}}
                    let mut detached=s.clone();
                    detached.modify_card_being_added_to_deck(&mut card);
                    let fact=public::CardFact::new(&card,card.local_cost().into());
                    if s.owns_active_relic(DarkstonePeriapt) && fact.card_type=="Curse"{return None;}
                    additions.push(fact);
                    if s.owns_active_relic(BingBong){
                        detached.modify_card_being_added_to_deck(&mut card);
                        additions.push(public::CardFact::new(&card,card.local_cost().into()));
                    }
                }
            }
            let gold=if s.owns_active_relic(LuckyFysh){15*additions.len() as i32}else{0};
            choices.push((additions,gold));
        }
        Some(choices)
    }
