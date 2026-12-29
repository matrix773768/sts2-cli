// Included in combat_loop for hook access. One solo enemy phase. Take a
// simultaneous survivor snapshot, respect live redirects & interruptible kills.
pub(crate) fn roster9(s:&mut CombatState)->StepResult{
 use crate::lattice9 as law;
 use crate::powers::PowerKind::*;
 if s.is_over{return if s.player_won{StepResult::CombatWon}else{StepResult::CombatLost}}
 if extra_player_turn_pending(s){return StepResult::Advanced}
 if [Illusion,Adaptable,Reattach].iter().any(|&kind|s.powers.present_kinds().contains(kind)){
  return law::borrow(||"revival".into(),||end_turn_phase(s,3))
 }
 let v=act9(s);
 if !matches!(v,StepResult::Advanced){return finish_enemy_side_capture(s,v)}
 v
}
fn act9(s:&mut CombatState)->StepResult{
 use crate::lattice9 as law;
 use crate::powers::PowerKind::*;
 let actors:Vec<_>=s.enemy_uids.iter().filter_map(|&u|{
  let c=crate::creature_by_id(&s.creatures,u.0)?;
  (c.current_hp>0&&c.intent.is_some()).then_some((u,c.intent))
 }).collect();
 law::math();
 for (j,&(u,initial)) in actors.iter().enumerate(){
  let live=crate::creature_by_id(&s.creatures,u.0);
  if live.is_some_and(|c|c.current_hp<=0&&!c.powers.iter().any(|id|
     s.powers.get_by_id(id.0).is_some_and(|p|matches!(p.kind,Reattach|Illusion|Adaptable|SteamEruption|PainfulStabs)))){continue}
  let intent=live.map_or(initial,|c|c.intent);
  let name=live.and_then(|c|c.ai.as_ref()).map(|a|a.current_state_id());
  if let Some(k)=crate::creature_pos(&s.creatures,u.0){
   let c=&mut s.creatures[k];if c.current_hp>0{if let Some(ai)=c.ai.as_mut(){ai.begin_move()}}
  }
  let end=perform_intent(s,u,intent);
  if let Some(k)=crate::creature_pos(&s.creatures,u.0){
   let c=&mut s.creatures[k];
   if c.current_hp>0{
    if let (Some(ai),Some(code))=(c.ai.as_mut(),name){ai.on_move_performed_state(code)}
    if !s.is_over&&!matches!(end,StepResult::CombatWon|StepResult::CombatLost){
     if let Some(h)=intent{c.intent_history.record(h)}
    }
   }
  }
  if matches!(end,StepResult::CombatWon|StepResult::CombatLost){return end}
  if s.is_over{return if s.player_won{StepResult::CombatWon}else{StepResult::CombatLost}}
  dispatch_after_death_listeners(s);
  if s.pending_choice.as_ref().is_some_and(|c|c.kind==crate::ChoiceKind::MonsterCurseSelect){
   s.pending_enemy_exec_resume=Some(crate::PendingEnemyExecResume{acting:smallvec::SmallVec::from_slice(&actors),next_index:j+1});
   return StepResult::PendingChoice
  }
 }
 s.phase=CombatPhase::EnemyTurnEnd;StepResult::Advanced
}
