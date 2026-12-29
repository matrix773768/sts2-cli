//! Cross-domain E58. Distinct decisions, exact conditional cylinders, deferred
//! intervals with immutable representative quotes, four groups and reopening.
//! All values include cost from the root. Never add the prefix a second time.
use super::*;
use kernel9::*;
const DEATH:f64=155.;
const NIL:usize=usize::MAX;
struct Front{
 before:Position,op:Binding,fee:f64,seq:Vec<usize>,base:f64,now:f64,terminal:bool,
 tip:&'static str,kids:Vec<Kid>,left:Vec<Gap>,net:(f64,f64)
}
#[derive(Clone)]
struct Gap{a:f64,b:f64,v:f64,owner:usize}
struct Kid{at:f64,p:f64,node:usize,leaf:f64,value:f64,way:Vec<(u64,u64,u64)>,calls:Vec<String>,cost:f64}
struct Decision{parent:(usize,usize,usize),branch:usize,depth:usize,reach:f64,turn:u32,legal:usize,menu:Vec<Front>,win:usize}
impl Decision{
 fn price(&self)->f64{self.menu[self.win].now}
 fn select(&mut self){self.win=0;for j in 1..self.menu.len(){if self.menu[j].now+1e-9<self.price(){self.win=j}}}
 fn free(&self)->bool{self.menu.len()>1&&self.legal>1}
}
fn entry(b:&Board,o:Action)->(&str,i32){match o{
 Action::EndTurn=>("end",-1),Action::PlayCard{hand_idx,target}=>(&b.hand[hand_idx].kind,target.map_or(-1,|x|x as i32)),
 Action::DrinkPotion{potion_slot,target}=>(por9::potion(b,potion_slot),target.map_or(-1,|x|x as i32)),_=>( "choice",-1)
}}
fn absolute(p:&Position)->f64{assert!(p.s.is_over);p.spent+if p.s.player_won{0.}else{DEATH}}
fn decision(w:&mut Work,p:Position,depth:usize,reach:f64,branch:usize,parent:(usize,usize,usize))->Res<Decision>{
 let t=Instant::now();let old=w.rule_ns+w.net_ns;
 let initial=menu(&p.s);let view=board(&p.s);
 if initial.is_empty(){return Err("empty menu".into())}
 let width=if depth==0{11}else{3};
 let order=por9::choices(&view,&initial,0);
 let mut starts=vec![(order[0],0)];
 for style in 1..3{starts.push((por9::choices(&view,&initial,style)[0],style))}
 for &j in &order{starts.push((j,0))}
 let mut acts=Vec::new();let mut seen=HashSet::new();
 for (j,style) in starts{
  if acts.len()==width{break}
  let mut cur=p.clone();let mut path=vec![];
  if style==0&&acts.iter().any(|a:&Front|a.seq[0]==j){continue}
  let mut op=initial[j].clone();let mut b=view.clone();
  loop{
   path.push(op.index);
   let fee=if matches!(op.run,Action::DrinkPotion{..}){3.}else if matches!(op.run,Action::DiscardPotion{..}){12.}else{0.};
   let y=edge(w,&cur,&op,None,fee)?;
   let end=y.stop.is_none()&&y.pos.s.is_over;
   let choice=y.pos.s.pending_choice.is_some();
   if end||choice||y.stop.is_some()||path.len()>=11||matches!(op.run,Action::EndTurn|Action::CombatResolveChoice{..}|Action::CombatResolveChoiceTakeFirst{..}){
    if !seen.insert(path.clone()){break}
    let kind=if end{"terminal"}else{y.stop.unwrap_or(if choice{"choice"}else{"turn"})};
    let (v,net)=if end{(absolute(&y.pos),(0.,0.))}else{
     if y.pos.s.is_over{return Err("terminal at unresolved boundary".into())}
     let (src,target)=entry(&b,op.run);let clock=Instant::now();
     let net=nn9::price(&y.pos.s,kind,src,target,if kind=="draw"{y.law.due.max(1)}else{-1});
     w.net_ns+=ns(clock);w.network+=1;w.fuel+=99;
     (y.pos.spent+net.0+DEATH*net.1,net)
    };
    acts.push(Front{before:cur,op,fee,seq:path,base:v,now:v,terminal:end,tip:kind,kids:vec![],left:vec![],net});
    break
   }
   cur=y.pos;b=board(&cur.s);
   let candidates=menu(&cur.s);
   if candidates.is_empty(){return Err("empty continuation".into())}
   let next=por9::choices(&b,&candidates,style)[0];
   op=candidates[next].clone();
  }
 }
 w.menus+=1;
 w.menu_ns+=ns(t).saturating_sub(w.rule_ns+w.net_ns-old);
 let mut x=Decision{parent,branch,depth,reach,turn:view.turn,legal:initial.len(),menu:acts,win:0};
 x.select();Ok(x)
}
struct Vine{w:Work,nodes:Vec<Decision>,h:usize,lanes:Vec<usize>,exits:u64,switches:u64}
fn biggest(z:&[Gap])->usize{
 let mut k=0;for j in 1..z.len(){if z[j].b-z[j].a>z[k].b-z[k].a{k=j}} k
}
impl Vine{
 fn open(&mut self,i:usize,j:usize)->Res<bool>{
  let a=&self.nodes[i].menu[j];
  let (d,p,lane)=(self.nodes[i].depth,self.nodes[i].reach,if i==0{j}else{self.nodes[i].branch});
  let pre=a.before.clone();let o=a.op.clone();let fee=a.fee;
  let first=a.kids.is_empty();
  let mut gaps=if first{vec![Gap{a:0.,b:1.,v:a.base,owner:NIL}]}else{a.left.clone()};
  let mark=self.nodes.len();let mut news=vec![];let k0=a.kids.len();
  for x in 0..if first{4}else{1}{
   if gaps.is_empty(){break}
   let clock=Instant::now();
   let gap=gaps.remove(biggest(&gaps));
   // Deterministic interior point, only for a provisional quote. Extract its
   // exact event interval and return both remainders to the same queue.
   let f=[0.41803398875,0.5519381,0.36787944117,0.63139][(k0+x)%4];
   let rank=gap.a+(gap.b-gap.a)*f;
   self.w.prob_ns+=ns(clock);
   let z=edge(&mut self.w,&pre,&o,Some(rank),fee)?;
   let clock=Instant::now();
   let lo=z.law.lo;let prob=z.law.p;let hi=lo+prob;
   if lo<gap.a-2e-12||hi>gap.b+2e-12||prob<=0.||rank<lo-1e-12||rank>hi+1e-12{
    return Err(format!("partition {lo} {hi} {rank} {} {}",gap.a,gap.b))
   }
   self.w.prob_ns+=ns(clock);self.w.prob+=1;self.w.fuel+=180;
   let k=k0+news.len();
   let cost=z.pos.spent;
   let (node,v)=if z.pos.s.is_over{(NIL,absolute(&z.pos))}else{
    let child=decision(&mut self.w,z.pos,d+1,p*prob,lane,(i,j,k))?;
    let v=child.price();let n=self.nodes.len();self.nodes.push(child);(n,v)
   };
   if self.w.fuel>self.w.lim{
    self.nodes.truncate(mark);self.w.rolled+=1;return Ok(false)
   }
   if lo-gap.a>1e-14{gaps.push(Gap{a:gap.a,b:lo,v,owner:k})}
   if gap.b-hi>1e-14{gaps.push(Gap{a:hi,b:gap.b,v,owner:k})}
   news.push(Kid{at:lo,p:prob,node,value:v,leaf:v,way:z.law.way,calls:z.law.borrowed,cost});
  }
  if first{self.w.opens+=1}else{self.w.refine+=1}
  if gaps.is_empty(){self.w.covered+=1}else{self.w.pending+=1}
  let a=&mut self.nodes[i].menu[j];a.left=gaps;a.kids.extend(news);
  self.lanes[lane]+=1;
  self.back(i,j);Ok(true)
 }
 fn back(&mut self,mut i:usize,mut j:usize){
  loop{
   let n=&mut self.nodes[i];let a=&mut n.menu[j];
   let mut mass=0.;let mut val=0.;
   for k in &a.kids{mass+=k.p;val+=k.p*k.value;}
   for k in &a.left{mass+=k.b-k.a;val+=(k.b-k.a)*k.v;}
   assert!((mass-1.).abs()<1e-10);
   a.now=val;
   let was=n.win;n.select();self.switches+=(n.win!=was)as u64;
   if i==0{break}
   let v=n.price();let (up,m,k)=n.parent;self.nodes[up].menu[m].kids[k].value=v;
   i=up;j=m;self.exits+=1;
  }
 }
 fn schedule(&self)->Option<(usize,usize)>{
  let root=&self.nodes[0];let mut best=0.;let mut job=None;
  for (i,t) in self.nodes.iter().enumerate(){
   if t.depth>=self.h{continue}
   for(j,a)in t.menu.iter().enumerate(){
    if a.terminal || !a.kids.is_empty()&&a.left.is_empty(){continue}
    let lane=if i==0{j}else{t.branch};
    let dist=(root.menu[lane].now-root.price()).max(0.);
    let near=(a.now-t.price()).max(0.);
    let mass=if a.kids.is_empty(){1.}else{let g=&a.left[biggest(&a.left)];(g.b-g.a)*0.24/(a.kids.len()as f64).sqrt()};
    let urgency=1.+a.net.1*1.2+a.net.0.min(40.)/65.;
    let priority=if i==0&&a.kids.is_empty(){1000./(1.+dist)}
     else{t.reach*mass*urgency/(1.+dist/5.)/(1.+near/4.)/(1.+self.lanes[lane]as f64*0.11)};
    if priority>best{best=priority;job=Some((i,j))}
   }
  }
  job
 }
 fn depth(&self,i:usize,j:usize,level:usize,cross:bool,m:f64,out:&mut [f64;15]){
  let a=&self.nodes[i].menu[j];
  if a.kids.is_empty(){out[if a.terminal{8}else{9}]+=m;if a.terminal{for r in level..3{out[12+r]+=m}}return}
  for g in &a.left{out[10]+=m*(g.b-g.a)}
  for k in &a.kids{
   let q=m*k.p;if k.node==NIL{out[8]+=q;for r in level..3{out[12+r]+=q}continue}
   let n=&self.nodes[k.node];let next=level+n.free()as usize;
   let changed=n.free()&&n.turn>self.nodes[0].turn;
   if next>level&&level<7{out[level]+=q}
   if changed&&!cross{out[7]+=q}
   // No fixed continuation. A forced node carries no decision depth.
   self.depth(k.node,n.win,next,cross||changed,q,out);
  }
 }
 fn trace(&self)->V{
  V::Array(self.nodes.iter().map(|n|json!([n.turn,n.depth,n.reach,n.legal,n.win,n.menu.iter().map(|a|{
   json!([a.seq,a.tip,a.base,a.now,a.net,a.kids.iter().map(|k|json!([k.at,k.p,k.node,k.leaf,k.value,k.way,k.calls,k.cost])).collect::<Vec<_>>(),
    a.left.iter().map(|g|(g.a,g.b,g.owner,g.v)).collect::<Vec<_>>()])
  }).collect::<Vec<_>>()])).collect())
 }
}
pub fn decide(p:Position,h:usize,fuel:u64,inspect:bool,trace:bool,closed:bool)->Res<(Vec<usize>,V)>{
 let mut w=Work{inspect,trace,closed,lim:fuel,..Default::default()};
 let root=decision(&mut w,p,0,1.,0,(NIL,0,0))?;
 let start=root.win;let lanes=vec![0;root.menu.len()];
 let mut t=Vine{w,nodes:vec![root],h,lanes,exits:0,switches:0};
 while t.w.fuel<t.w.lim{
  let Some((i,j))=t.schedule()else{break};
  if !t.open(i,j)?{break}
 }
 let root=&t.nodes[0];let mut rank=(0..root.menu.len()).collect::<Vec<_>>();
 rank.sort_by(|&a,&b|root.menu[a].now.total_cmp(&root.menu[b].now));
 let heads=rank.iter().take(2).map(|&j|{let mut v=[0.;15];t.depth(0,j,0,false,1.,&mut v);
  assert!((v[8]+v[9]+v[10]-1.).abs()<1e-8);v}).collect::<Vec<_>>();
 let r=root.win;
 let recursive=t.nodes.iter().skip(1).filter(|n|n.free()&&n.reach>0.).count();
 let kind=if recursive>0{"recursive"}else if root.menu[r].terminal&&root.menu[r].now==0.{"exact"}
 else if root.legal==1{"forced"}else{"shallow"};
 let q=json!({"kind":kind,"cap":h,"legal":root.legal,"win":r,"first":start,"free":recursive,"back":t.exits,"changes":t.switches,"nodes":t.nodes.len(),
 "budget":t.w.fuel>=t.w.lim,"levels":t.nodes.iter().map(|x|x.depth).max(),"prices":root.menu.iter().map(|a|(&a.seq,a.base,a.now,a.tip)).collect::<Vec<_>>(),"mass":heads,"work":t.w.receipt(),
 "trace":if trace{t.trace()}else{V::Null}});
 Ok((root.menu[r].seq.clone(),q))
}
