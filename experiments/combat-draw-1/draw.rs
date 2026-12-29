//! One cache per decision root. No future values, hidden order or externally assigned labels.
use super::*;
use kernel9::*;
use spire_engine::public::CardFact;
use crate::facts5::Facts;
use std::collections::HashMap;
type Key=[i32;11];
struct Plan{origin:usize,lane:usize,layout:Vec<(usize,usize,u32)>}
struct Piece{key:(u32,u32,i32,bool),root:usize,lane:usize,rows:Facts}
pub const PREFIX:u32=1;
pub const REVERSE:u32=2;
pub const DIRECT:u32=4;
pub const CARDS:u32=8;
pub const CHANCE:u32=16;
pub const CHECK:u32=32;
pub const TEMPLATE:u32=64;
pub const COUNTS:u32=128;
thread_local!{pub static MODE:std::cell::Cell<u32>=const{std::cell::Cell::new(0)};}
#[derive(Default)]
pub struct Share{
 pub flags:u32,pub seen:usize,pub lane:usize,pub prev:usize,
 plans:HashMap<Key,Plan>,parts:HashMap<CardFact,Vec<Piece>>,
 // Chance reuse requires the entire projected state as well as the event coordinate.
 events:Vec<(Position,usize,f64,f64,After,u64,usize)>,
 pub n:[u64;32],pub probe:Vec<V>
}
impl Share{
 pub fn start(&mut self){self.flags=MODE.with(|x|x.get())}
 pub fn on(&self,f:u32)->bool{self.flags&f!=0}
 pub fn audit(&self)->V{json!([self.n,self.parts.len(),self.plans.len(),self.events.len(),self.probe])}
 pub fn set(&mut self,number:usize,branch:usize){
    self.seen=number;self.lane=branch;
 }
 pub fn add(&mut self,out:&mut Facts,c:&CardFact,z:u32,i:u32,n:i32,kept:bool){
    let key=(z,i,n,kept);
    if !self.on(CARDS){crate::nn9::direct(out,c,z,i,n,kept);return}
    self.n[0]+=1;
    if let Some(old)=self.parts.get(c).and_then(|v|v.iter().find(|a|a.key==key)){
       self.n[1]+=1;self.n[2]+=u64::from(old.root!=self.seen);self.n[3]+=u64::from(old.lane!=self.lane);
       combine(out,&old.rows);return
    }
    if self.n[0]-self.n[1]>4096{self.n[4]+=1;crate::nn9::direct(out,c,z,i,n,kept);return}
    let mut block=Facts::default();
    crate::nn9::direct(&mut block,c,z,i,n,kept);combine(out,&block);
    self.parts.entry(c.clone()).or_default().push(Piece{key,root:self.seen,lane:self.lane,rows:block});
 }
}
fn combine(dst:&mut Facts,x:&Facts){
  dst.rows.extend_from_slice(&x.rows);dst.flags|=x.flags;dst.holes+=x.holes;dst.defs+=x.defs;
}
fn masks(k:&Key)->Vec<(usize,usize,u32)>{
 let mut needs=vec![(0,0,0u32)];
 let mut cost=vec![0];
 for j in 0..10{
    let c=k[j];if c==i32::MIN{continue}
    for i in 0..needs.len(){
        if c+cost[i]>k[10]{continue}
        needs.push((i,j,needs[i].2|(1<<j)));cost.push(c+cost[i]);
    }
 }
 needs
}
impl Share{
 // The inverse relation is indexed by legal positions and current costs. An entry
 // is (parent recipe, additional hand slot, total mask); damage is never reused.
 pub fn order(&mut self,b:&Board,ops:&[Binding],styles:&[usize])->Vec<Vec<usize>>{
    if !self.on(REVERSE){return styles.iter().map(|&s|por9::choices(b,ops,s)).collect()}
    let mut sums=[[0i32;3];10];let mut used=0u32;
    for op in ops{if let Action::PlayCard{hand_idx,..}=op.run{used|=1<<hand_idx}}
    let mut top=[(0i32,0u32);3];
    let focus=b.enemies.iter().enumerate().filter(|(_,e)|e.hp>0).min_by_key(|(_,e)|e.hp+e.block);
    let active=used!=0&&b.hand.len()<=10;
    if active{
        let mut key=[i32::MIN;11];key[10]=b.energy;
        let gap=por9::incoming(b);
        for (i,x)in b.hand.iter().enumerate(){
            if used&(1<<i)==0{continue}
            key[i]=if x.cost<0{b.energy}else{x.cost};
            sums[i]=[if x.card_type=="Attack"{por9::hit(x,b,focus.map(|v|v.1)).max(0)}else{0},
                if x.block>0{(x.block+por9::power(&b.powers,"Dexterity")).max(0)}else{0},
                if por9::booster(&x.kind)||x.card_type=="Power"{25}else if por9::reveal(&x.kind){10}else{0}];
        }
        self.n[5]+=1;self.n[6]+=styles.len()as u64;
        let tmp;
        let fast=self.on(TEMPLATE);
        let plan=if fast&&self.plans.contains_key(&key){
            let p=self.plans.get(&key).unwrap();
            self.n[7]+=1;self.n[8]+=u64::from(p.origin!=self.seen);self.n[9]+=u64::from(p.lane!=self.lane);
            &p.layout
        }else if fast&&self.plans.len()<512{
            &self.plans.entry(key).or_insert_with(||Plan{origin:self.seen,lane:self.lane,layout:masks(&key)}).layout
        }else{tmp=masks(&key);&tmp};
        self.n[10]+=(plan.len()-1)as u64;
        self.n[11]+=((plan.len()-1)*styles.len())as u64;
        let mut values=Vec::with_capacity(plan.len());values.push([0;3]);
        for &(i,j,m) in &plan[1..]{
            let [a,b0,c]=values[i];let [x,y,z]=sums[j];let(d,g,u)=(a+x,b0+y,c+z);
            values.push([d,g,u]);
            let bonus=if focus.is_some_and(|(_,e)|d>=e.hp+e.block){if por9::alive(b)==1{1000}else{95}}else{0};
            for &s in styles{
                let score=d*if s==1{6}else{3}+g.min(gap)*if s==2{15}else{8}+u+bonus;
                if score>top[s].0{top[s]=(score,m)}
            }
        }
    }
    styles.iter().map(|&s|{
        let mut a=ops.iter().map(|op|{
            let mut r=por9::rank(b,op.run,s as u8);
            if active{if let Action::PlayCard{hand_idx,target}=op.run{
                if top[s].1&(1<<hand_idx)!=0{r+=340}
                if target.is_some()&&target==focus.map(|v|v.0 as u32){r+=33}
            }}
            (std::cmp::Reverse(r),op.index)
        }).collect::<Vec<_>>();
        a.sort_unstable();let ans=a.into_iter().map(|(_,i)|i).collect::<Vec<_>>();
        if self.on(CHECK){assert_eq!(ans,por9::choices(b,ops,s));self.n[12]+=1}
        ans
    }).collect()
 }
}
pub fn event(w:&mut Work,p:&Position,op:&Binding,r:f64,fee:f64,lane:usize)->Res<After>{
 let use_cache=w.share.on(CHANCE);let measure=w.share.on(COUNTS);
 if !use_cache&&!measure{return edge(w,p,op,Some(r),fee)}
 let t=Instant::now();
 w.share.n[17]+=1;
 let entry=w.share.events.iter().find(|(prior,k,rank,c,_,_,_)|
     *k==op.index&&*rank==r&&*c==fee&&prior.spent==p.spent&&prior.borrowed==p.borrowed&&prior.s==p.s);
 let hit=entry.map(|x|(x.4.clone(),x.5,x.6));
 w.share.n[18]+=ns(t);
 if let Some((v,gas,l))=&hit{
    w.share.n[19]+=1;w.share.n[20]+=u64::from(lane!=*l);
    if use_cache&&!w.share.on(CHECK){w.fuel+=gas;return Ok(v.clone())}
 }
 let gas=w.fuel;let clock=Instant::now();
 let y=edge(w,p,op,Some(r),fee)?;
 let took=ns(clock);w.share.n[21]+=took;
 if let Some((v,_,_))=hit{
    assert_eq!((y.law.lo,y.law.p,y.stop,y.pos.spent),(v.law.lo,v.law.p,v.stop,v.pos.spent));
    assert!(y.pos.s==v.pos.s);
    w.share.n[22]+=took;
 }else if w.share.events.len()<512{
    w.share.events.push((p.clone(),op.index,r,fee,y.clone(),w.fuel-gas,lane))
 }
 Ok(y)
}
