// Metadata for accounting and reward computation. Never included in policy features.
impl Environment {
    pub fn encounter(&self) -> Option<(&'static str, &'static str,u8)> {
        use sts2_content::encounters::{by_index,EncounterTier};
        use sts2_core::runstate::RoomType;
        let s=&self.rm.run_state;
        if self.rm.phase()!=Phase::Combat {return None}
        if s.event_combat.is_some() {return Some(("event","Special",0))}
        let enc=by_index(s.current_encounter_idx?)?;
        let room=s.current_room?.room_type;
        let (tier, stage)=match (room,enc.tier) {
            (RoomType::Boss,EncounterTier::Boss)=>("Boss",match s.act_index {
                1=>1,2=>2,3 if s.at_second_boss_point()=>4,3 if s.awaiting_second_boss()=>3,_=>panic!("unknown boss node")}),
            (RoomType::Monster,EncounterTier::Weak)=>("Weak",0),
            (RoomType::Monster,EncounterTier::Normal)=>("Normal",0),
            (RoomType::Elite,EncounterTier::Elite)=>("Elite",0),
            _=>("Special",0),
        };
        Some((enc.id,tier,stage))
    }
    pub fn finish_surrogate(&mut self, loss:i32)->Option<(i32,i32,bool)> {
        let (_,tier,_) = self.encounter()?;
        if !matches!(tier,"Weak"|"Normal"|"Elite") { return None }
        // Trial on a copy. A phase transition, revival or other exceptional
        // outcome keeps the original combat available for real execution.
        let mut trial=self.rm.clone();
        let hp=trial.combat.as_ref()?.player.current_hp;
        let survived=hp>loss;
        trial.debug_set_player(Some((hp-loss).max(0)),None,None);
        let combat=trial.combat.as_mut()?;
        if survived {
            for uid in &combat.enemy_uids {
                if let Some(c)=combat.creatures.iter_mut().find(|c|c.id==uid.0){c.current_hp=0;}
            }
            sts2_core::combat_loop::check_combat_end(combat);
            if !combat.is_over || !combat.player_won {return None}
        }
        trial.resolve_combat_fast(0.,survived);
        let post=trial.run_state.current_hp;
        self.rm=trial;
        self.rm.bind_pending_event();
        self.revision=identity();
        self.opening=false;
        Some((hp,post,survived))
    }
    pub fn boss_progress(&self,id:&str)->(i32,i32,u32) {
        // Use terminal HP after the last action, including healing and damage
        // during the enemy turn. Unmapped multipart/respawning bosses score 0 on loss.
        let c=self.rm.combat.as_ref().unwrap();
        let target=match id {
          "CEREMONIAL_BEAST_BOSS"=>"CeremonialBeast","VANTOM_BOSS"=>"Vantom",
          "WATERFALL_GIANT_BOSS"=>"WaterfallGiant","LAGAVULIN_MATRIARCH_BOSS"=>"LagavulinMatriarch",
          "SOUL_FYSH_BOSS"=>"SoulFysh","KNOWLEDGE_DEMON_BOSS"=>"KnowledgeDemon",
          "THE_INSATIABLE_BOSS"=>"TheInsatiable","AEONGLASS_BOSS"=>"Aeonglass", _=>""};
        let (now,max)=c.creatures.iter().filter(|x|x.species.is_some_and(|k| {
            use sts2_core::MonsterKind::*;
            match id {
                "KAISER_CRAB_BOSS"=>matches!(k,Crusher|Rocket),
                "QUEEN_BOSS"=>matches!(k,Queen|TorchHeadAmalgam),
                "THE_KIN_BOSS"=>matches!(k,KinPriest),
                _=>format!("{k:?}")==target,
            }
        })).fold((0,0),|(hp,max),v|(hp+v.current_hp.clamp(0,v.max_hp),max+v.max_hp));
        (now,max,c.turn_number().into())
    }
}
