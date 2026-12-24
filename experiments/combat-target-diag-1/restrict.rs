//! Segment state is local to a trajectory. Never derived from future damage.
//! Creature handles are used for equality only. Memory is not the Wide ranking mark.
use super::*;
#[derive(Copy,Clone,Default,Debug,serde::Serialize)]
pub(super) struct Mem{pub id:Option<u32>,pub used:u16,pub forced:u16}
#[derive(Copy,Clone,Default)]
pub(super) struct Rules{pub limit:Option<u16>,pub fixed:Option<u32>,pub split:bool,pub wide:bool}
fn ordinary(v:View,i:usize,wide:bool)->Option<(usize,usize)>{
 if let PlayCard{hand_idx:h,target:Some(t)}=v.menu[i]{
   let card=&v.combat.unwrap().hand[h];
   if card.card_type=="Attack" && (wide||matches!(card.kind.as_str(),
    "StrikeIronclad"|"TwinStrike"|"PerfectedStrike"|"Anger"|"IronWave"|"Spite"|"Unrelenting"|"Hemokinesis"|"Bludgeon"|"BodySlam"|"GiantRock"|"Rampage"|"SetupStrikeCard"|"PommelStrike"|"SwiftStrike"|"MindBlast"|"AshenStrike"|"UltimateStrike"|"Slice"|"Shiv"|"DingyDagger")){return Some((h,t as usize))}
 }
 None
}
fn available(v:View,ids:&[u32],h:usize,id:u32)->bool{
 v.menu.iter().enumerate().any(|(j,a)|v.masked!=Some(j)&&matches!(a,
    PlayCard{hand_idx:x,target:Some(t)} if *x==h&&ids[*t as usize]==id))
}
impl Mem{
 fn moved(mut self,v:View,i:usize,ids:&[u32],wide:bool)->Self{
   if let Some((h,t))=ordinary(v,i,wide){
     let goal=ids[t];
     if let Some(prev)=self.id{
       if goal!=prev{
         if available(v,ids,h,prev){self.used+=1}else{self.forced+=1}
       }
     }
     self.id=Some(goal)
   }
   self
 }
 pub(super) fn set(&mut self,v:View,i:usize,ids:&[u32],r:Rules){
    *self=self.moved(v,i,ids,r.wide);
    assert!(r.limit.is_none_or(|k|self.used<=k),"committed outside segment cap")
 }
 pub(super) fn filter(&self,v:View,d:&Driver,order:&mut Vec<usize>,r:Rules,root:bool){
    if r.limit.is_none(){return;}
    let fixed=r.fixed.filter(|_|self.id.is_none());
    let only=if self.used>=r.limit.unwrap(){self.id.or(fixed)}else{fixed};
    if let Some(uid)=only{
      let ids=d.environment().roster_identity().unwrap();
      order.retain(|&i|ordinary(v,i,r.wide).is_none_or(|(h,t)|ids[t]==uid|| !available(v,&ids,h,uid)))
    }
    if root && r.split && self.id.is_none()&&order.len()>1{
      // Keep the Wide reference. Move one action per target to the front of the root queue.
      let mut a=vec![order[0]];let mut tail=vec![];
      let mut seen=vec![];
      if let Some((_,t))=ordinary(v,order[0],r.wide){seen.push(t)}
      for &z in order.iter().skip(1){
        if let Some((_,t))=ordinary(v,z,r.wide){
          if !seen.contains(&t){seen.push(t);a.push(z);continue;}
        }
        tail.push(z);
      }
      a.extend(tail);*order=a;
    }
    assert!(!order.is_empty());
 }
}
#[derive(Clone,Copy,Default,serde::Serialize)]
pub(super) struct State{pub n:Mem,pub w:Mem}
#[derive(Default)]
pub(super) struct Tree{
 pub root:State,pub rules:Rules,pub detail:bool,pub choice:Vec<Value>,pub lines:Vec<Value>,
 pub count:[u64;10],pub offered:Vec<Value>, pub kills:Vec<Value>,
 pub cache:std::collections::HashMap<Vec<usize>,State>,
}
impl Tree{
 pub(super) fn new(root:State,rules:Rules,detail:bool)->Self{
    Self{root,rules,detail,..Self::default()}
 }
 pub(super) fn get(&self,path:&[usize])->State{
   if path.is_empty(){self.root}else{self.cache[path]}
 }
 pub(super) fn decide(&mut self,d:&Driver,v:View,m:State,order:&mut Vec<usize>,root:bool){
   let old=order.len();
   let mut cards=0; let mut attacks=0;
   for &i in order.iter(){
    cards+=ordinary(v,i,false).is_some()as u64;
    attacks+=ordinary(v,i,true).is_some()as u64;
   }
   self.count[0]+=attacks;self.count[1]+=cards;
   let cm=if self.rules.wide{m.w}else{m.n};
   cm.filter(v,d,order,self.rules,false);
   self.count[2]+=(old-order.len())as u64;
   self.count[3]+=1;
   if root{self.count[4]=order.len()as u64}
 }
 pub(super) fn visit(&mut self,d:&Driver,v:View,i:usize,m:&mut State,path:&[usize]){
    let ids=d.environment().roster_identity().unwrap();
    let n=ordinary(v,i,false);let w=ordinary(v,i,true);
    if w.is_some(){self.count[5]+=1}
    if n.is_some(){self.count[6]+=1}
    if self.detail{
      let (h,t)=match v.menu[i]{PlayCard{hand_idx:h,target}=> (Some(h),target),_=> (None,None)};
      let keys=d.environment().tg_ids();
      let legal=h.map(|j|v.menu.iter().enumerate().filter_map(|(k,a)|match a{
       PlayCard{hand_idx:x,target:Some(t)} if v.masked!=Some(k)&&*x==j=>Some(ids[*t as usize]),_=>None}).collect::<Vec<_>>());
      self.lines.push(json!([path,h.map(|j|keys.0[j]),t.map(|x|ids[x as usize]),legal,
         h.map(|j|&v.combat.unwrap().hand[j].kind),n.is_some(),w.is_some(),
         v.combat.unwrap().energy,t.map(|x|v.combat.unwrap().enemies[x as usize].hp)]));
      tg::start()
    }
    m.n=m.n.moved(v,i,&ids,false);m.w=m.w.moved(v,i,&ids,true);
    if let Some(cap)=self.rules.limit{assert!((if self.rules.wide{m.w}else{m.n}).used<=cap)}
 }
 pub(super) fn landed(&mut self,path:&[usize]){
    if !self.detail{return}
    let ev=tg::stop();
    for event in ev.as_array().unwrap(){
      if event[0]==5 {self.kills.push(json!([path,event]));}
    }
 }
 pub(super) fn label(&mut self,m:State){
    self.count[7]+=1;self.count[8]+=(m.n.used>0)as u64;self.count[9]+=(m.n.used>1)as u64;
    if self.detail {self.choice.push(json!(m));}
 }
 pub(super) fn result(self)->Value{
    json!({"count":self.count,"root":self.root,"labels":self.choice,"edges":self.lines,"hits":self.kills})
 }
}
