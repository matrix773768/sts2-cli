// Off-policy readout only. One unconditional primary draw and three
// exchangeable replicas. All are advanced with the same committed EndTurn.
fn outcome9(d:&Driver,f:&Frame,own:&Atlas)->([f64;5],u64){
    let v=f.view();
    if v.combat.is_none()||d.environment().outcome().is_some(){
        let h=if d.environment().outcome()==Some(Outcome::Death){0.}else{v.run.hp as f64};
        return ([h;5],0)
    }
    let b=v.combat.unwrap();let h=b.hp.max(0)as f64;
    let mut out=[h;5];let mut missed=0;
    for (i,(book,plane,fixed))in [
        (&own.book,own.areas.as_ref(),false),(&own.book,None,false),(&own.uniform,None,false),(&own.book,None,true)
    ].into_iter().enumerate(){
        let Some((q,_,_))=por::combo::next_offer(v,book,plane,fixed)else{missed+=1;continue};
        out[i+1]=(h-q).max(0.);
        assert!(out[i+1].is_finite())
    }
    (out,missed)
}
fn resample9(mut d:Driver,mut f:Frame,plan:&Plan,book:&Atlas,seed:u64,steps:&mut usize)
 -> Option<(i32,Value)>{
    por::forget();
    let mut prev=vec![];let mut turn=f.view().combat?.turn;
    let start=turn;
    let mut rows=Vec::new();
    for i in 0..112{
        let v=f.view();let b=v.combat?;
        if turn!=b.turn{turn=b.turn;prev.clear();por::forget()}
        let a=if i<plan.path.len(){plan.path[i]}else{*por::rank(v,6,&prev).first()?};
        if i==0{por::pin(v,a,true)}
        if i+1>=plan.path.len()&&turn<start+8&&matches!(v.menu[a],EndTurn){
            let full=d.observe();let u=full.view();
            assert!(u.menu==v.menu&&u.masked==v.masked&&u.run.deck==v.run.deck);
            if u.combat!=v.combat{
                let mut short=u.combat?.clone();
                short.discard.clear();short.exhaust.clear();short.top.clear();short.bottom.clear();short.bag.clear();
                assert_eq!(&short,b);
            }
            let mut primary=None;
            let mut vals=vec![];let mut gaps=0;
            let offset=(turn-start)as usize;
            let level=rows.len();
            for l in 0..4{
                let ticket=ticket_fr(seed,202+offset as u64,4*level+l);
                let(mut branch,frame)=visible(&d,u,ticket)?;
                let value=advance(&mut branch,&frame,a)?;*steps+=1;
                let (scores,missing)=outcome9(&branch,&value,book);
                gaps+=missing;
                vals.push(scores);
                if l==0{primary=Some((branch,value))}
            }
            rows.push(json!([offset,vals,gaps]));
            (d,f)=primary?;
        }else{
            f=advance(&mut d,&f,a)?;*steps+=1;
        }
        prev.push(a);
        if f.view().combat.is_none()||d.environment().outcome().is_some(){
            if i+1<plan.path.len(){return None}
            let hp=if d.environment().outcome()==Some(Outcome::Death){0}else{f.view().run.hp};
            return Some((hp,json!(rows)))
        }
    }
    None
}
fn grid9(root:&Driver,v:View,plans:&[Plan],ids:&[usize],books:&[Atlas],n:usize,salt:u64,steps:&mut usize,
        log:&mut Vec<Value>)->Option<Vec<Vec<i32>>>{
    let mut results=vec![];
    for (k,&j)in ids.iter().enumerate(){
        let mut v9=vec![];let mut scores=vec![];let mut base=vec![];
        for i in 0..n{
            let seed=ticket_fr(salt,33,i);
            let (d,f)=visible(root,v,seed)?;
            let old=simulate(d.clone(),f.clone(),&plans[j],112,steps);
            por::forget();
            let outcome=resample9(d,f,&plans[j],&books[k],seed,steps);
            por::forget();
            let (h,u)=outcome?;
            scores.push(h);base.push(old?);v9.push(u);
        }
        results.push(scores);log.push(json!([j,base,v9]));
    }
    Some(results)
}
