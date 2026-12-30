// H only. All decisions below consume the regular public projection.
// Variants 0,1,2,3 denote atomic mu, fragment F, G, and one G then mu.
#[derive(Default)]
pub struct Roll {
    pub variant:u64, pub summary:Totals,
    small:bool, skip:bool, caps:u64, duplicates:u64,
}
#[derive(Default)]
pub struct Totals { a:[u64;20] }
impl Totals {
    fn add(&mut self,v:&Self){for (a,b) in self.a.iter_mut().zip(v.a){*a+=b}}
    pub fn dump(&self)->V{json!(self.a)}
    fn consume(&mut self,p:&Store){
        for (a,b) in self.a[6..].iter_mut().zip([p.w.network,p.w.net_ns,p.w.math+p.w.general,
                p.ro.duplicates,p.ro.caps,p.w.checks,p.w.calls]){*a+=b}
    }
}
#[derive(Default)]
struct Trip {
    hp:Option<u8>, cost:f64, steps:usize, choices:u64, drinks:u64, actions:u64,
    trace:Vec<V>, stamp:u64,
}
impl Trip {
    fn u(&self)->i64{match self.hp{Some(0)=>0,Some(x)=>48+x as i64,None=>panic!("unsettled")}}
    fn c(&self)->f64{self.cost+if self.hp==Some(0){128.}else{0.}}
    fn emit(&self,z:&Totals,ns:u64)->V{
        json!([self.hp,self.cost,self.steps,self.actions,self.choices,self.drinks,self.stamp,ns,z.dump(),&self.trace])
    }
}
fn best(v:&[Fragment])->usize{
    (0..v.len()).min_by(|&a,&b|v[a].base.total_cmp(&v[b].base)).unwrap()
}
fn fragment(p:&Position,skip:bool,inspect:bool)->Res<Store>{
    let mut q=Store::new(p.clone(),inspect,false,false);
    q.ro.small=true;q.ro.skip=skip;
    q.prices(0,false)?;
    if inspect&&!skip{
        let mut leaf=Store::new(p.clone(),true,false,false);
        leaf.prices(0,false)?;
        for f in &q.fronts{
            if let Some(same)=leaf.fronts.iter().find(|s|s.seq==f.seq){
                assert_eq!((same.base,same.before.spent,same.hp,same.random,same.terminal),
                           (f.base,f.before.spent,f.hp,f.random,f.terminal));
                assert!(same.before.s==f.before.s)
            }
        }
    }
    Ok(q)
}
fn signatures(a:&Store)->V{
    json!(a.fronts.iter().map(|f|(&f.seq,f.terminal,f.random,f.before.spent,f.hp)).collect::<Vec<_>>())
}
// At a nomination store a public snapshot only. No future ranks or suffixes.
#[derive(Clone)]
struct Spot {p:Position,h:Vec<usize>, predicted:usize, weight:i64}
struct Rule {at:usize, witness:Option<Spot>, route:Vec<usize>, capture:Vec<Spot>, log:Vec<V>, hits:usize,
            live:bool, used:bool, changed:bool, legal:bool}
impl Rule {
    fn fresh()->Self{Self{at:0,witness:None,route:vec![],capture:vec![],log:vec![],hits:0,live:false,used:false,changed:false,legal:false}}
    fn matches(a:&Spot,b:&Spot)->bool{a.h==b.h&&a.p.s==b.p.s&&a.p.spent==b.p.spent&&a.p.borrowed==b.p.borrowed&&a.predicted==b.predicted}
}
fn play(pool:&mut Store,slot:Option<usize>,ticket:u64,variant:u64,z:&mut Totals,
        trace:bool,mut trigger:Option<&mut Rule>)->Res<Trip>{
    let mut trip=Trip{stamp:14695981039346656037,..Default::default()};
    let mut p=pool.states[0].clone();
    let mut history=vec![];
    let mut once=false;let mut turn=0;
    // The legacy forced fragment updates history only on its last edge.
    let mut forced=slot.map(|j|pool.fronts[j].seq.clone());
    let mut pos=0usize;let mut ready=true;
    let limit=128+forced.as_ref().map_or(0,|v|v.len()-1);
    while !p.s.is_over{
        if trip.steps>=limit{break}
        p.spent=0.;
        let pre=forced.is_some();
        let mut path;
        let mut note=V::Null;
        if let Some(first)=forced.take(){path=first}
        else{
            let ops=menu(&p.s);
            if ops.is_empty(){return Err("missing legal actions".into())}
            let b=board(&p.s);
            let mu=por12::list(&b,&ops,&history)[0];
            path=vec![mu];
            if variant==1||variant==2||(variant==3&&!once){
                let t=Instant::now();
                let q=fragment(&p,variant==1&&!trace,pool.w.inspect)?;
                let j=if variant==1{0}else{best(&q.fronts)};
                let n=q.fronts.len();
                z.a[0]+=1;z.a[1]+=n as u64;z.a[2]+=(n==1)as u64;
                z.a[3]+=q.fronts.iter().any(|f|f.seq[0]==mu)as u64;
                z.a[4]+=(j!=0)as u64;z.a[5]+=(q.fronts[j].seq[0]!=mu)as u64;
                z.consume(&q);z.a[14]+=ns(t);
                path=q.fronts[j].seq.clone();once=true;
                if trace{
                    let peer=fragment(&p,true,pool.w.inspect)?;
                    assert_eq!(signatures(&q),signatures(&peer));
                    note=json!([signatures(&q),q.fronts.iter().map(|f|f.base).collect::<Vec<_>>(),j,mu,best(&q.fronts)]);
                }
            }
            if let Some(rule)=trigger.as_deref_mut(){
                if ready&&pos<2 && p.s.pending_choice.is_none()&&ops.iter().filter(|op|!matches!(op.run,Action::DiscardPotion{..})).take(2).count()==2{
                    let spot=Spot{p:p.clone(),h:history.clone(),predicted:path[0],
                        weight:por9::incoming(&b).clamp(0,60)as i64+3*b.energy as i64+ops.len().min(12)as i64};
                    intervene(rule,spot,pos,&mut path,z,pool.w.inspect)?;
                    pos+=1;ready=false;
                }
            }
        }
        if path.is_empty(){return Err("empty plan".into())}
        if trace{
            let b=board(&p.s);turn=b.turn;
            let acts=menu(&p.s).iter().map(|o|{let (name,target)=entry(&b,o.run);
                json!([name,target,format!("{:?}",o.run)])}).collect::<Vec<_>>();
            trip.trace.push(json!([path,turn,b.hp,b.energy,trip.cost,note,acts]));
        }
        trip.actions+=1;
        for (offset,&bind)in path.iter().enumerate(){
            let ops=menu(&p.s);let op=ops.get(bind).ok_or("binding")?;
            if matches!(op.run,Action::DrinkPotion{..}){trip.drinks+=1}
            if !pre||offset+1==path.len(){
                if matches!(op.run,Action::EndTurn){history.clear()}else{history.push(bind)}
            }
            let e=edge(&mut pool.w,&p,op,Some(rank(ticket^trip.choices)),0.)?;
            if e.law.choices>0{trip.choices+=1;ready=true}
            if matches!(op.run,Action::EndTurn|Action::CombatResolveChoice{..}|Action::CombatResolveChoiceTakeFirst{..})||e.pos.s.pending_choice.is_some(){ready=true}
            if offset+1<path.len()&&(e.pos.s.is_over||e.law.choices>0||e.pos.s.pending_choice.is_some()){
                return Err("crossed observation".into())
            }
            trip.cost+=e.pos.spent-p.spent;
            trip.stamp=(trip.stamp^bind as u64).wrapping_mul(1099511628211);
            p=e.pos;trip.steps+=1;
        }
    }
    assert!(trip.choices<4096);
    if p.s.is_over{trip.hp=Some(hp(&p))}
    z.a[13]+=trip.steps as u64;z.a[15]+=trip.actions;
    Ok(trip)
}
pub fn panel(q:&V,p:Position)->Res<V>{
    let mut pool=Store::new(p,q["diff_ro"]==true,false,false);
    pool.prices(0,true)?;
    let slots:Vec<i32>=serde_json::from_value(q["test_ro"].clone()).unwrap();
    let begin=q["base_ro"].as_u64().unwrap();let n=q["n_ro"].as_u64().unwrap();
    let variant=q["v_ro"].as_u64().unwrap();
    let mut runs=vec![];
    for t in 0..n{
        let k=if q["reverse_ro"]==true{n-1-t}else{t};
        let ticket=begin+(k<<12);let mut row=vec![];
        for &j in &slots{
            let mut z=Totals::default();let clock=Instant::now();
            let trip=play(&mut pool,if j<0{None}else{Some(j as usize)},ticket,variant,&mut z,q["trace_ro"]==true,None)?;
            row.push(trip.emit(&z,ns(clock)));
            if j>=0&&variant==0&&q["match_ro"]==true{assert_eq!(trip.hp,pool.sample(j as usize,ticket))}
        }
        runs.push(row)
    }
    Ok(json!({"paths":pool.fronts.iter().map(|f|&f.seq).collect::<Vec<_>>(),"loaded":nn9::loaded(),
        "base":begin,"runs":runs,"work":pool.w.receipt(),"slots":slots}))
}
