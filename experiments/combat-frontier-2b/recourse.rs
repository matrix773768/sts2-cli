// One publicly chosen lead per revealed hand, selected on re-randomized inner worlds.
// The actual outer trajectory is advanced only after the lead is fixed.
struct Schedule<'a> {
    book: &'a Prices,
    plane: Option<&'a por::combo::Series>,
    duration: u32, nesting: usize, candidates: usize, gate:f64, fixed:bool, enabled:bool,
}
#[derive(Default)]
struct Work {
    steps:usize, inner:usize, triggered:usize, offers:usize, diverted:usize, fallback:usize,
    reordered:usize, member:usize, incident:usize, samples:Vec<Value>,
}
impl Work{
    fn counter(&self)->[usize;9]{
        [self.steps,self.inner,self.triggered,self.offers,self.diverted,self.fallback,
            self.reordered,self.member,self.incident]
    }
}
fn project_end(mut d:Driver, mut f:Frame, word:usize, schedule:&Schedule, work:&mut Work,
        recent:&[usize])->Option<f64>{
    let b=f.view().combat?;let turn=b.turn;
    let mut path=recent.to_vec();
    por::forget();
    for k in 0..32 {
        let v=f.view();let b=v.combat?;
        if b.turn>turn{
            let (due,n,rec)=por::combo::next_offer(v,schedule.book,schedule.plane,schedule.fixed)?;
            work.member+=usize::from(n>0);work.incident+=usize::from(rec[4]>0);
            return Some(b.hp as f64 - due)
        }
        let a=if k==0{word}else{*por::rank(v,6,&path).first()?};
        f=advance(&mut d,&f,a)?;
        work.inner+=1;path.push(a);
        if f.view().combat.is_none()||d.environment().outcome().is_some(){
            return Some(if d.environment().outcome()==Some(Outcome::Death){-46.}else{f.view().run.hp as f64})
        }
    }
    None
}
fn plays_fr(v:View,rank:&[usize],limit:usize)->Vec<usize>{
    let b=v.combat.unwrap();
    let mut seen=vec![];let mut result=Vec::with_capacity(limit);
    for &a in rank{
        let PlayCard{hand_idx,target}=v.menu[a]else{continue};
        let card=&b.hand[hand_idx];
        // Use the public card only to limit repeats, never pool results.
        let tag=(&card.kind,card.level,card.cost,card.damage,card.block,target);
        if seen.contains(&tag){continue}
        seen.push(tag);
        result.push(a);
        if result.len()==limit{break}
    }
    result
}
fn local_choice(d:&Driver,v:View,path:&[usize],rank:&[usize],seed:u64,schedule:&Schedule,work:&mut Work)->Option<usize>{
    if !matches!(v.menu[rank[0]],PlayCard{..}) || v.combat?.energy==0{return Some(rank[0])}
    let options=plays_fr(v,rank,schedule.candidates);
    if options.len()<2{return Some(rank[0])}
    assert_eq!(options[0],rank[0]);
    work.triggered+=1;
    let mut table=vec![0.;options.len()];
    for k in 0..schedule.nesting{
        let (trial,frame)=visible(d,v,ticket_fr(seed,77,k))?;
        for (j,&a)in options.iter().enumerate(){
            let q=project_end(trial.clone(),frame.clone(),a,schedule,work,path)?;
            if !q.is_finite(){return None}
            table[j]+=q/(schedule.nesting as f64);
            work.offers+=1;
        }
    }
    let mut which=0;
    for j in 1..table.len(){
        if table[j]>table[0]+schedule.gate && table[j]>table[which]{which=j}
    }
    if which>0{
        work.diverted+=1;
        if work.samples.len()<3{
            let b=v.combat?;
            let tags=options.iter().map(|&a|match v.menu[a]{
                PlayCard{hand_idx,target}=>(&b.hand[hand_idx].kind,target),_=>unreachable!()
            }).collect::<Vec<_>>();
            work.samples.push(json!([b.turn,b.hp,b.block,b.energy,tags,table,which]))
        }
    }
    Some(options[which])
}
fn follow(mut d:Driver,mut f:Frame,plan:&Plan,schedule:&Schedule,seed:u64,work:&mut Work)->Option<i32>{
    let mut path=vec![];let mut last=None;
    let mut turn=f.view().combat?.turn;
    por::forget();
    for k in 0..112{
        let v=f.view();let b=v.combat?;
        if b.turn!=turn{turn=b.turn;path.clear();por::forget()}
        let a=if k<plan.path.len(){plan.path[k]}else{
            let rank=por::rank(v,6,&path);
            let initial=*rank.first()?;
            if !schedule.enabled||b.choice.is_some()||last==Some(turn)||turn>=schedule.book.start+schedule.duration {
                initial
            }else{
                last=Some(turn);work.reordered+=1;
                let answer=local_choice(&d,v,&path,&rank,mix(seed^(turn as u64)),schedule,work);
                por::forget();
                if let Some(a)=answer{a}else{work.fallback+=1;initial}
            }
        };
        if k==0{por::pin(v,a,true)}
        f=advance(&mut d,&f,a)?;
        path.push(a);work.steps+=1;
        if f.view().combat.is_none()||d.environment().outcome().is_some(){
            if k+1<plan.path.len(){return None}
            return Some(if d.environment().outcome()==Some(Outcome::Death){0}else{f.view().run.hp})
        }
    }
    None
}
fn sample5(root:&Driver,v:View,plans:&[Plan],indices:&[usize],n:usize,salt:u64,id:u64,
         schedule:&Schedule,work:&mut Work)->Option<Vec<Vec<i32>>>{
    let mut out=vec![Vec::with_capacity(n);indices.len()];
    for k in 0..n{
        let (d,f)=visible(root,v,ticket_fr(salt,id,k))?;
        // The same public randomization schedule across alternatives, disjoint from the outer ticket.
        let seed=ticket_fr(salt,id+100,k);
        for (j,&i)in indices.iter().enumerate(){
            out[j].push(follow(d.clone(),f.clone(),&plans[i],schedule,seed,work)?)
        }
        por::forget()
    }
    Some(out)
}
fn recourse(root:&Driver,v:View,step:usize,plans:&[Plan],best:usize,original:&[Vec<i32>],
    salt:u64,opt:&Value,attempts:&mut usize)->Option<(usize,Value)>{
    let b=v.combat?;
    let num=|s:&str|opt[s].as_u64().unwrap()as usize;
    let par=|s:&str|opt[s].as_f64().unwrap();
    let mode=opt["mode"].as_str().unwrap();
    if *attempts>=num("limit")||b.choice.is_some()||b.turn>num("stop")as u32{return None}
    let hp=b.enemies.iter().map(|e|e.hp.max(0)).sum::<i32>()as usize;
    if hp<num("minhp")||b.energy<=0||original[best].len()<2{return None}
    *attempts+=1;
    let mut work=Work::default();
    let l=num("layers");
    let mut data=vec![vec![];l]; let mut info=vec![vec![];l];
    let fail=|status:&str,w:&Work|Some((best,json!({"status":status,"committed":plans[best].path,
        "at":step,"turn":b.turn,"work":w.counter()})));
    for k in 0..num("survey"){
        let(d,f)=visible(root,v,ticket_fr(salt,11,k))?;
        let trace=watch_split(d,f,&plans[best],l,&mut work.steps,&mut info);
        por::forget();
        let Some(trace)=trace else{return fail("survey_gap",&work)};
        for (w,p)in data.iter_mut().zip(trace){if let Some(p)=p{w.push(p)}}
    }
    if data[0].len()<2{return fail("short",&work)}
    let (book,rows)=price_fr(&data,0,mode,b.turn,hp);
    let series=por::combo::Series::build(b,&info,mode=="blur");
    let by_target=if mode=="split"||mode=="blur"{series.as_ref()}else{None};
    let schedule=Schedule{book:&book,plane:by_target,duration:num("duration")as u32,nesting:num("nesting"),
               candidates:num("candidates"),gate:par("gate"),fixed:mode=="fixed",enabled:mode!="plain"};
    let utility=|j:usize|delta(&original[j],&original[best],46.).0+0.25*(plans[j].prior-plans[best].prior);
    let mut idx=(0..plans.len()).filter(|&j|j!=best).collect::<Vec<_>>();
    idx.sort_by(|&a,&b|utility(b).total_cmp(&utility(a)));idx.truncate(num("width"));idx.insert(0,best);
    let grid=sample5(root,v,plans,&idx,num("pilot"),salt,12,&schedule,&mut work);
    por::forget();
    let Some(grid)=grid else{return fail("screen_gap",&work)};
    let mut challenger=best;let mut top=0.;let mut gains=vec![];
    let penalty=|j:usize,se:f64|par("margin")+par("z")*se+if plans[j].source<0&&j!=0{0.8}else{0.};
    for (k,&j)in idx.iter().enumerate().skip(1){
        let (gain,se)=delta(&grid[k],&grid[0],46.);
        let net=gain+0.28*(plans[j].prior-plans[best].prior)-par("pilot_z")*penalty(j,se);
        gains.push([gain,se,net]);
        if gain>0.&&net>top{top=net;challenger=j}
    }
    let mut outcome=Value::Null;let mut confirm=Value::Null;let mut chosen=best;
    let mut status="screen";
    if challenger!=best{
        status="test_gap";
        if let Some(m)=sample5(root,v,plans,&[best,challenger],num("confirm"),salt,13,&schedule,&mut work){
            status="test";
            let (d,se)=delta(&m[1],&m[0],46.);
            let gain=d+(plans[challenger].prior-plans[best].prior).min(0.)*0.35-penalty(challenger,se);
            if d>0.&&gain>0.&&opt["shadow"]!=true {chosen=challenger;status="changed"}
            outcome=json!([d,se,gain]);confirm=json!(m);
        }
        por::forget()
    }
    Some((chosen,json!({"mode":mode,"at":step,"turn":b.turn,"status":status,"hp":hp,"life":b.hp,
       "enemy":b.enemies.iter().map(|e|(&e.kind,e.hp,e.attack)).collect::<Vec<_>>(),
       "original":best,"indices":idx,"challenger":challenger,"actual":chosen,
       "committed":plans[chosen].path,"rolls":grid,"gain":gains,"test":confirm,"outcome":outcome,
       "forecast":rows,"split":by_target.is_some(),"work":work.counter(),"examples":work.samples})))
}
