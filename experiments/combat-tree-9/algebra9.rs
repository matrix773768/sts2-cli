//! Independent solo action algebra. Input is a public, deferred combat store.
//! Reuse version-pinned hook operators (cost, damage, powers, pile movement).
//! Only the indicated residual effects use the general rule registry.
use crate::{Action,CombatState,StepResult,CreatureUid,CardUid,combat_loop as turn,lattice9 as law};
use crate::cards::CardId;
use crate::powers::PowerKind;
pub fn transition(s:&mut CombatState,a:Option<Action>,discard:usize)->StepResult{
 assert!(law::active()&&s.player.deferred_draw_order && s.allies.is_empty());
 s.relics.ensure_plan();
 let mut result=match a{
  Some(Action::PlayCard{hand_index,target})=>turn::formula9(s,hand_index,target),
  Some(Action::EndTurn)=>{
   let mut last=StepResult::Advanced;
   for i in 0..turn::END_TURN_PHASE_COUNT{
    if i==3{last=turn::roster9(s)}
    else{law::math();last=turn::end_turn_phase(s,i)}
    if !matches!(last,StepResult::Advanced){break}
   }
   last
  }
  Some(Action::DrinkPotion{potion_slot,target})=>{
   let kind=s.player.potions[potion_slot as usize];
   law::borrow(||format!("drink/{kind:?}"),||crate::drink_potion(s,potion_slot,target,None))
  }
  Some(Action::ResolveChoice{selection})=>law::borrow(||"select".into(),||{
   if let Some(replay)=s.enemy_side_replay.take(){turn::replay_enemy_side(s,*replay,selection,false)}
   else{let r=crate::resolve_choice_action(s,&selection,true);crate::end_combat_after_pick(s,r)}
  }),
  None=>{law::math();s.discard_potion(discard).unwrap();StepResult::Advanced}
  _=>panic!("non-solo action")
 };
 if crate::surface_parked_hook_choice(s){result=StepResult::PendingChoice}
 result
}
pub fn effect(s:&mut CombatState,u:CardUid,id:CardId,t:Option<CreatureUid>){
 use crate::card_effects::*;
 use CardId::*;
 let prev=s.resolving_card.replace(u);
 let up=i32::from(resolving_card_upgraded(s));
 let dmg=resolving_card_base_damage(s);
 let block=resolving_card_base_block(s);
 // Order is significant (Iron Wave, Bash, draws, Skittish).
 if matches!(id,DefendIronclad|IronWave|ShrugItOff|FlameBarrierCard|Taunt){gain_block_player(s,block);}
 if matches!(id,StrikeIronclad|Bash|Bludgeon|PommelStrike|IronWave|TwinStrike|Cinder|Anger|FlashOfSteel|Headbutt|Unrelenting|SetupStrikeCard|UltimateStrike|DingyDagger|MoltenFist|Uppercut){
  let n=if id==TwinStrike{resolving_card_attack_hits(s,2)}else{1};
  for _ in 0..n{let _=deal_damage_player_to_enemy(s,t.unwrap(),dmg);}
 }
 match id{
  StrikeIronclad|DefendIronclad|Bludgeon|IronWave|TwinStrike=>(),
  Bash=>{apply_power_to_enemy(s,t.unwrap(),PowerKind::Vulnerable,2+up);}
  PommelStrike|ShrugItOff=>{let _=crate::cards::draw_via_state(s,if id==PommelStrike{1+up}else{1});}
  Uppercut=>{
   apply_power_to_enemy(s,t.unwrap(),PowerKind::Weak,1+up);
   apply_power_to_enemy(s,t.unwrap(),PowerKind::Vulnerable,1+up)
  }
  UltimateStrike|DingyDagger=>(),
  BlightStrike=>{
   let hit=deal_damage_player_to_enemy_full(s,t.unwrap(),dmg);
   apply_power_to_enemy(s,t.unwrap(),PowerKind::Doom,hit.total_damage);
  }
  MoltenFist|Dismantle|Bully=>{
   let target=t.unwrap();
   let v=s.creatures.iter().find(|c|c.id==target.0).and_then(|c|c.powers.iter().find_map(|p|
    s.powers.get_by_id(p.0).filter(|e|e.kind==PowerKind::Vulnerable).map(|e|e.amount))).unwrap_or(0);
   if id==MoltenFist{
    if v>0{apply_power_to_enemy(s,target,PowerKind::Vulnerable,v)}
   }else{
    let hits=if id==Bully{1}else{resolving_card_attack_hits(s,if v>0{2}else{1})};
    let damage=if id==Bully{dmg+(2+up)*v}else{dmg};
    for _ in 0..hits{let _=deal_damage_player_to_enemy(s,target,damage);}
   }
  }
  PerfectedStrike=>{
   let p=&s.player;
   let count=p.hand.iter().chain(&p.draw).chain(&p.discard).chain(&p.exhaust).chain(&p.play)
    .filter(|u|s.cards[u.0.get()as usize-1].has_tag(crate::cards::CardTag::Strike)).count()as i32;
   let _=deal_damage_player_to_enemy(s,t.unwrap(),dmg+(2+up)*count);
  }
  FeedingFrenzyCard=>{
   if let Some(u)=s.player.creature_uid{
    for k in [PowerKind::Strength,PowerKind::FeedingFrenzy]{apply_power_to_creature(s,u,k,5+2*up);}
   }
  }
  SwordBoomerang=>{
   for _ in 0..resolving_card_attack_hits(s,3+up){
    let Some(e)=s.get_random_enemy()else{break};let _=deal_damage_player_to_enemy(s,e,dmg);
   }
  }
  Stomp=>{let _=deal_damage_to_all_alive_enemies(s,dmg,crate::hooks::ValueProps::MOVE,originating_card_id(s));}
  Beckon=>(),
  Production=>{s.gain_energy(2+up);}
  EvilEye=>{for _ in 0..if s.combat_log.cards_exhausted_this_turn>0{2}else{1}{gain_block_player(s,block);}}
  ExpectAFight=>{
   gain_block_player(s,block);
   let set=s.player.hand.iter().copied().filter(|u|{
     let c=&s.cards[u.0.get()as usize-1]; c.card_type==crate::cards::CardType::Attack&&!c.is_x_cost()
   }).collect::<Vec<_>>();
   for uid in set{s.add_card_cost_reduction_until_played(uid,1);}
  }
  Relax=>{
   gain_block_player(s,block);
   if let Some(uid)=s.player.creature_uid{
    for k in [PowerKind::DrawCardsNextTurn,PowerKind::EnergyNextTurn]{apply_power_to_creature(s,uid,k,2+up);}
   }
  }
  Spite=>{
   let n=if s.combat_log.hp_lost_this_turn>0{2+up}else{1};
   for _ in 0..resolving_card_attack_hits(s,n){let _=deal_damage_player_to_enemy(s,t.unwrap(),dmg);}
  }
  Whirlwind=>{
   let n=resolving_card_attack_hits(s,resolving_card_x_value(s));
   for _ in 0..n{let _=deal_damage_to_all_alive_enemies(s,dmg,crate::hooks::ValueProps::MOVE,originating_card_id(s));}
  }
  Rampage=>{
   use crate::cards::VarKey::RampageDamage as Key;
   let i=u.0.get()as usize-1;let bonus=s.cards[i].combat_var(Key);
   let _=deal_damage_player_to_enemy(s,t.unwrap(),dmg+bonus);
   let change=if resolving_card_upgraded(s){10}else{5};
   s.cards[i].set_combat_var(Key,bonus+change);
  }
  InfernoCard=>{
   apply_power_to_creature(s,s.player.creature_uid.unwrap(),PowerKind::Inferno,6+3*up);
   if let Some(v)=s.player_power_uids().into_iter().find(|k|s.powers.get_by_id(k.0).is_some_and(|p|p.kind==PowerKind::Inferno)){
    let q=s.powers.get_mut_by_id(v.0).unwrap();q.counter=q.counter.saturating_add(1)
   }
  }
  BloodWall|Offering=>{
   use crate::hooks::{ValueProps as V,CreatureRef};
   if s.player.current_hp>0{
    let _=turn::apply_damage_to_player(s,CreatureRef::Player,if id==Offering{6}else{2},V::UNBLOCKABLE.union(V::UNPOWERED),None);
   }
   if id==Offering{s.gain_energy(2);let _=crate::cards::draw_via_state(s,3+2*i32::from(resolving_card_upgraded(s)));}
   else{gain_block_player(s,resolving_card_base_block(s));}
  }
  BattleTrance=>{
   let was=s.pending_draw_resume.is_some();
   let _=crate::cards::draw_via_state(s,3+up);
   if !s.park_draw_then(was,crate::DrawThen::BattleTrance){
    apply_power_to_creature(s,s.player.creature_uid.unwrap(),PowerKind::NoDraw,1);
   }
  }
  Cinder=>{
   let n=s.player.hand.len();
   if n>0{
    let i=s.run_rng.combat_card_selection.next_int_exclusive(0,n as i32)as usize;
    let uid=s.player.hand[i];
    if turn::exhaust_may_begin(s){
     use crate::cards::PileKind::*;
     let c=s.cards[uid.0.get()as usize-1];
     let _=crate::cards::move_card(&mut s.player,uid,Hand,Exhaust);
     turn::fire_after_card_exhausted(s,c.card_id,uid,None,c.tags,c.card_type);
    }
   }
  }
  FlashOfSteel=>{let _=crate::cards::draw_via_state(s,1);}
  Headbutt if turn::combat_is_ending(s)=>(),
  Headbutt=>{
   use crate::cards::PileKind;
   match s.player.discard.len(){
    0=>(),1=>{let u=s.player.discard.remove(0);s.player.draw.insert(0,u);crate::cards::pin_top(&mut s.player,u)}
    _=>{
     let list=s.player.discard.iter().map(|&uid|{
      let c=crate::card_by_uid(&s.cards,uid).unwrap();
      crate::ChoiceOption{card_id:c.card_id,upgraded:c.upgraded,card_uid:Some(uid),source_pile:Some(PileKind::Discard)}
     }).collect();
     s.request_card_choice(crate::ChoiceKind::PutBack,list,1,1,false);
    }
   }
  }
  Anger=>{if let Some(copy)=resolving_card_inst(s).copied(){let _=spawn_card_into_pile(s,copy,crate::card_effects::PileKind::Discard);}}
  Taunt=>apply_power_to_enemy(s,t.unwrap(),PowerKind::Vulnerable,1+up),
  Thunderclap|Breakthrough|Hemokinesis=>{
   use crate::hooks::{ValueProps as V,CreatureRef};
   if id!=Thunderclap&&s.player.current_hp>0{
    let _=turn::apply_damage_to_player(s,CreatureRef::Player,if id==Breakthrough{1}else{2},V::UNBLOCKABLE.union(V::UNPOWERED),None);
   }
   let d=resolving_card_base_damage(s);
   if id==Hemokinesis{let _=deal_damage_player_to_enemy(s,t.unwrap(),d);}
   else{
    let _=deal_damage_to_all_alive_enemies(s,d,V::MOVE,originating_card_id(s));
    if id==Thunderclap{
     if let Some(ls)=s.thunderclap_vulnerable_targets(){s.thunderclap_vulnerable(ls);}
     else{for u in s.enemy_uids.clone(){if s.creatures.iter().any(|c|c.id==u.0&&c.current_hp>0){apply_power_to_enemy(s,u,PowerKind::Vulnerable,1)}}}
    }
   }
  }
  RageCard|StampedeCard|RuptureCard|Unrelenting|SetupStrikeCard=>{
   let (k,n)=match id{
    RageCard=>(PowerKind::Rage,3+2*up),StampedeCard=>(PowerKind::Stampede,1),
    RuptureCard=>(PowerKind::Rupture,1+up),Unrelenting=>(PowerKind::FreeAttack,1),
    _=>(PowerKind::SetupStrike,3+up)
   };
   let me=s.player.creature_uid.unwrap();
   apply_power_to_creature(s,me,k,n);
   if id==SetupStrikeCard{apply_power_to_creature(s,me,PowerKind::Strength,n)}
  }
  Inflame=>{apply_power_to_creature(s,s.player.creature_uid.unwrap(),PowerKind::Strength,2+up);}
  FlameBarrierCard=>{apply_power_to_creature(s,s.player.creature_uid.unwrap(),PowerKind::FlameBarrier,4+2*up);}
  _=>{law::borrow(||format!("effect/{id:?}"),||crate::card_effects::dispatch(s,id,t));s.resolving_card=prev;return}
 }
 law::math();s.resolving_card=prev;
}


pub fn project(s:&mut CombatState){
 s.for_each_enemy_side_snapshot(project);
 s.run_rng=crate::run_rng_set::RunRngSet::new_for(s.game_version,0);
 s.rng=crate::dotnet_rng::Rng::from_search_seed(0);
 crate::blindfold::canonicalize_unknown_middle(&mut s.player);
 s.player.deferred_draw_order=true;
}
