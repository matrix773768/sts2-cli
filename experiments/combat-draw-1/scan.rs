//! Observation only, called after the hand becomes public. No keys used for planning.
use super::*;
use spire_engine::public::CardFact;
use kernel9::Position;
#[derive(Default)]
pub struct Probe{
 cards:BTreeMap<CardFact,usize>,pub views:Vec<V>,pub laws:Vec<V>,
 paths:HashSet<Vec<usize>>,n:[u64;4],table:BTreeMap<String,usize>
}
fn intern<K:Ord+Clone>(m:&mut BTreeMap<K,usize>,k:&K)->usize{
 if let Some(v)=m.get(k){return *v}
 let j=m.len();m.insert(k.clone(),j);j
}
impl Probe{
 pub fn begin(&mut self,p:&Position,b:&Board,parent:(usize,usize,usize),d:usize,reach:f64,lane:usize){
  self.paths.clear();self.n=[0;4];
  let h=b.hand.iter().map(|c|intern(&mut self.cards,c)).collect::<Vec<_>>();
  let bag=b.bag.iter().map(|(c,n)|(intern(&mut self.cards,c),*n)).collect::<Vec<_>>();
  let mut x=b.clone();x.hand.clear();x.bag.clear();
  let ctx=intern(&mut self.table,&serde_json::to_string(&x).unwrap());
  x.hand=b.hand.clone();x.bag=b.bag.clone();
  for e in x.enemies.iter_mut(){e.hp=0}
  let rest=intern(&mut self.table,&serde_json::to_string(&x).unwrap());
  let eff=b.enemies.iter().map(|a|a.hp).collect::<Vec<_>>();
  self.views.push(json!([d,b.turn,reach,lane,h,bag,ctx,rest,eff,b.top.len(),b.bottom.len(),b.discard.len(),b.choice.is_some(),b.energy,parent,p.s.player.draw.len()]));
 }
 pub fn path(&mut self,path:&Vec<usize>,ns:u64){
  let k=if self.paths.insert(path.clone()){0}else{2};
  self.n[k]+=1;self.n[k+1]+=ns;
 }
 pub fn end(&mut self){self.views.last_mut().unwrap().as_array_mut().unwrap().push(json!(self.n))}
 pub fn law(&mut self,p:&Position,z:&Position,due:i32,count:usize,prob:f64,lane:usize,i:usize,j:usize){
  let (b,c)=(&p.s.player,&z.s.player);
  self.laws.push(json!([lane,i,j,b.draw.len(),c.draw.len(),b.discard.len(),c.discard.len(),due,count,prob,
    z.s.turn_number()>p.s.turn_number(),z.s.is_over,b.pinned_top.len(),b.pinned_bottom.len(),b.hand.len(),c.hand.len()]));
 }
 pub fn finish(&self)->V{json!([self.views,self.laws,self.cards.len()])}
}
