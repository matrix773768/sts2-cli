    // Select one challenger on pilot tickets. Confirm that exact intervention
    // on new columns only. No promotion of the runner-up on rejection.
    let mut best=0;
    let mut stats=vec![];
    let mut challenger=0;
    let mut test=vec![vec![],vec![]];
    let mut teststat=Value::Null;
    let pilot=num("pilot");
    let penalty=|i:usize,se:f64|par("margin")+par("z")*se+
         if plans[i].source<0||agreed.is_none(){par("extra_cost")}else{0.};
    for k in 0..num("samples"){
        let seed=mix(salt.wrapping_add((k as u64+1).wrapping_mul(0x9e3779b97f4a7c15)));
        let mut d=Driver::from_environment(root.environment().paired_world(seed));
        let f=d.observe();
        let p=f.view();
        if p.combat!=v.combat||p.menu!=v.menu||p.masked!=v.masked||p.run.deck!=v.run.deck{
            return(None,json!({"skip":"projection","steps":steps}))
        }
        if k<pilot {
            let mut column=vec![];
            for plan in &plans{
                let Some(h)=simulate(d.clone(),f.clone(),plan,num("cap"),&mut steps)else{break};
                column.push(h);
            }
            por::forget();
            if column.len()!=plans.len(){clipped+=1;break}
            for (j,h)in column.into_iter().enumerate(){outcomes[j].push(h)}
            trials+=1;
            if k+1==pilot{
                let mut max=0.;
                for (i,plan)in plans.iter().enumerate(){
                    let (diff,se)=delta(&outcomes[i],&outcomes[0],par("win"));
                    let fee=if i==0{0.}else{penalty(i,se)*par("screen_cost")};
                    let gain=diff+plan.prior*par("prior")-fee;
                    stats.push(json!([diff,se,fee,gain]));
                    if gain>max&&diff>0.{max=gain;challenger=i}
                }
                if challenger==0{break}
            }
        }else{
            let left=simulate(d.clone(),f.clone(),&plans[0],num("cap"),&mut steps);
            let right=simulate(d,f,&plans[challenger],num("cap"),&mut steps);
            por::forget();
            if let(Some(l),Some(r))=(left,right){test[0].push(l);test[1].push(r)}
            else{clipped+=1;break}
        }
    }
    if challenger>0&&test[0].len()==num("samples")-pilot&&clipped==0{
        let (diff,se)=delta(&test[1],&test[0],par("win"));
        let cost=penalty(challenger,se);
        let gain=diff+plans[challenger].prior.min(0.)*par("prior")-cost;
        teststat=json!([diff,se,cost,gain]);
        if gain>0.{best=challenger}
    }
    let chosen=(best!=0).then(||plans[best].path.clone());
    (chosen,json!({"salt":salt,"steps":steps,"n":trials,"clipped":clipped,
       "options":plans.iter().map(|p|json!([p.path,p.prior,p.source])).collect::<Vec<_>>(),
       "grid":outcomes,"stats":stats,"best":best,"agreed":agreed,
       "challenger":challenger,"test":test,"teststat":teststat}))
}
