// Write-only forensic channel. Never armed during speculative evaluations.
pub type TgEvent=(u8,u32,i32,i32,i32,Vec<(u32,i32)>,String);
std::thread_local!{
 pub static TG_MEASURE:std::cell::RefCell<Option<Vec<TgEvent>>>=const{std::cell::RefCell::new(None)};
}
pub fn tg_side(s:&CombatState)->i32 {
 s.powers.iter().find(|p|p.kind==PowerKind::Surrounded).map_or(-1,|p|p.counter)
}
pub fn tg_mark(s:&CombatState,what:u8,actor:u32,prior:i32){
 TG_MEASURE.with_borrow_mut(|o|{
  if let Some(log)=o{
   let enemy=s.creatures.iter().filter(|e|s.enemy_uids.iter().any(|z|z.0==e.id)).map(|c|(c.id.get(),c.current_hp)).collect();
   let m=s.creatures.iter().find(|e|e.id.get()==actor).and_then(|e|e.ai.as_ref()).map(|ai|ai.current_state_id().to_string()).unwrap_or_default();
   log.push((what,actor,s.player.current_hp,prior,tg_side(s),enemy,m))
  }
 })
}
