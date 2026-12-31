// The same pilot worlds and independent quote worlds across all promises.
// Curves are calculated from public states reached after the promise. Their
// arguments never include the unrevealed ticket of the actual continuation.
struct Atlas {
    book:Prices, uniform:Prices, areas:Option<por::combo::Series>, samples:Value,
}
fn survey6(root:&Driver,v:View,plan:&Plan,salt:u64,hp:usize,len:usize,n:usize,steps:&mut usize)
 -> Option<Atlas>{
    let b=v.combat?;
    let mut data=vec![vec![];len];let mut info=vec![vec![];len];
    for k in 0..n{
        let (d,f)=visible(root,v,ticket_fr(salt,31,k))?;
        let o=watch_split(d,f,plan,len,steps,&mut info);
        por::forget();
        let xs=o?;
        for (col,x)in data.iter_mut().zip(xs){if let Some(y)=x{col.push(y)}}
    }
    let (book,samples)=price_fr(&data,0,"live",b.turn,hp);
    let (uniform,_)=price_fr(&data,0,"flat",b.turn,hp);
    let areas=por::combo::Series::build(b,&info,false);
    Some(Atlas{book,uniform,areas,samples})
}
fn compare6(mut d:Driver,mut f:Frame,plan:&Plan,steps:&mut usize,base:&Atlas,own:&Atlas)
 -> Option<([f64;6],[i32;5])>{
    por::forget();
    let mut path=vec![];
    for k in 0..48{
        let v=f.view();let b=v.combat?;
        if b.turn>own.book.start{
            if k<plan.path.len(){return None}
            let mut quotes=[0.;6];
            let mut n=[0i32;5];n[0]=b.hp;
            n[1]=b.enemies.iter().map(|e|e.hp.max(0)).sum();
            n[2]=b.enemies.iter().filter(|e|e.hp>0)
                .map(|e|e.attack.map_or(0,|(a,q)|a.max(0)*q as i32)).sum();
            let get=|book:&Prices,plane:Option<&por::combo::Series>,fixed:bool|{
                por::combo::next_offer(v,book,plane,fixed)
            };
            let pq=get(&own.book,None,false)?;
            let mut cur=0;
            for x in [get(&own.book,own.areas.as_ref(),false)?,get(&base.book,base.areas.as_ref(),false)?,
                     pq,get(&base.book,None,false)?,get(&own.uniform,None,false)?,get(&own.book,None,true)?]{
                quotes[cur]=b.hp as f64-x.0;
                if cur<2{n[3+cur]=x.1 as i32}
                cur+=1;
            }
            return Some((quotes,n))
        }
        let a=if k<plan.path.len(){plan.path[k]}else{*por::rank(v,6,&path).first()?};
        if k==0{por::pin(v,a,true)}
        f=advance(&mut d,&f,a)?;*steps+=1;path.push(a);
        if f.view().combat.is_none()||d.environment().outcome().is_some(){
            if k+1<plan.path.len(){return None}
            let h=if d.environment().outcome()==Some(Outcome::Death){-46}else{f.view().run.hp};
            return Some(([h as f64;6],[h,0,0,-1,-1]))
        }
    }
    None
}
fn pulse(root:&Driver,v:View,step:usize,plans:&[Plan],best:usize,original:&[Vec<i32>],
        salt:u64,opt:&Value,attempts:&mut usize)->Option<(usize,Value)>{
    let b=v.combat?;
    let num=|s:&str|opt[s].as_u64().unwrap()as usize;
    let par=|s:&str|opt[s].as_f64().unwrap();
    let mode=opt["mode"].as_str().unwrap();
    if *attempts>=num("limit")||b.choice.is_some()||b.turn>num("stop")as u32{return None}
    let hp=b.enemies.iter().map(|e|e.hp.max(0)).sum::<i32>()as usize;
    if hp<num("minhp")||b.energy<=0||original[best].len()<2{return None}
    *attempts+=1;
    let mut steps=0;
    let fail=|status:&str,n:usize|Some((best,json!({"status":status,"committed":plans[best].path,
        "at":step,"turn":b.turn,"steps":n})));
    let mut idx=(0..plans.len()).filter(|&i|i!=best).collect::<Vec<_>>();
    let rank=|i:usize|delta(&original[i],&original[best],46.).0+0.25*(plans[i].prior-plans[best].prior);
    idx.sort_by(|&a,&b|rank(b).total_cmp(&rank(a)));idx.truncate(num("width"));idx.insert(0,best);
    let mut books=vec![];
    for &i in &idx{
        let Some(c)=survey6(root,v,&plans[i],salt,hp,num("layers"),num("survey"),&mut steps)else{
            return fail("survey_gap",steps)
        };
        books.push(c)
    }
    let mut quotes=vec![vec![];idx.len()];
    let mut hits=vec![vec![];idx.len()];
    for col in 0..num("hands"){
        let (d,f)=visible(root,v,ticket_fr(salt,32,col))?;
        for(k,&i)in idx.iter().enumerate(){
            let z=compare6(d.clone(),f.clone(),&plans[i],&mut steps,&books[0],&books[k]);
            por::forget();
            let Some((row,info))=z else{return fail("column_gap",steps)};
            quotes[k].push(row);hits[k].push(info)
        }
    }
    let Some(rolls)=trials_fr(root,v,plans,&idx,num("pilot"),salt,33,&mut steps)else{
        return fail("pilot_gap",steps)
    };
    let penalty=|i:usize,se:f64|par("margin")+par("z")*se+if plans[i].source<0&&i!=0{par("extra")}else{0.};
    let mut details=vec![];let mut top=0.;let mut challenger=best;
    let mut gains=vec![];
    for (k,&i)in idx.iter().enumerate().skip(1){
        let mut recap=vec![];
        for u in 0..6{
            let xs=quotes[k].iter().zip(&quotes[0]).map(|(x,y)|x[u]-y[u]).collect::<Vec<_>>();
            recap.push(contrast(&xs))
        }
        let x=delta(&rolls[k],&rolls[0],par("win"));
        recap.push(x);
        let j=match mode{
            "own"=>0,"shared"=>1,"pool"=>2,"static"=>3,"flat"=>4,"fixed"=>5,"plain"=>6,_=>unreachable!()
        };
        let w=par("weight");
        let g=w*recap[j].0+(1.-w)*x.0;
        let e=w*recap[j].1+(1.-w)*x.1;
        let net=g+par("prior")*(plans[i].prior-plans[best].prior)-par("pilot_z")*penalty(i,e);
        if g>0.&&net>top{top=net;challenger=i}
        gains.push([g,e,net]);details.push(recap);
    }
    let mut status="screen";let mut chosen=best;let mut test=Value::Null;let mut outcome=Value::Null;
    if challenger!=best&&opt["shadow"]!=true{
        status="test_gap";
        if let Some(grid)=trials_fr(root,v,plans,&[best,challenger],num("confirm"),salt,34,&mut steps){
            status="test";
            let (x,e)=delta(&grid[1],&grid[0],par("win"));
            let gain=par("support")*top+x-penalty(challenger,e);
            let wins=|i:usize|grid[i].iter().filter(|&&q|q>0).count();
            if gain>0.&&wins(1)+num("tol")>=wins(0){
                chosen=challenger;status="changed"
            }
            outcome=json!([x,e,gain]);test=json!(grid);
        }
    }
    Some((chosen,json!({"mode":mode,"at":step,"turn":b.turn,"status":status,"hp":hp,"life":b.hp,
        "enemy":b.enemies.iter().map(|e|(&e.kind,e.hp,e.attack)).collect::<Vec<_>>(),
        "indices":idx,"original":best,"challenger":challenger,"actual":chosen,"committed":plans[chosen].path,
        "rolls":rolls,"gain":gains,"test":test,"outcome":outcome,"steps":steps,
        "future":books.into_iter().map(|s|s.samples).collect::<Vec<_>>(),"hits":hits,
        "quotes":quotes,"parts":details})))
}
