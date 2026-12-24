// Optional diagnostic. Compare two *already visited*, adjacent orders AFTER the same
// first action. C, death, chance, pending and unsupported actions are never in this table.
// A cache hit can replace a rank computation; never skip native edges, quote or merge options.
#[derive(Default)]
struct Certificate{
    between:std::collections::HashMap<Vec<usize>,Board>,
    seen:Vec<([Key;3],spire_engine::environment::Environment,Board,Vec<usize>,Vec<usize>)>,
    stats:[u64;8],
}
impl Certificate{
 fn ranked(&mut self,v:View,d:&Driver,path:&[usize],events:&std::collections::HashMap<Vec<usize>,Key>,
           init:&Context<'_>)->Vec<usize>{
  let tick=Instant::now();
  let before=v.combat.unwrap();
  if path.len()==2&&before.choice.is_none(){
     self.between.insert(path.to_vec(),before.clone());
  }
  let mut save=None;
  if path.len()==3&&before.choice.is_none(){
   let ab=[events[&path[..1]],events[&path[..2]],events[path]];
   if let Some(mid)=self.between.get(&path[..2]){
    let [z,a,b]=ab;
    if a.0!=b.0&&ab.iter().all(|k|(k.0 as usize)<init.n&&init.cards[k.0 as usize].kind==1){
     self.stats[0]+=1;
     let prior=por::rank(v,3,path);
     let mut already=false;
     for (seq,env,other,order,out) in &self.seen{
      if seq!=&[z,b,a]{continue}
      self.stats[1]+=1;already=true;
      let same_mid=other==mid;
      self.stats[2]+=same_mid as u64;
      let same=env.perf_equal(d.environment());
      self.stats[3]+=same as u64;
      self.stats[4]+=env.perf_relaxed(d.environment()) as u64;
      let strict=same&&env.perf_strict(d.environment());
      self.stats[5]+=strict as u64;
      if same_mid&&strict&&*order==prior&&!init.hazard&&!init.counters&&
         init.s.targets.iter().zip(&before.enemies).all(|(t,e)|(t.hp>0)==(e.hp>0)) {
          self.stats[6]+=1;self.stats[7]+=por::ns(tick);
          return out.clone()
      }
     }
     if !already&&self.seen.len()<48{save=Some((ab,d.environment().clone(),mid.clone(),prior))}
    }
   }
  }
  self.stats[7]+=por::ns(tick);
  let order=rank(v,3,path);
  if let Some((a,b,c,e))=save{self.seen.push((a,b,c,e,order.clone()))}
  order
 }
}
