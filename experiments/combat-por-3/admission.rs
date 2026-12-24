// Admission control for POR-3. No environment method is exposed to the arithmetic solver.
// This file is included in the inherited light module. State lives for one root only.
#[derive(Default)]
pub(super) struct Admission {
    // kind 0: unchanged Wide, 1: checked proposals only, 2: explicit probes,
    // 3: protected Wide, 4: budget-only Wide control.
    pub class:usize, pub nominal:usize, pub reason:usize, pub credit:usize,
    pub extra:usize, pub root_safety:usize, pub primary:usize, pub rescue:usize,
    pub wide:usize, pub plans:usize, pub upgrades:usize, pub stalled:usize,
    pub fallback:usize, pub held:usize, pub clocks:[u64;3], pub clones:usize, pub light:usize,
    pub menu:usize,pub supported:usize,pub boundary:usize,pub cut:usize,pub approx:usize,
    pub alternates:usize,pub discarded:usize,pub reserved:usize,pub forks:usize,pub detail:bool,
    pub ranking:Vec<Value>,pub ledger:Vec<Value>,pub merged:Vec<Value>,
}
impl Admission {
 pub(super) fn sparse(&self)->bool{matches!(self.class,1|2) && self.upgrades==0}
 pub(super) fn extend(&mut self,out:&OpenMenu,reference:bool,limit:&mut usize,hard:usize){
    if *limit==hard||out.transitions<*limit{return}
    if reference || out.root_tried<out.legal || (out.choices.is_empty() && out.chance==0) {
        self.upgrades=if reference{1}else if out.root_tried<out.legal{2}else{3};
        *limit=hard;
    }
 }
 pub(super) fn charge(&mut self,proposal:bool,len:usize,reference:bool){
    if self.upgrades>0 { self.rescue+=1; }
    else if self.class==3 {self.fallback+=1;}
    else if self.class==0 || self.class==4 {self.wide+=1;}
    else if proposal{self.plans+=1;}
    else if len==1{self.root_safety+=1;}
    else if reference{self.primary+=1;}
    else {self.extra+=1;assert!(self.extra<=self.credit);}
 }
 fn report(&mut self)->Value{
    json!({"class":self.class,"reason":self.reason,"nominal":self.nominal,"credit":self.credit,
        "extra":self.extra,"root":self.root_safety,"primary":self.primary,"rescue":self.rescue,"fallback":self.fallback,
        "wide":self.wide,"plan":self.plans,"upgrade":self.upgrades,"stop":self.stalled,"held":self.held,
        "ns":self.clocks,"clones":self.clones,"light":self.light,"menu":self.menu,"supported":self.supported,
        "boundary":self.boundary,"cut":self.cut,"approx":self.approx,"alt":self.alternates,"omitted":self.discarded,
        "reserved":self.reserved,"forks":self.forks,"ranking":std::mem::take(&mut self.ranking),
        "labels":std::mem::take(&mut self.ledger),"dups":std::mem::take(&mut self.merged)})
 }
}
fn direction(b:&Best)->(usize,usize,u8){
 let mut last=ANY;let mut seen=0u16;let mut n=0;let mut back=0;
 for &Key(_,t) in &b.line.ids[..b.line.len]{
    if t>=M as u8{continue}
    if last!=ANY&&last!=t{n+=1;if seen&(1<<t)!=0{back=1}}
    last=t;seen|=1<<t
 }
 (n,back,last)
}
// Approximate diversity only. A key is NEVER used to equate native successors.
// A second order or target pattern may survive even with equal resource price.
fn shortlist(c:&Context<'_>,v:View,o:Options,w:&mut Search<'_>,a:&mut Admission)->Vec<Proposal>{
 let mut list=std::mem::take(&mut w.lines);
 list.sort_by_key(|b|std::cmp::Reverse(b.q));
 let mut kept=vec![];let mut keys:Vec<(u16,Key,u8,usize,Feat)>=vec![];let mut taken=vec![];
 let mut signatures=Vec::new();
 let mut seen_first=Vec::new();
 let mut coarse=std::collections::HashSet::new();
 for b in &list{
    let (changes,back,last)=direction(b);
    let mask=b.line.ids[..b.line.len].iter().fold(0u16,|m,i|m|(1<<i.0));
    let s=(mask,b.line.ids[0],last,back,b.f);
    if !coarse.insert((mask,last,b.f)){a.approx+=1}
    signatures.push((s,changes));
 }
 let mut add=|ix:usize,kind:u8,other:bool| {
    if kept.len()>=o.k||taken.contains(&ix){return}
    let b=&list[ix];let s=signatures[ix].0;
    if !other&&keys.contains(&s){return}
    if kind==9&&seen_first.contains(&s.1){return}
    let mut keys0=b.line.ids[..b.line.len].to_vec();
    // Even a predicted kill remains a proposal until the native step resolves.
    if b.f[3]==0{keys0.push(END)}
    if other{a.alternates+=1}
    if a.detail{a.ranking.push(json!([ix,b.q,&keys0,kind,signatures[ix].1,s.3]))}
    kept.push(Proposal{keys:keys0,score:b.q,f:b.f,kind});keys.push(s);taken.push(ix);seen_first.push(s.1);
 };
 if !list.is_empty(){
   add(0,0,false);
   // Cover a win, lethal action, survival, setup, multiple targets, returns and a delay.
   for reason in [1,2,3,4,5,6,7,8] {
     let x=(0..list.len()).filter_map(|ix|{
       let b=&list[ix];let f=b.f;let (s,n)=&signatures[ix];
       let value=match reason{
        1=>f[3],2=>f[1]-f[2]+f[19]*100,3=>f[6]+f[8]+f[9]+f[10]+f[4]+f[5],
        4=> (*n==0 && s.2!=ANY)as i32,5=>(*n==1)as i32,
        6=>s.3 as i32,7=>(f[3]==0&&f[0]>0&&c.m>1)as i32,
        _=> (*n>1 && s.3==0)as i32};
       if value>0{Some((value,b.q,std::cmp::Reverse(ix)))}else{None}
     }).max();
     if let Some((_,_,i))=x{add(i.0,reason,false)}
   }
   for pass in 9..=11{
    for ix in 0..list.len().min(180){add(ix,pass,pass==11);}
   }
 }
 drop(add);
 a.discarded=list.len()-kept.len();
 // One-step root requests and a bounded number of deeper requests. No known or
 // unknown draw here is ever predicted. The native sentinel owns that decision.
 let mut deep=0;
 for i in 0..v.menu.len(){
    if v.masked==Some(i){continue}
    let k=key(v,i);let ix=k.0 as usize;
    if ix>=c.n||c.cards[ix].kind!=2{continue}
    kept.push(Proposal{keys:vec![k],score:0,f:[0;F],kind:17});
    if deep>=3{continue}
    for b in &list {
      if b.f[3]>0||b.line.ids[..b.line.len].iter().any(|x|x.0==k.0){continue}
      let mut s=c.s;
      for &u in &b.line.ids[..b.line.len]{s=c.add(s,u).unwrap()}
      let card=c.cards[ix];
      if s.e<card.cost&&!(card.attack&&s.free>0){continue}
      let mut keys=b.line.ids[..b.line.len].to_vec();keys.push(k);
      kept.push(Proposal{keys,score:b.q,f:b.f,kind:18});deep+=1;break
    }
 }
 kept
}
fn propose(c:&Context<'_>,v:View,o:Options,a:&mut Admission,prior:&[usize])->Vec<Proposal>{
 let tic=Instant::now();
 let mut initial=Vec::new();
 for &i in prior{
   let k=key(v,i);if k==END{continue}
   if let Some(s)=c.add(c.s,k){initial.push((i,k,s))}
   else{a.boundary+=1}
 }
 a.supported=initial.len();a.menu=prior.len();
 a.clocks[0]+=por::ns(tic);
 if initial.is_empty()||c.hazard||c.exdraw||o.cap<initial.len(){
   a.class=3;a.reason=if c.hazard{2}else if c.exdraw{3}else{4};return vec![]
 }
 a.class=if a.boundary==0&&c.s.free==0{1}else{2};
 if a.class==2 {a.credit=(a.nominal/3).max(3);}
 let tic=Instant::now();
 let empty=Best{q:i32::MIN,line:Line::default(),f:[0;F]};
 let mut w=Search{o,c,best:empty,path:Line::default(),used:0,root:0,tot:[0;24],cache:vec![],lines:Vec::with_capacity(o.cap.min(1024))};
 let mut left=o.cap;let mut n=initial.len();
 for (i,k,s) in initial{
    w.root=i;w.best=empty;w.used=0;
    w.dfs(s,k,(left/n).max(1));left-=w.used;n-=1;
 }
 a.light=w.tot[5] as usize;a.cut=w.tot[6] as usize;
 assert!(a.light<=o.cap);a.clocks[1]=por::ns(tic);
 let tic=Instant::now();
 let out=shortlist(c,v,o,&mut w,a);
 a.clocks[2]=por::ns(tic);
 a.reserved=out.len();out
}
impl Router<'_>{
 pub(super) fn priority(&self,p:&[usize],i:usize)->bool{self.scheduled(p,i)}
 pub(super) fn route_gate(&mut self,path:&[usize],order:&mut Vec<usize>,reference:bool){
    if !self.a.sparse(){return}
    if reference{return}
    let mut planned=Vec::new();
    for &k in order.iter(){if self.scheduled(path,k){planned.push(k)}}
    self.a.held+=order.len()-planned.len();
    if planned.is_empty() && self.a.extra<self.a.credit {
        // Partial support: one explicit wide continuation at a time.
        planned.push(order[0]);self.a.held-=1;
    }
    if planned.is_empty(){self.a.stalled+=1}
    *order=planned;
 }
 pub(super) fn link(&mut self,path:&[usize],index:usize){
   if self.a.detail {
     for r in &self.pending{
       if r.path==path && path.len()==self.plans[r.index].keys.len(){self.a.ledger.push(json!([r.index,index,path]));}
     }
   }
 }
}
