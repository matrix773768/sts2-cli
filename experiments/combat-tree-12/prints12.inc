  GiantRock|Pillage|AshenStrike|FightMe=>{
   let target=t.unwrap();
   let damage=if id==AshenStrike{dmg+(3+up)*s.player.exhaust.len()as i32}else{dmg};
   let hits=if id==FightMe{resolving_card_attack_hits(s,2)}else{1};
   for _ in 0..hits{let _=deal_damage_player_to_enemy(s,target,damage);}
   if id==Pillage{s.pillage_draw_loop(false);}
   if id==FightMe{
    apply_power_to_creature(s,s.player.creature_uid.unwrap(),PowerKind::Strength,3+up);
    let find=|s:&CombatState|s.creatures.iter().find(|c|c.id==target.0)
     .and_then(|c|c.powers.iter().find(|p|s.powers.get_by_id(p.0).is_some_and(|v|v.kind==PowerKind::Strength)).copied());
    let new=find(s).is_none();
    apply_power_to_enemy(s,target,PowerKind::Strength,1);
    if new{
     if let Some(key)=find(s){s.powers.get_mut_by_id(key.0).unwrap().applier=s.player.creature_uid;}
    }
   }
  }
  Tremble|Dominate=>{
   let target=t.unwrap();
   apply_power_to_enemy(s,target,PowerKind::Vulnerable,if id==Tremble{3+up}else{1+up});
   if id==Dominate{
    let n=s.creatures.iter().find(|c|c.id==target.0).and_then(|c|c.powers.iter().find_map(|p|
     s.powers.get_by_id(p.0).filter(|v|v.kind==PowerKind::Vulnerable).map(|v|v.amount))).unwrap_or(0);
    if n>0{apply_power_to_creature(s,s.player.creature_uid.unwrap(),PowerKind::Strength,n);}
   }
  }
  Conflagration|Exterminate=>{
   let n=4+if id==Conflagration{up}else{0};
   for _ in 0..resolving_card_attack_hits(s,n){
    let _=deal_damage_to_all_alive_enemies(s,dmg,crate::hooks::ValueProps::MOVE,originating_card_id(s));
   }
  }
  Soul=>{
   let plus=s.player.play.last().is_some_and(|u|s.cards[u.0.get()as usize-1].upgraded);
   crate::cards::draw_via_state(s,2+i32::from(plus));
  }
  Restlessness=>{
   if s.player.hand.is_empty(){
    let waiting=s.pending_draw_resume.is_some();
    crate::cards::draw_via_state(s,2+up);
    let then=if up==0{crate::DrawThen::Restlessness}else{crate::DrawThen::RestlessnessPlus};
    if !s.park_draw_then(waiting,then){s.gain_energy(2+up);}
   }
  }
