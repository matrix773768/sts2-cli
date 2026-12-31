fn choose_fr2(root:&Driver,v:View,step:usize,plans:&[Plan],best:usize,original:&[Vec<i32>],
    _choices:&[Value],salt:u64,opt:&Value,attempts:&mut usize)->Option<(usize,Value)>{
    let b = v.combat?;
    let num=|s:&str|opt[s].as_u64().unwrap()as usize;
    let mode=opt["mode"].as_str().unwrap();
    if *attempts>=num("limit")||b.choice.is_some()||b.turn>num("stop")as u32{return None}
    let hp=b.enemies.iter().map(|e|e.hp.max(0)).sum::<i32>() as usize;
    if hp<num("minhp")||b.energy<=0||original[best].len()<2{return None}
    if opt["multi_only"]==true && b.enemies.iter().filter(|x|x.hp>0).count()<2{return None}
    *attempts+=1;
    let mut steps=0;let l=num("layers");
    let mut data=vec![vec![];l];
    let mut sp=vec![vec![];l];
    for k in 0..num("survey"){
        let(d,f)=visible(root,v,ticket_fr(salt,1,k))?;
        let trace=watch_split(d,f,&plans[best],l,&mut steps,&mut sp);
        por::forget();
        let Some(trace)=trace else{
            return Some((best,json!({"status":"survey_gap","committed":plans[best].path,"steps":steps})))
        };
        for(w,p)in data.iter_mut().zip(trace){if let Some(p)=p{w.push(p)}}
    }
    if data[0].len()<2{
        return Some((best,json!({"status":"short","committed":plans[best].path,"steps":steps})))
    }
    let (book,rows)=price_fr(&data,if mode=="fixed"{0}else{num("scale")as i32},mode,b.turn,hp);
    let series=por::combo::Series::build(b,&sp,mode=="even");
    let split=matches!(mode,"split"|"even");
    let has_table=series.is_some()&&split;
    assert!(por::combo::install(Some(book)).is_none());
    if split{assert!(por::combo::attach(series).is_none())}
    let utility=|j:usize|delta(&original[j],&original[best],46.).0+0.25*(plans[j].prior-plans[best].prior);
    let mut idx=(0..plans.len()).filter(|&j|j!=best).collect::<Vec<_>>();
    idx.sort_by(|&a,&b|utility(b).total_cmp(&utility(a)));
    let order=por::rank(v,6,&[]);por::forget();
    let preferred=order.first().copied();
    let lead=idx.iter().position(|&j|Some(plans[j].path[0])==preferred);
    let mut replace=false;
    if opt["lead"]==true && Some(plans[best].path[0])!=preferred{
        if let Some(k)=lead{
            if k>=num("width"){idx.swap(num("width")-1,k);replace=true}
        }
    }
    idx.truncate(num("width"));idx.insert(0,best);
    let mut chosen=best;let mut challenger=best;
    let mut gains=vec![];let mut outcome=Value::Null;let mut confirm=Value::Null;
    let mut status="screen_gap";
    let scout=trials_fr(root,v,plans,&idx,num("pilot"),salt,2,&mut steps);
    let penalty=|j:usize,se:f64|opt["margin"].as_f64().unwrap()+opt["z"].as_f64().unwrap()*se+
        if plans[j].source<0&&j!=0{0.8}else{0.};
    if let Some(ref scout)=scout{
        let mut top=0.;status="screen";
        for(k,&j)in idx.iter().enumerate().skip(1){
            let(d,se)=delta(&scout[k],&scout[0],46.);
            let gain=d+(plans[j].prior-plans[best].prior)*0.28-penalty(j,se)*0.6;
            gains.push([d,se,gain]);
            if d>0.&&gain>top{top=gain;challenger=j}
        }
        if challenger!=best{
            status="test_gap";
            if let Some(grid)=trials_fr(root,v,plans,&[best,challenger],num("confirm"),salt,3,&mut steps){
                status="test";
                let(d,se)=delta(&grid[1],&grid[0],46.);
                let gain=d+(plans[challenger].prior-plans[best].prior).min(0.)*0.35-penalty(challenger,se);
                if d>0.&&gain>0.{chosen=challenger;status="changed"}
                outcome=json!([d,se,gain]);confirm=json!(grid);
            }
        }
    }
    let book=por::combo::install(None).unwrap();
    let counts=por::combo::attach(None).map(|s|s.usage);
    por::forget();
    let trace=if opt["trace"]==true && has_table{
        json!(sp.iter().map(|w|w.iter().map(|p|p.record()).collect::<Vec<_>>()).collect::<Vec<_>>())
    }else{Value::Null};
    Some((chosen,json!({"mode":mode,"at":step,"turn":b.turn,"status":status,"hp":hp,"life":b.hp,
       "enemy":b.enemies.iter().map(|e|(&e.kind,e.hp,e.attack)).collect::<Vec<_>>(),
       "original":best,"indices":idx,"challenger":challenger,"actual":chosen,"lead":preferred,"new":replace,
       "committed":plans[chosen].path,"rolls":scout,"gain":gains,"test":confirm,"outcome":outcome,
       "forecast":rows,"sector":trace,"focus":counts,"steps":steps,"adjust":[book.count,book.raised,book.lowered]})))
}
