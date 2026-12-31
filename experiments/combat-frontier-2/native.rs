// Forecast, screen and confirmation never share simulated tickets. Start from
// the actual T decision, including its own confirm step. Do not replace misses.
use por::combo::{Window,Prices};
fn ticket_fr(salt:u64,id:u64,k:usize)->u64{
    mix(salt ^ (0x466e_3200_0000_0000 | (id<<32) | k as u64))
}
fn visible(root:&Driver,v:View,seed:u64)->Option<(Driver,Frame)>{
    let mut d=Driver::from_environment(root.environment().paired_world(seed));
    let f=d.observe();let p=f.view();
    if p.combat!=v.combat||p.menu!=v.menu||p.masked!=v.masked||p.run.deck!=v.run.deck{return None}
    Some((d,f))
}
fn watch_fr(mut d:Driver,mut f:Frame,plan:&Plan,n:usize,steps:&mut usize)
    ->Option<Vec<Option<Window>>>{
    por::forget();
    let mut path=Vec::new();
    let start=f.view().combat?.turn;
    let mut turn=start;
    let mut out=vec![None;n];
    for i in 0..112 {
        let v=f.view();let b=v.combat?;
        if b.turn!=turn{turn=b.turn;path.clear();por::forget()}
        let gap=turn.saturating_sub(start)as usize;
        if gap>0{
            if gap>n{return Some(out)}
            if out[gap-1].is_none(){out[gap-1]=por::combo::supply(v)}
            if gap==n&&out[gap-1].is_some(){return Some(out)}
        }
        let a=if i<plan.path.len(){plan.path[i]}else{*por::rank(v,6,&path).first()?};
        if i==0{por::pin(v,a,true)}
        f=advance(&mut d,&f,a)?;*steps+=1;path.push(a);
        if f.view().combat.is_none()||d.environment().outcome().is_some(){return Some(out)}
    }
    None
}
fn price_fr(data:&[Vec<Window>],scale:i32,mode:&str,start:u32,hp:usize)->(Prices,Value){
    let l=data.len();
    let n=hp.clamp(96,600)+1;
    let mut costs=(0..n).map(|j|j as f64*6.).collect::<Vec<_>>();
    let mut book=Prices{start,scale,..Prices::default()};
    let mut notes=Vec::new();
    let count=data.iter().map(|x|x.len()).sum::<usize>();
    let flat=data.iter().flatten().map(|x|x.attack as f64).sum::<f64>()/(count.max(1)as f64);
    for t in (0..l).rev(){
        let window=&data[t];
        let rows=window.len();
        if rows==0{
            book.curves.push(costs.iter().map(|x|x.round()as i32).collect());
            notes.push(json!([0]));continue
        }
        let mut front=vec![0.;n];
        for sample in window {
            let inc=if mode=="flat"{flat}else{sample.attack as f64};
            let mut cur=vec![1e10f64;n];
            for &(x,y) in &sample.front{
                let x=(x as usize).min(n-1);
                let due=(inc-y as f64).max(0.)*12.;
                cur[..=x].fill(0.);
                for (p,c)in cur[x+1..].iter_mut().zip(&costs[1..]){
                    *p=p.min(due+c)
                }
            }
            for (p,c) in front.iter_mut().zip(&cur){*p+=c/(rows as f64)}
        }
        costs=front;
        let avg=|f:fn(&Window)->i32|window.iter().map(f).sum::<i32>()as f64/rows as f64;
        notes.push(json!([rows,avg(|s|s.attack),avg(|s|s.hp),avg(|s|s.front.len()as i32),
           avg(|s|s.front.last().unwrap().0),avg(|s|s.front.first().unwrap().1),
           ([6,12,18,24,48,96].map(|j|costs[j]/12.))]));
        book.curves.push(costs.iter().map(|x|x.round()as i32).collect());
    }
    notes.reverse();book.curves.reverse();
    (book,json!(notes))
}
fn trials_fr(root:&Driver,v:View,plans:&[Plan],idx:&[usize],count:usize,salt:u64,id:u64,steps:&mut usize)
 -> Option<Vec<Vec<i32>>>{
    let mut out=vec![Vec::with_capacity(count);idx.len()];
    for k in 0..count{
        let(d,f)=visible(root,v,ticket_fr(salt,id,k))?;
        for(j,&i)in idx.iter().enumerate(){
            let h=simulate(d.clone(),f.clone(),&plans[i],112,steps)?;
            out[j].push(h)
        }
        por::forget();
    }
    Some(out)
}
fn reason(root:&Driver,v:View,step:usize,plans:&[Plan],best:usize,original:&[Vec<i32>],
    _choices:&[Value],salt:u64,opt:&Value,attempts:&mut usize)->Option<(usize,Value)>{
    let b=v.combat?;
    let num=|s:&str|opt[s].as_u64().unwrap()as usize;
    let mode=opt["mode"].as_str().unwrap();
    if mode=="off"||*attempts>=num("limit")||b.choice.is_some()||b.turn>num("stop")as u32{return None}
    let hp=b.enemies.iter().map(|e|e.hp.max(0)).sum::<i32>() as usize;
    if hp<num("minhp")||b.energy<=0{return None}
    let history=original[best].len();
    if history<2{return None}
    let utility=|j:usize|delta(&original[j],&original[best],46.).0+0.25*(plans[j].prior-plans[best].prior);
    let mut idx=(0..plans.len()).filter(|&j|j!=best).collect::<Vec<_>>();
    idx.sort_by(|&a,&b|utility(b).total_cmp(&utility(a)));
    idx.truncate(num("width"));
    idx.insert(0,best);
    if idx.len()<2{return None}
    *attempts+=1;
    let mut steps=0;
    let l=num("layers");
    let mut data=vec![vec![];l];
    for k in 0..num("survey"){
        let(d,f)=visible(root,v,ticket_fr(salt,1,k))?;
        let trace=watch_fr(d,f,&plans[best],l,&mut steps);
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
    assert!(por::combo::install(Some(book)).is_none());
    let scout=trials_fr(root,v,plans,&idx,num("pilot"),salt,2,&mut steps);
    let mut chosen=best;let mut challenger=best;
    let mut gains=vec![];let mut outcome=Value::Null;let mut confirm=Value::Null;
    let mut status="screen_gap";
    let penalty=|j:usize,se:f64|opt["margin"].as_f64().unwrap()+0.2*se+
        if plans[j].source<0&&j!=0{0.8}else{0.};
    if let Some(ref scout)=scout{
        status="screen";
        let mut top=0.;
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
    por::forget();
    let sample=if opt["trace"]==true{
        json!(data.iter().map(|w|w.iter().map(|x|(&x.attack,&x.hp,&x.front)).collect::<Vec<_>>()).collect::<Vec<_>>())
    }else{Value::Null};
    Some((chosen,json!({"mode":mode,"at":step,"turn":b.turn,"status":status,
        "hp":hp,"life":b.hp,"enemy":b.enemies.iter().map(|e|(&e.kind,e.hp,e.attack)).collect::<Vec<_>>(),
        "original":best,"indices":idx,"challenger":challenger,"actual":chosen,
        "committed":plans[chosen].path,"rolls":scout,"gain":gains,"test":confirm,"outcome":outcome,
        "forecast":rows,"sample":sample,"steps":steps,"adjust":[book.count,book.raised,book.lowered]})))
}
