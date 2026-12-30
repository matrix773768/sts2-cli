use crate::math12::solver::opt_d;
fn local(spot:&Spot,z:&mut Totals,check:bool)->Res<(Vec<usize>,V)>{
    // Independent deterministic quadrature. Each alternative sees the same
    // point-generation rule. Nothing here has access to a path's random stream.
    let start=Instant::now();
    let mut q=fragment(&spot.p,false,check)?;
    let n=q.fronts.len();
    let mut prices=vec![];let mut real=vec![];let mut children=0;
    for i in 0..n{
        let f=&q.fronts[i];
        if f.terminal{prices.push(f.base);real.push(1.);continue}
        let mut v=f.before.spent;
        let law=q.law(i)?;
        real.push(law.iter().map(|b|b.real).sum::<f64>());
        assert!((law.iter().map(|b|b.p).sum::<f64>()-1.).abs()<1e-8);
        for row in law{
            let leaf=if q.states[row.id].s.is_over{0.}else{
                children+=1;
                let slice=q.prices(row.id,false)?;
                q.fronts[slice].iter().map(|f|f.base).fold(f64::INFINITY,f64::min)
            };
            v+=row.p*(row.via+leaf)
        }
        assert!(v.is_finite()&&v>=0.);
        prices.push(v)
    }
    let j=(0..n).min_by(|&a,&b|prices[a].total_cmp(&prices[b])).unwrap();
    z.consume(&q);z.a[16]+=1;z.a[17]+=children;z.a[18]+=ns(start);z.a[19]+=q.atoms as u64;
    let menu=q.fronts[..n].iter().map(|f|(&f.seq,f.base)).collect::<Vec<_>>();
    Ok((q.fronts[j].seq.clone(),json!([menu,prices,j,real,children,spot.predicted])))
}
fn intervene(rule:&mut Rule,spot:Spot,k:usize,path:&mut Vec<usize>,z:&mut Totals,check:bool)->Res<()>{
    if rule.at==0{rule.capture.push(spot);return Ok(())}
    if rule.used||k+1!=rule.at{return Ok(())}
    if !rule.live&&!rule.witness.as_ref().is_some_and(|w|Rule::matches(w,&spot)){return Ok(())}
    rule.hits+=1;rule.used=true;
    let (route,proof)=if rule.live{local(&spot,z,check)?}else{(rule.route.clone(),V::Null)};
    if route.is_empty()||route[0]>=menu(&spot.p.s).len(){return Ok(())}
    rule.legal=true;rule.changed=path[0]!=route[0];
    if check||rule.log.is_empty(){rule.log.push(json!([rule.at,proof,&path,&route]))}
    *path=route;
    Ok(())
}
fn record(pool:&Store,chosen:usize,detail:V,z:&Totals)->(Vec<usize>,V){
    let entries=pool.fronts.iter().map(|f|json!([f.seq,f.base*1e3,f.base*1e3,0,0,f.terminal,f.hp])).collect::<Vec<_>>();
    let stats=json!({"menu":entries,"j":chosen,"risk":[],"columns":[],"work":pool.w.receipt(),"ro":z.dump(),
                    "detail":detail,"loaded":nn9::loaded(),"steps":z.a[13],"atoms":z.a[19],"fuel":pool.w.fuel,
                    "nodes":z.a[17],"commits":0,"depth":1,"swaps":0,"exact":0,"approx":0,"deferred":0,"laws":[]});
    (pool.fronts[chosen].seq.clone(),stats)
}
fn serial(domain:u64,ix:u64,k:usize)->u64{
    assert!(ix<1024&&k<65536);
    (0xea<<56)|(domain<<44)|(ix<<28)|((k as u64)<<12)
}
// A: one probability layer, leaf replacements only on the actual row mass.
// No simultaneous replacement at an ancestor and no nested correction.
fn leafwork(pool:&mut Store,index:u64,variant:u64,n:usize,inspect:bool)->Res<(Vec<usize>,V)>{
    let mut z=Totals::default();
    let mut out=vec![];let mut prices=vec![];let mut short=0;
    for j in 0..pool.fronts.len(){
        let f=&pool.fronts[j];
        if f.terminal{prices.push(f.base);out.push(json!([f.base,[]]));continue}
        let prefix=f.before.spent;let mut v=prefix;let mut proof=vec![];
        for row in pool.law(j)?{
            let mut old=0.;let mut fresh=vec![];
            let y=pool.states[row.id].clone();
            if !y.s.is_over{
                let mut c=fragment(&y,false,inspect)?;
                old=c.fronts[best(&c.fronts)].base;
                z.consume(&c);
                if row.real>0.{
                    for k in 0..n{
                        let x=play(&mut c,None,serial(30,index,k),variant,&mut z,false,None)?;
                        if x.hp.is_none(){short+=1;break}
                        fresh.push(x.c())
                    }
                }
            }
            let delta=if fresh.len()==n{fresh.iter().sum::<f64>()/n as f64-old}else{0.};
            v+=row.p*(row.via+old)+row.real*delta;
            proof.push(json!([row.p,row.real,row.via,old,fresh]))
        }
        prices.push(v);out.push(json!([prefix,proof]))
    }
    let j=(0..prices.len()).min_by(|&a,&b|prices[a].total_cmp(&prices[b])).unwrap();
    Ok(record(pool,j,json!({"kind":5,"proof":out,"prices":prices,"bad":short}),&z))
}
pub fn search(p:Position,index:u64,mode:u64,inspect:bool)->Res<(Vec<usize>,V)>{
    let variant=opt_d("RO1_PI",0);
    let mut q=Store::new(p,inspect,false,false);
    let mut z=Totals::default();
    if mode>=6{
        q.ro.small=true;q.ro.skip=mode==7;
        q.prices(0,false)?;
        let j=if mode==8{best(&q.fronts)}else{0};
        return Ok(record(&q,j,json!({"kind":mode}),&z))
    }
    q.prices(0,true)?;
    let num=opt_d("RO1_N",8).max(1)as usize;
    let final_n=opt_d("RO1_K",8).max(1)as usize;
    if mode==5{return leafwork(&mut q,index,variant,num,inspect)}
    let n=q.fronts.len();
    let mut first:Vec<_>=(0..n).collect();
    first.sort_by(|&a,&b|q.fronts[a].base.total_cmp(&q.fronts[b].base));
    let safe=first[0];
    if n==1||q.fronts[safe].terminal&&q.fronts[safe].hp>0{
        return Ok(record(&q,safe,json!({"kind":mode,"safe":safe,"short":true}),&z))
    }
    let mut early=vec![];let mut book=vec![];
    let mut scores=vec![0i64;n];let mut caps:Vec<Vec<(usize,Spot,i64)>>=(0..n).map(|_|vec![]).collect();
    let reverse=opt_d("RO1_REV",0)>0;
    let mut order:Vec<_>=(0..num).collect();if reverse{order.reverse()}
    for k in order{
        let mut col=vec![];
        for j in 0..n{
            let mut r=Rule::fresh();
            let x=play(&mut q,Some(j),serial(10,index,k),variant,&mut z,false,
                  if mode>1{Some(&mut r)}else{None})?;
            if x.hp.is_none(){return Ok(record(&q,safe,json!({"kind":mode,"bad":1,"safe":safe}),&z))}
            scores[j]+=x.u();
            col.push([x.hp.unwrap()as i64,x.cost as i64]);
            for (i,s) in r.capture.into_iter().enumerate(){
                let value=s.weight+if x.hp==Some(0){35}else{0};
                caps[j].push((2*k+i,s,value))
            }
        }
        early.push((k,col));
    }
    early.sort_by_key(|a|a.0);
    first.sort_by_key(|&j|-scores[j]);
    let ids=[first[0],first[1]];
    let mut weights=[0i64;2];let mut visits=[0i64;2];let mut side=[[0i64;2];2];
    for (a,j) in ids.into_iter().enumerate(){
        caps[j].sort_by_key(|v|v.0);
        for (i,_,v)in &caps[j]{side[a][i%2]+=v;visits[i%2]+=1}
    }
    for k in 0..2{weights[k]=side[0][k]+side[1][k]+2*(side[1][k]-side[0][k]).abs()}
    let mut at=if mode==3&&weights[1]>weights[0]{2}else{1};
    let mut rule=Rule::fresh();let mut nominated=V::Null;
    if mode==4{
        if let Some((i,s,v))=ids.iter().flat_map(|&j|caps[j].iter()).max_by_key(|v|v.2){
            at=i%2+1;
            let (p,log)=local(s,&mut z,inspect)?;
            let mut stale=s.clone();stale.h.push(usize::MAX);
            assert!(!Rule::matches(s,&stale));
            rule.witness=Some(s.clone());rule.route=p;
            nominated=json!([i,v,log]);
        }
    }else{rule.live=true}
    rule.at=at;
    let mut end=[0i64;2];let mut stats=[[0usize;3];2];
    let mut order:Vec<_>=(0..final_n).collect();if reverse{order.reverse()}
    for k in order{
        let mut col=vec![];
        for (a,j)in ids.into_iter().enumerate(){
            rule.used=false;rule.changed=false;rule.legal=false;
            let x=play(&mut q,Some(j),serial(20,index,k),variant,&mut z,false,if mode>1{Some(&mut rule)}else{None})?;
            if x.hp.is_none(){return Ok(record(&q,ids[0],json!({"kind":mode,"bad":1,"safe":safe,"initial":ids[0]}),&z))}
            stats[a][0]+=rule.used as usize;stats[a][1]+=rule.legal as usize;stats[a][2]+=rule.changed as usize;
            end[a]+=x.u();
            col.push([x.hp.unwrap()as i64,x.cost as i64,rule.used as i64,rule.legal as i64,rule.changed as i64]);
        }
        book.push((k,col));
    }
    book.sort_by_key(|v|v.0);
    let win=ids[(end[1]>end[0])as usize];
    Ok(record(&q,win,json!({"kind":mode,"safe":safe,"initial":ids[0],"ids":ids,"early":early,
        "weight":weights,"side":side,"visits":visits,"at":at,"trigger":stats,"nomination":nominated,
        "book":book,"examples":rule.log,"policy":variant,"bad":0}),&z))
}
