//! Independent public reconstruction for ordinary Act 1 fights.
use crate::public::{board, card, Board, RunFacts};
use serde_json::{json, Value};
use sts2_core::{Action, CombatState, GameVersion, RelicId, StepResult};
use sts2_core::cards::CardId;
use sts2_core::runstate::{RoomType, RunState};
use sts2_core::potions::PotionKind;

pub fn bind(a: &Action) -> Value {
    match a {
        Action::PlayCard {hand_index,target} => json!(["play",hand_index,target]),
        Action::EndTurn => json!(["end"]),
        Action::ResolveChoice {selection} if selection.len() <= 1 => json!(["choice",selection.first()]),
        Action::DrinkPotion {potion_slot,target} => json!(["drink",potion_slot,target]),
        _ => Value::Null,
    }
}

#[derive(Clone)]
pub struct World {
    state: CombatState,
    boundary: Option<(i32,bool)>,
    pub exact: bool,
}
impl World {
    pub fn opening(b: &Board, r: &RunFacts) -> Result<Self,&'static str> {
        if r.act != 1 || b.round != 1 || b.choice.is_some() {return Err("opening phase");}
        let names = b.enemies.iter().map(|e|e.kind.strip_prefix("MonsterId(\"").and_then(|n|n.strip_suffix("\")")).unwrap_or("")).collect::<Vec<_>>();
        let id = match names.as_slice() {
            ["CorpseSlug","CorpseSlug"] => "CORPSE_SLUGS_WEAK",
            ["CorpseSlug","CorpseSlug","CorpseSlug"] => "CORPSE_SLUGS_NORMAL",
            ["SewerClam"] => "SEWER_CLAM_NORMAL",
            ["PunchConstruct"] => "PUNCH_CONSTRUCT_NORMAL",
            ["Seapunk"] => "SEAPUNK_WEAK",
            ["SludgeSpinner"] => "SLUDGE_SPINNER_WEAK",
            ["ShrinkerBeetle"] => "SHRINKER_BEETLE_WEAK",
            ["Nibbit"] => "NIBBITS_WEAK",
            ["Nibbit","Nibbit"] => "NIBBITS_NORMAL",
            ["FuzzyWurmCrawler"] => "FUZZY_WURM_CRAWLER_WEAK",
            ["ShrinkerBeetle","FuzzyWurmCrawler"] => "OVERGROWTH_CRAWLERS",
            ["Toadpole","Toadpole"] => "TOADPOLES_WEAK",
            ["CalcifiedCultist","Seapunk"] => "SEAPUNK_NORMAL",
            _ => return Err("encounter"),
        };
        let enc = sts2_content::encounters::find(id).ok_or("encounter table")?;
        let mut rs = RunState::default();
        rs.game_version=GameVersion::V0_113_0;
        rs.rng=sts2_core::run_rng_set::RunRngSet::new_for(rs.game_version,0);
        rs.set_agent_decisions();
        rs.current_hp=r.hp; rs.max_hp=r.max_hp; rs.gold=r.gold; rs.act_index=r.act;
        rs.total_floor=r.floor; rs.max_potion_slots=r.belt_capacity;
        rs.relics.clear();
        for (name,_) in &r.relics {
            if !matches!(name.as_str(),"BurningBlood"|"Pomander"|"ScrollBoxes"|"GoldenPearl"|"LostCoffer"|"ArcaneScroll"|"SmallCapsule"|"PhialHolster"|"PreciseScissors"|"LeadPaperweight"|"NewLeaf"|"BoomingConch"|"NutritiousOyster"|"FishingRod"|"LavaRock"|"NeowsTalisman"|"NeowsTorment"|"StoneHumidifier"|"Strawberry"|"RegalPillow"|"WarPaint"|"OddlySmoothStone"|"Lantern"|"Kaleidoscope"|"WingedBoots"|"Anchor"|"Vajra"|"BagOfMarbles"|"PotionBelt") { return Err("relic"); }
            rs.relics.push(*RelicId::all().iter().find(|k|format!("{k:?}")==*name).ok_or("relic id")?);
        }
        rs.potions=r.potions.iter().map(|name|PotionKind::ALL.into_iter().chain(PotionKind::V0113_ONLY).find(|k|format!("{k:?}")==*name).ok_or("potion")).collect::<Result<_,_>>()?;
        rs.potion_slot_indices=r.potion_slots.clone();
        rs.master_deck.clear();
        let mut exact=id!="SLUDGE_SPINNER_WEAK" && !id.starts_with("CORPSE_SLUG") && !r.relics.iter().any(|(k,_)|k=="ArcaneScroll");
        for c in &r.deck {
            if !c.enchantments.is_empty() || c.affliction!="None" || c.level>1 {return Err("instance");}
            use CardId::*;
            let kind = match c.kind.as_str() {
                "StrikeIronclad"=>StrikeIronclad,"DefendIronclad"=>DefendIronclad,"Bash"=>Bash,
                "Inflame"=>Inflame,"BodySlam"=>BodySlam,"Anger"=>Anger,"IronWave"=>IronWave,
                "TwinStrike"=>TwinStrike,"Uppercut"=>Uppercut,"Bludgeon"=>Bludgeon,
                "Headbutt"=>Headbutt,"SetupStrikeCard"=>SetupStrikeCard,
                "NeowsFury"=>NeowsFury,"SpoilsMap"=>SpoilsMap,"Hemokinesis"=>Hemokinesis,
                "EvilEye"=>EvilEye,"RageCard"=>RageCard,"BarricadeCard"=>BarricadeCard,"PrepTime"=>PrepTime,
                "ChargeBattery"=>ChargeBattery,"Hologram"=>Hologram,"RuptureCard"=>RuptureCard,"StoneArmor"=>StoneArmor,
                "DarkEmbraceCard"=>{exact=false;DarkEmbraceCard},"SweepingBeam"=>{exact=false;SweepingBeam},
                "Whirlwind"=>Whirlwind,"Thunderclap"=>Thunderclap,"Taunt"=>Taunt,"Tremble"=>Tremble,
                "Breakthrough"=>Breakthrough,"BloodWall"=>BloodWall,"Bloodletting"=>Bloodletting,
                "Injury"=>Injury,"PerfectedStrike"=>PerfectedStrike,"MoltenFist"=>MoltenFist,
                "TrueGrit"=>{exact=false;TrueGrit},"SwordBoomerang"=>{exact=false;SwordBoomerang},
                "Cinder"=>{exact=false;Cinder},"BattleTrance"=>{exact=false;BattleTrance},
                "PommelStrike"=>{exact=false;PommelStrike},"ShrugItOff"=>{exact=false;ShrugItOff},
                _=>return Err("deck mechanics"),
            };
            rs.master_deck.push(sts2_content::cards::v0111::card_pod_for(kind,c.level>0,rs.game_version).ok_or("card")?);
        }
        if r.relics.iter().any(|(k,_)|k=="ArcaneScroll") && rs.master_deck.iter().any(|c| !matches!(c.card_id,CardId::StrikeIronclad|CardId::DefendIronclad|CardId::Bash)) {return Err("exhaust generation");}
        let mut roster=Vec::new();
        for (&(kind,args),e) in enc.monsters.iter().zip(&b.enemies) {
            let spawn=if kind==sts2_core::MonsterKind::CorpseSlug {
                let starter_idx=match e.intent.as_deref(){Some("MultiAttack")=>0,Some("Attack")=>1,Some("Debuff")=>2,_=>return Err("slug rotation")};
                sts2_content::monster_dispatch::MonsterSpawnArgs::CorpseSlug{starter_idx}
            }else{args};
            roster.push((kind,spawn,e.max_hp));
        }
        let mut s=sts2_content::run_bridge::enter_combat_from_roster_for_encounter(&rs,&roster,enc.member_slots_in(rs.game_mode),RoomType::Monster,sts2_core::run_room_gen::encounter_is_weak(id));
        // Exchangeable opening cards. No innate, draw listener, or deck-instance reference
        // observable by any admitted card. The full Board is checked after installation.
        if !s.player.pinned_top.is_empty() || !s.player.pinned_bottom.is_empty() || b.hand.len()!=s.player.hand.len(){return Err("opening deal");}
        let mut pool=s.player.draw.iter().chain(&s.player.hand).copied().collect::<Vec<_>>();
        s.player.hand.clear();
        for fact in &b.hand {
            let i=pool.iter().position(|u|card(&s,*u)==*fact).ok_or("dealt instance")?;
            s.player.hand.push(pool.remove(i));
        }
        s.player.draw=pool.into_iter().collect();
        if board(&s)!=*b{return Err("opening projection");}
        Ok(Self{state:s,boundary:None,exact})
    }
    pub fn sample(&self,seed:u64)->Self{
        let mut n=self.clone();
        n.state.run_rng=sts2_core::run_rng_set::RunRngSet::new_for(n.state.game_version,seed);
        use rand::{SeedableRng,seq::SliceRandom};
        sts2_core::blindfold::belief_root(&mut n.state,seed);
        n.state.player.deferred_draw_order=false;
        let start=n.state.player.pinned_top.len();
        let end=n.state.player.draw.len()-n.state.player.pinned_bottom.len();
        let mut bag=n.state.player.draw[start..end].to_vec();
        bag.sort_by_cached_key(|u|card(&n.state,*u));
        bag.shuffle(&mut rand::rngs::StdRng::seed_from_u64(seed ^ 0xd193b5ac));
        n.state.player.draw[start..end].copy_from_slice(&bag);
        n
    }
    fn action(&self,key:&Value)->Result<Action,&'static str>{
        if key.is_null() || self.boundary.is_some() || self.state.is_over{return Err("binding");}
        sts2_core::legal_actions(&self.state).into_iter().find(|a|bind(a)==*key).ok_or("binding")
    }
    pub fn step(&self,key:&Value)->Result<Self,&'static str>{
        let a=self.action(key)?;
        // Potion choice remains L0.2's responsibility. Its branch can introduce
        // new card mechanics outside this posterior domain.
        if matches!(a,Action::DrinkPotion{..}){return Err("potion transition");}
        let mut n=self.clone();
        let (step,c)=sts2_core::combat_loop::engine_step(&mut n.state,a);
        if matches!(step,StepResult::IllegalPlay|StepResult::InvalidTarget){return Err("kernel binding");}
        n.boundary=c;Ok(n)
    }
    pub fn condition(&self,key:&Value,b:&Board)->Result<Self,&'static str>{
        let tries=if key==&json!(["end"]) || !self.exact {192} else {1};
        for i in 0..tries {
            let mut n=self.sample(0x41e10000+i).step(key)?;
            if let Some((draw,side))=n.boundary.take(){sts2_core::combat_loop::engine_resume_draw(&mut n.state,draw,side);}
            if board(&n.state)==*b{return Ok(n);}
        }
        Err("observation rejection budget")
    }
    pub fn packet(&self,r:&RunFacts)->Value{
        use crate::inference::{Lightweight,Model};
        let b=board(&self.state);
        let legal=if b.terminal.is_some() || self.boundary.is_some(){vec![]}else{sts2_core::legal_actions(&self.state).into_vec()};
        let suggested=crate::search_input::input(b.clone(),legal.clone(),&[],Some(r)).and_then(|o|Lightweight.batch(&[&o])[0].best());
        json!({"board":b,"bindings":legal.iter().map(bind).collect::<Vec<_>>(),"suggested":suggested,"boundary":self.boundary})
    }
}
