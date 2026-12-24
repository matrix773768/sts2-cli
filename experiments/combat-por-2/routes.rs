// Root-only itinerary scheduling. Native nodes and sibling frontiers remain owned by open_plan.
// The terminal code here can observe an actual stop. It cannot manufacture one.
#[derive(Clone)]
struct Proposal{keys:Vec<Key>,score:i32,f:Feat,kind:u8}
fn choose(c:&Context<'_>,lines:&[Best],v:View,k:usize)->Vec<Proposal>{
 let mut list=lines.to_owned();
 list.sort_by_key(|b|std::cmp::Reverse(b.q));
 let mut keep=Vec::<Proposal>::new();
 let mut firsts=Vec::new();
 let mut selected=Vec::new();
 let aux=[0usize,1,2,3,4]; // high, kill, save block, grow, status
 let mut push=|b:&Best,kind:u8|{
   if selected.len()>=k{return}
   let head=b.line.ids[0];
   if selected.contains(&(head,b.f)){return}
   selected.push((head,b.f));firsts.push(head);
   let mut keys=b.line.ids[..b.line.len].to_vec();
   // After a predicted death the continuation requires a fresh target observation.
   if b.f[3]==0{keys.push(END)}
   keep.push(Proposal{keys,score:b.q,f:b.f,kind});
 };
 for m in aux{
   let line=list.iter().max_by_key(|b|{
    let f=b.f;
    (match m{0=>0,1=>f[3],2=>f[1]-f[2],3=>f[6]+f[8]+f[10],_=>f[4]+f[5]+f[9]},b.q)
   });
   if let Some(b)=line{push(b,m as u8)}
 }
 drop(push);
 // Reserve distinct first bindings (including enemy index), then diverse resource vectors.
 for pass in 0..2{
  for b in &list{
   if keep.len()>=k{break}
   let first=b.line.ids[0];
   if selected.contains(&(first,b.f))||pass==0&&firsts.contains(&first)||pass==1&&selected.iter().any(|(_,f)|*f==b.f){continue}
   let mut keys=b.line.ids[..b.line.len].to_vec();
   if b.f[3]==0{keys.push(END)}
   keep.push(Proposal{keys,score:b.q,f:b.f,kind:5+pass});
   firsts.push(first);selected.push((first,b.f))
  }
 }
 // These are observation requests, not quotations. Whether they reveal anything is
 // determined by the native barrier at execution. No suffix is allowed after a request.
 let mut deep=0;
 for i in 0..v.menu.len(){
  if v.masked==Some(i){continue}
  let a=key(v,i);let ix=a.0 as usize;
  if ix>=c.n || c.cards[ix].kind!=2{continue}
  keep.push(Proposal{keys:vec![a],score:0,f:[0;F],kind:7});
  if deep>=3{continue}
  for b in &list{
   if b.f[3]>0 || b.line.ids[..b.line.len].iter().any(|x|x.0==a.0){continue}
   let mut s=c.s;
   for &u in &b.line.ids[..b.line.len]{s=c.add(s,u).unwrap()}
   let card=c.cards[ix];
   if s.e<card.cost&&!(card.attack&&s.free>0){continue}
   let mut keys=b.line.ids[..b.line.len].to_vec();keys.push(a);
   keep.push(Proposal{keys,score:b.q,f:b.f,kind:8});deep+=1;break
  }
 }
 keep
}
type Ids=([Option<sts2_core::CardUid>;N],[Option<sts2_core::CreatureUid>;M]);
struct Request{index:usize,path:Vec<usize>,progress:State}
pub(super) struct Router<'a>{
    cert:Certificate,opt:Options,plans:Vec<Proposal>,pending:Vec<Request>,origin:Option<Ids>,initial:&'a Board,
    ctx:Option<Context<'a>>,events:std::collections::HashMap<Vec<usize>,Key>,
    stats:[u64;24],labels:Vec<Value>,log:Vec<Value>,stamps:Vec<Value>,alive:bool,
}
impl<'a> Router<'a>{
 pub(super) fn new(root:&Driver,v:View<'a>)->Self{
  let (o,plans)=RUN.with_borrow_mut(|x|(x.opt,std::mem::take(&mut x.plans)));
  let init=v.combat.unwrap();
  let ctx=if o.mode==2||o.teacher||o.reduce{context(init)}else{None};
  let mut pending=Vec::new();let mut stats=[0;24];
  if let Some(c)=ctx.as_ref(){
   for (i,p)in plans.iter().enumerate(){
    if let Some(first)=(0..v.menu.len()).find(|&k|Some(k)!=v.masked && key(v,k)==p.keys[0]){
     pending.push(Request{index:i,path:vec![first],progress:c.s});
     stats[0]+=1;stats[1]+=(p.kind==7)as u64;stats[2]+=(p.kind==8)as u64;
    }else{stats[3]+=1}
   }
  }
  Router{cert:Default::default(),opt:o,origin:ctx.as_ref().map(|_|root.environment().por_identity()),ctx,initial:init,plans,pending,stats,
     events:Default::default(),labels:vec![],log:vec![],stamps:vec![],alive:false}
 }
 fn identify(&self,v:View,ids:Ids,n:usize)->Key{
   let old=self.origin.unwrap();
   match v.menu[n]{
    PlayCard{hand_idx,target}=>{
     let Some(u)=ids.0.get(hand_idx).copied().flatten()else{return STOP};
     let Some(j)=old.0.iter().position(|x|*x==Some(u))else{return STOP};
     if v.combat.unwrap().hand[hand_idx].kind!=self.initial.hand[j].kind{return STOP}
     let mut t=ANY;
     if let Some(x)=target{
      let Some(u)=ids.1.get(x as usize).copied().flatten()else{return STOP};
      let Some(e)=old.1.iter().position(|k|*k==Some(u))else{return STOP};
      if self.initial.enemies[e].kind!=v.combat.unwrap().enemies[x as usize].kind{return STOP}
      t=e as u8;
     }
     Key(j as u8,t)
    },EndTurn=>END,_=>STOP
   }
 }
 pub(super) fn scheduled(&self,p:&[usize],i:usize)->bool{
    self.pending.iter().any(|r| r.path.len()==p.len()+1 && r.path.starts_with(p)&&r.path[p.len()]==i)
 }
 pub(super) fn visit(&mut self,before:View,d:&Driver,path:&[usize],i:usize){
  if self.opt.mode!=2 && !self.opt.teacher && !self.opt.reduce{return}
  let count=self.pending.iter().filter(|r|r.path.len()==path.len()&&r.path==path).count();
  self.alive=count>0;self.stats[4]+=self.alive as u64;
  self.stats[5]+=count.saturating_sub(1) as u64;
  self.stats[6]+=(!self.alive)as u64;
  if (self.opt.teacher||self.opt.reduce)&&self.ctx.is_some(){
    let a=self.identify(before,d.environment().por_identity(),i);
    assert!(self.events.insert(path.to_vec(),a).is_none())
  }
 }
 pub(super) fn after(&mut self,v:View,d:&Driver,path:&[usize])->Vec<usize>{
  if self.opt.mode!=2{
    if self.opt.reduce&&self.ctx.is_some(){return self.cert.ranked(v,d,path,&self.events,self.ctx.as_ref().unwrap())}
    return rank(v,3,path)
  }
  if !self.alive{
    self.stats[7]+=1;return por::rank(v,3,path)
  }
  let mut order=vec![];
  let c=self.ctx.as_ref().unwrap();let z=v.combat.unwrap();
  let ids=d.environment().por_identity();
  let original=self.origin.unwrap();
  let step=path.len();
  let mut reason=0;
  for r in std::mem::take(&mut self.pending){
   if r.path!=path{self.pending.push(r);continue}
   let p=&self.plans[r.index];
   if step>=p.keys.len(){self.stats[8]+=1;continue}
   let Some(s)=c.add(r.progress,p.keys[step-1])else{self.stats[9]+=1;continue};
   let bound=z.enemies.len()==c.m && ids.1==original.1 && z.enemies.iter().zip(&self.initial.enemies)
       .all(|(e,t)|e.kind==t.kind&&(e.hp>0)==(t.hp>0)&&e.max_hp==t.max_hp);
   if !bound || z.choice.is_some()||!z.play.is_empty()||z.round!=self.initial.round {
       self.stats[10]+=1;reason=1;continue
   }
   if z.hand.len()!=s.live.count_ones()as usize || (0..c.n).filter(|&i|s.live&(1<<i)!=0).enumerate()
      .any(|(j,i)|ids.0[j]!=original.0[i] || z.hand[j].kind!=self.initial.hand[i].kind ||
          z.hand[j].level!=self.initial.hand[i].level || z.hand[j].affliction!=self.initial.hand[i].affliction ||
          z.hand[j].enchantments!=self.initial.hand[i].enchantments){
     self.stats[11]+=1;reason=2;continue
   }
   if s.e!=z.energy || s.strength!=pow(&z.powers,"Strength") || s.rage!=pow(&z.powers,"Rage")||
     s.free!=pow(&z.powers,"FreeAttack") || s.fnp!=pow(&z.powers,"FeelNoPain") ||
     s.targets[..c.m].iter().zip(&z.enemies).any(|(t,e)|t.vul!=pow(&e.powers,"Vulnerable")||t.weak!=pow(&e.powers,"Weak")){
     self.stats[12]+=1;reason=3;continue
   }
   if s.hp!=z.hp || s.block!=z.block ||s.targets[..c.m].iter().zip(&z.enemies).any(|(t,e)|t.hp!=e.hp||t.guard!=e.block){
    self.stats[13]+=1;reason=4;continue
   }
   let k=p.keys[step];
   let Some(i)=(0..v.menu.len()).find(|&i| Some(i)!=v.masked&&self.identify(v,ids,i)==k)else{
       self.stats[14]+=1;reason=5;continue
   };
   if let PlayCard{hand_idx,..}=v.menu[i]{
     let card=c.cards[k.0 as usize];
     if z.hand[hand_idx].cost!=card.cost&&!(card.attack&&s.free>0&&z.hand[hand_idx].cost==0){
      self.stats[15]+=1;reason=6;continue
     }
   }
   let mut suffix=r.path;suffix.push(i);
   self.pending.push(Request{index:r.index,progress:s,path:suffix});
   if !order.contains(&i){order.push(i)}
  }
  if self.opt.detail{self.log.push(json!([path,&order,reason]))}
  if order.is_empty(){self.stats[16]+=1;return por::rank(v,3,path)}
  self.stats[17]+=1;
  all_ranked(v,&order)
 }
 pub(super) fn observe_stop(&mut self,path:&[usize],stop:&str){
  if !self.alive{return}
  let clean=self.pending.iter().any(|r|r.path==path&&self.plans[r.index].keys.len()==path.len());
  let slot=match stop{"terminal"|"C"=>if clean{18}else{19},"unknown_draw"|"mechanism_rng"=>20,_=>21};
  self.stats[slot]+=1;
  if self.opt.detail{self.log.push(json!([path,stop,clean]))}
 }
 pub(super) fn label(&mut self,path:&[usize],option:usize,is_c:bool){
    if self.opt.mode==2 && self.alive && self.pending.iter().any(|r|r.path==path&&self.plans[r.index].keys.len()==path.len()){
       self.stats[22]+=1;
       if self.opt.detail{self.stamps.push(json!([option,path]))}
    }
    if !self.opt.teacher||!is_c{return}
    let Some(c)=self.ctx.as_ref()else{return};
    if path.len()>D+1||path.is_empty(){return}
    let mut s=c.s;
    for i in 1..=path.len(){
      let a=self.events[&path[..i]];
      if i==path.len(){
       if a!=END{return}
      }else{
       if a==END||a==STOP{return}
       let Some(y)=c.add(s,a)else{return};s=y
      }
    }
    let (h,f)=c.value(s);
    self.labels.push(json!([option,h,f]))
 }
 pub(super) fn done(self){
   if self.opt.mode!=2&&!self.opt.teacher&&!self.opt.reduce{return}
   RUN.with_borrow_mut(|x|{
     for (j,&n)in self.cert.stats.iter().enumerate(){x.cert[j]+=n}
     let mut stats=self.stats;stats[23]=(stats[0] as i64-stats[8..16].iter().sum::<u64>()as i64-stats[18..22].iter().sum::<u64>()as i64).max(0)as u64;
     if self.opt.mode==2{
      for(j,&t)in stats.iter().enumerate(){x.route[j]+=t}
      if self.opt.detail{
       let plans=self.plans.iter().map(|p|json!([&p.keys,p.score,p.f,p.kind])).collect::<Vec<_>>();
       x.details.push(json!([stats,plans,self.log,self.stamps]))
      }
     }
     if self.opt.teacher{x.labels.push(self.labels)}
   })
 }
}
