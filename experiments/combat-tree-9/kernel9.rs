use super::*;
use std::panic::{catch_unwind,AssertUnwindSafe,resume_unwind};
#[derive(Default)]
pub struct Work{
 pub math:u64,pub general:u64,pub generic:BTreeMap<String,u64>,pub calls:u64,pub rejoin:u64,
 pub network:u64,pub prob:u64,pub menus:u64,pub opens:u64,pub refine:u64,pub fuel:u64,pub rolled:u64,
 pub rule_ns:u64,pub switch_ns:u64,pub prob_ns:u64,pub net_ns:u64,pub menu_ns:u64,
 pub checks:u64,pub gcross:u64,pub covered:u64,pub pending:u64,
 pub inspect:bool,pub closed:bool,pub trace:bool,pub lim:u64,
}
impl Work{
 pub fn receipt(&self)->V{json!({"m":self.math,"g":self.general,"borrow":self.generic,"calls":self.calls,
 "rejoin":self.rejoin,"back":self.gcross,"net":self.network,"prob":self.prob,"menus":self.menus,
 "opens":self.opens,"refine":self.refine,"fuel":self.fuel,"rolled":self.rolled,"checks":self.checks,
 "rule_ns":self.rule_ns,"bridge_ns":self.switch_ns,"prob_ns":self.prob_ns,"net_ns":self.net_ns,"menu_ns":self.menu_ns,
 "full_law":self.covered,"deferred":self.pending})}
}
#[derive(Clone)]
pub struct Binding{pub op:Option<Op>,pub index:usize,pub run:Action}
pub fn menu(s:&State)->Vec<Binding>{
 let mut out=Vec::new();
 for op in sts2_core::legal_actions(s){
  let run=match &op{
   Op::PlayCard{hand_index,target}=>Action::PlayCard{hand_idx:*hand_index as usize,target:target.map(u32::from)},
   Op::EndTurn=>Action::EndTurn,
   Op::DrinkPotion{potion_slot,target}=>Action::DrinkPotion{potion_slot:*potion_slot as usize,target:target.map(u32::from)},
   Op::ResolveChoice{selection}=>match selection.as_slice(){
    []=>Action::CombatResolveChoice{option:None},[j]=>Action::CombatResolveChoice{option:Some(*j as usize)},
    x=>Action::CombatResolveChoiceTakeFirst{count:x.len()as u8}},
   _=>panic!("unsupported binding {op:?}"),
  };
  out.push(Binding{op:Some(op),index:out.len(),run})
 }
 if s.pending_choice.is_none()&&!s.is_over{
  for potion_slot in 0..s.player.potions.len(){out.push(Binding{op:None,index:out.len(),run:Action::DiscardPotion{potion_slot}})}
 }
 out
}
#[derive(Clone)]
pub struct Position{pub s:Rc<State>,pub spent:f64,pub borrowed:bool}
pub struct After{pub pos:Position,pub law:law::Interval,pub stop:Option<&'static str>}
fn preturn(_: &State,n:i32,_:bool){
 if n== -12 {resume_unwind(Box::new("turn9"))}
}
fn apply(p:&Position,b:&Binding,r:Option<f64>,refcheck:bool,trace:bool)->Res<(State,law::Interval,Option<&'static str>,i32)>{
 let mut s=(*p.s).clone();let d=match b.run{Action::DiscardPotion{potion_slot}=>potion_slot,_=>0};
 law::begin(r.unwrap_or(0.5),trace,r.is_none());
 use sts2_core::{combat_loop::REP9B_PRE_DRAW as hook,StepResult as Step};
 tr::clear();tr::set_armed(true);
 if r.is_none(){hook.with(|h|h.set(Some(preturn)))}
 let y=catch_unwind(AssertUnwindSafe(||{
  if refcheck{
   if let Some(a)=&b.op{sts2_core::apply(&mut s,a.clone())}
   else{s.discard_potion(d).unwrap();Step::Advanced}
  }else{algebra9::transition(&mut s,b.op.clone(),d)}
 }));
 hook.with(|h|h.set(None));tr::set_armed(false);
 let z=law::finish();
 assert_eq!(tr::dropped(),0);
 let paid=tr::take().into_iter().filter(|v|v.target_id=="rep9d_hp").map(|x|(x.hp_before-x.hp_after).max(0)).sum();
 let stop=match y{
  Ok(Step::InvalidTarget|Step::IllegalPlay)=>return Err(format!("illegal {:?}",b.run)),
  Ok(_)=>None,
  Err(e)=>match e.downcast_ref::<&str>(){
   Some(&"turn9")=>Some("start"),
   Some(&"unknown9")=>Some(if z.draw{"draw"}else{"random"}),
   _ if law::DISABLE.with(|v|v.get())&&e.is::<String>()=>return Err(format!("disabled/{}",e.downcast::<String>().unwrap())),
   _=>resume_unwind(e)
  }
 };
 Ok((s,z,stop,paid))
}
pub fn edge(w:&mut Work,p:&Position,b:&Binding,r:Option<f64>,fee:f64)->Res<After>{
 let tick=Instant::now();
 let (s,z,stop,paid)=apply(p,b,r,false,w.trace)?;
 let ns=ns(tick);w.rule_ns+=ns;w.switch_ns+=z.bridge;
 let borrowed=!z.borrowed.is_empty();
 if borrowed{
  if w.closed{return Err(format!("disabled/{:?}",z.borrowed))}
  w.general+=1;
  for k in &z.borrowed{*w.generic.entry(k.to_owned()).or_default()+=1;}
  w.calls+=z.borrowed.len() as u64;
  if stop.is_none(){w.rejoin+=1}
 }else{w.math+=1;if p.borrowed{w.gcross+=1}}
 w.fuel+=32+z.choices as u64*3;
 if w.inspect{
  let (other,law,halt,loss)=apply(p,b,r,true,true)?;
  if other!=s||law.p!=z.p||law.lo!=z.lo||loss!=paid||halt!=stop{
   let left=format!("{s:?}");let right=format!("{other:?}");let offset=left.bytes().zip(right.bytes()).position(|(a,b)|a!=b).unwrap_or(0);
   eprintln!("first mismatch {} {:?}",offset,z.borrowed);
   for line in [left,right]{eprintln!("{}",String::from_utf8_lossy(&line.as_bytes()[offset.saturating_sub(90)..(offset+210).min(line.len())]));}
   return Err(format!("differential {:?} pay={paid}/{loss} p={}/{} stop={stop:?}/{halt:?} board={} ",b.run,z.p,law.p,board(&other)==board(&s)))
  }
  w.checks+=1;
 }
 Ok(After{pos:Position{s:Rc::new(s),spent:p.spent+fee+paid as f64,borrowed},law:z,stop})
}
pub fn project(d:&Driver,f:&Frame,salt:Option<u64>)->Res<Position>{
 let mut s=d.environment().cd_native().combat.as_ref().unwrap().clone();
 if let Some(seed)=salt{sts2_core::blindfold::blindfold_root(&mut s,seed)}
 algebra9::project(&mut s);
 let a=menu(&s);let v=f.view();
 if &board(&s)!=v.combat.unwrap(){return Err("projection".into())}
 if v.masked.is_some()||!a.iter().map(|x|x.run).eq(v.menu.iter().copied()){
  return Err(format!("binding {:?}/{:?}",a.iter().map(|x|x.run).collect::<Vec<_>>(),v.menu))
 }
 Ok(Position{s:Rc::new(s),spent:0.,borrowed:false})
}
