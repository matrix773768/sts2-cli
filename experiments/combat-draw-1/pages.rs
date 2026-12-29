//! Public per-card projections reused across hands. Index only within one solver call.
use super::*;
use draw::{Share,CHECK};
use facts5::Facts;
use spire_engine::public::{CardFact,card,Choice,Enemy};
use sts2_core::{CombatState,CardUid,PowerUid,card_by_uid,cards::Card};
use std::collections::HashMap;
const SLIM:u32=256;
pub const PAGES:u32=512;
pub const SUFFIX:u32=1024;
pub struct Record{
 card:Card,cost:i32,fact:Rc<CardFact>,rows:Vec<((u32,u32,i32,bool),Facts,usize,usize)>,
}
#[derive(Default)]
pub struct Bank{by_uid:HashMap<CardUid,usize>,pages:Vec<Record>}
impl Share{
 fn find(&mut self,s:&State,u:CardUid)->usize{
    let c=card_by_uid(&s.cards,u).unwrap();
    let cost=sts2_core::hooks::effective_card_cost(s,u);
    self.n[23]+=1;
    if let Some(&j)=self.bank.by_uid.get(&u){
        let item=&self.bank.pages[j];
        if item.cost==cost&&item.card==*c{self.n[24]+=1;return j}
        self.n[25]+=1;
    }
    let j=self.bank.pages.len();
    self.bank.pages.push(Record{card:*c,cost,fact:Rc::new(card(s,u)),rows:vec![]});
    self.bank.by_uid.insert(u,j);
    j
 }
 fn emit(&mut self,r:&mut Facts,j:usize,z:u32,i:u32,n:i32,k:bool){
    let record=&mut self.bank.pages[j];let key=(z,i,n,k);
    self.n[0]+=1;
    if let Some((_,f,origin,lane))=record.rows.iter().find(|v|v.0==key){
       self.n[1]+=1;self.n[2]+=(self.seen!=*origin)as u64;self.n[3]+=(self.lane!=*lane)as u64;
       draw::combine(r,f)
    }else{
       let mut f=Facts::default();nn9::direct(&mut f,&record.fact,z,i,n,k);
       draw::combine(r,&f);record.rows.push((key,f,self.seen,self.lane))
    }
 }
 pub fn from_zones(&mut self,s:&State,r:&mut Facts){
    let p=&s.player;
    for(i,&u)in p.hand.iter().enumerate(){
        let j=self.find(s,u);
        self.emit(r,j,0,i as u32+1,1,p.retain_this_turn.contains(&u))
    }
    let mut bag=BTreeMap::new();
    for &u in &p.draw{
       if !p.pinned_top.contains(&u)&&!p.pinned_bottom.contains(&u){
           let j=self.find(s,u);let k=self.bank.pages[j].fact.clone();
           bag.entry(k).or_insert((j,0)).1+=1;
       }
    }
    for (j,n) in bag.into_values(){self.emit(r,j,1,0,n,false)}
    for (z,zone) in [p.discard.as_slice(),p.exhaust.as_slice(),p.play.as_slice(),p.pinned_top.as_slice(),p.pinned_bottom.as_slice()].into_iter().enumerate(){
       for (i,&u) in zone.iter().enumerate(){
           let j=self.find(s,u);self.emit(r,j,2+z as u32,i as u32+1,1,false)
       }
    }
 }
 pub fn view(&mut self,s:&State)->Board{
    if !self.on(SLIM){return board(s)}
    let mut v=thin(s);
    if self.on(PAGES){
        for &u in &s.player.hand{
            let j=self.find(s,u);
            v.hand.push((*self.bank.pages[j].fact).clone())
        }
    }else{v.hand=s.player.hand.iter().map(|u|card(s,*u)).collect()}
    if self.on(CHECK){
        let mut x=board(s);
        x.bag.clear();x.discard.clear();x.exhaust.clear();x.play.clear();x.top.clear();x.bottom.clear();
        assert!(x==v);self.n[26]+=1;
    }
    v
 }
}
