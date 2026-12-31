// Compare the same original proposals by actual cost through the next deal,
// then evaluate that revealed hand with joint supply. An independent plain
// continuation must confirm the nomination. No future environment is passed
// to the only routine that prices a revealed hand.
fn approach(mut d:Driver,mut f:Frame,plan:&Plan,steps:&mut usize,
    book:&Prices,series:Option<&por::combo::Series>,fixed:bool)
    ->Option<(f64,i32,usize,[i32;6])>{
    let mut path=vec![];
    por::forget();
    for ix in 0..48 {
        let v=f.view();let b=v.combat?;
        if b.turn>book.start{
            if ix<plan.path.len(){return None}
            let (payment,n,rec)=por::combo::next_offer(v,book,series,fixed)?;
            return Some((b.hp as f64-payment,b.hp,n,rec))
        }
        let j=if ix<plan.path.len(){plan.path[ix]}else{*por::rank(v,6,&path).first()?};
        if ix==0{por::pin(v,j,true)}
        f=advance(&mut d,&f,j)?;
        *steps+=1;path.push(j);
        if f.view().combat.is_none()||d.environment().outcome().is_some(){
            if ix+1<plan.path.len(){return None}
            let lost=d.environment().outcome()==Some(Outcome::Death);
            let hp=if lost{0}else{f.view().run.hp};
            return Some((if lost{-46.}else{hp as f64},hp,0,[-2,0,0,0,0,0]))
        }
    }
    None
}
fn contrast(grid:&[f64])->(f64,f64){
    let n=grid.len()as f64;
    let avg=grid.iter().sum::<f64>()/n;
    let variance=grid.iter().map(|&x|(x-avg)*(x-avg)).sum::<f64>()/(n*(n-1.));
    (avg,variance.sqrt())
}
fn third(root:&Driver,v:View,step:usize,plans:&[Plan],best:usize,original:&[Vec<i32>],
    salt:u64,opt:&Value,attempts:&mut usize)->Option<(usize,Value)>{
    let b=v.combat?;
    let num=|s:&str|opt[s].as_u64().unwrap()as usize;
    let par=|s:&str|opt[s].as_f64().unwrap();
    let mode=opt["mode"].as_str().unwrap();
    if *attempts>=num("limit")||b.choice.is_some()||b.turn>num("stop")as u32{return None}
    let hp=b.enemies.iter().map(|e|e.hp.max(0)).sum::<i32>()as usize;
    if hp<num("minhp")||b.energy<=0||original[best].len()<2{return None}
    *attempts+=1;
    let mut steps=0;let l=num("layers");
    let mut data=vec![vec![];l];
    let mut info=vec![vec![];l];
    let fallback=|status:&str,n:usize|Some((best,json!({"status":status,"committed":plans[best].path,"steps":n,"turn":b.turn})));
    for k in 0..num("survey"){
        let(d,f)=visible(root,v,ticket_fr(salt,1,k))?;
        let trace=watch_split(d,f,&plans[best],l,&mut steps,&mut info);
        por::forget();
        let Some(trace)=trace else{return fallback("survey_gap",steps)};
        for (w,p)in data.iter_mut().zip(trace){if let Some(p)=p{w.push(p)}}
    }
    if data[0].len()<2{return fallback("short",steps)}
    let (book,rows)=price_fr(&data,0,mode,b.turn,hp);
    let series=por::combo::Series::build(b,&info,false);
    let by_target=if mode=="direct"{series.as_ref()}else{None};
    let utility=|j:usize|delta(&original[j],&original[best],46.).0+0.25*(plans[j].prior-plans[best].prior);
    let mut idx=(0..plans.len()).filter(|&j|j!=best).collect::<Vec<_>>();
    idx.sort_by(|&a,&b|utility(b).total_cmp(&utility(a)));
    idx.truncate(num("width"));idx.insert(0,best);
    let mut scores=vec![Vec::new();idx.len()];
    let mut evidence=vec![];let mut touched=0;let mut tables=0;
    for col in 0..num("hands"){
        let (d,f)=visible(root,v,ticket_fr(salt,5,col))?;
        let mut notes=vec![];
        for (k,&j)in idx.iter().enumerate(){
            let next=approach(d.clone(),f.clone(),&plans[j],&mut steps,&book,by_target,mode=="price");
            por::forget();
            let Some((offer,vital,m,rec))=next else{return fallback("projection_gap",steps)};
            scores[k].push(offer);
            if m>0{touched+=1;tables+=m}
            notes.push((vital,rec,offer,m))
        }
        evidence.push(notes)
    }
    let ordinary=trials_fr(root,v,plans,&idx,num("pilot"),salt,2,&mut steps);
    let Some(ordinary)=ordinary else{return fallback("screen_gap",steps)};
    let mut challenger=best;let mut top=0.;let mut gains=vec![];let mut detail=vec![];
    let penalty=|j:usize,se:f64|par("margin")+par("z")*se+if plans[j].source<0&&j!=0{0.8}else{0.};
    let weight=if mode=="more"{0.}else{par("blend")};
    for (k,&j)in idx.iter().enumerate().skip(1){
        let change=scores[k].iter().zip(&scores[0]).map(|(x,y)|(x-y).clamp(-24.,24.)).collect::<Vec<_>>();
        let (direct,err)=contrast(&change);
        let (real,se)=delta(&ordinary[k],&ordinary[0],46.);
        let gain=weight*direct+(1.-weight)*real;
        let spread=((err*weight).powi(2)+(se*(1.-weight)).powi(2)).sqrt();
        let net=gain+0.2*(plans[j].prior-plans[best].prior)-par("pilot_z")*penalty(j,spread);
        gains.push([gain,spread,net]);
        detail.push([direct,err,real,se]);
        if gain>0.&&net>top{top=net;challenger=j}
    }
    let mut outcome=Value::Null;let mut confirm=Value::Null;
    let mut chosen=best;
    let mut status="screen";
    if challenger!=best{
        status="test_gap";
        if let Some(grid)=trials_fr(root,v,plans,&[best,challenger],num("confirm"),salt,3,&mut steps){
            status="test";
            let (d,se)=delta(&grid[1],&grid[0],46.);
            let gain=d+(plans[challenger].prior-plans[best].prior).min(0.)*0.35-penalty(challenger,se);
            if d>0.&&gain>0.{chosen=challenger;status="changed"}
            outcome=json!([d,se,gain]);confirm=json!(grid);
        }
    }
    Some((chosen,json!({"mode":mode,"at":step,"turn":b.turn,"status":status,"hp":hp,"life":b.hp,
       "enemy":b.enemies.iter().map(|e|(&e.kind,e.hp,e.attack)).collect::<Vec<_>>(),
       "original":best,"indices":idx,"challenger":challenger,"actual":chosen,"new":false,
       "committed":plans[chosen].path,"rolls":ordinary,"gain":gains,"test":confirm,"outcome":outcome,
       "forecast":rows,"focus":[touched,tables,0,0],"steps":steps,"hands":evidence,"parts":detail})))
}
