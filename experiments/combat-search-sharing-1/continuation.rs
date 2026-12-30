// Evaluation harness only. The policy enters quote12 after the forced public
// fragment. Outcome tickets are consumed exclusively by the test environment.
fn continuation_ss(q:&V,start:kernel9::Position)->Res<V>{
    use kernel9::*;
    let verify=q["diff_ss"]==true;
    let mut pool=wide12::Store::new(start.clone(),verify,false,false);
    pool.prices(0,true)?;
    let ids:Vec<usize>=serde_json::from_value(q["cont_ss"].clone()).unwrap();
    let begin=q["serial_ss"].as_u64().unwrap();
    let cnt=q["n_ss"].as_u64().unwrap();
    let ix=q["step_d"].as_u64().unwrap();
    let rollout=q["roll_ss"]==true;
    let mut report=vec![];
    let mut w=Work::default();w.inspect=verify;
    for column in 0..cnt{
        let serial=begin+(column<<12);
        let mut sample=vec![];
        for &slot in &ids{
            let tick=Instant::now();
            let mut player=start.clone();
            let mut path=pool.fronts[slot].seq.clone();
            let mut draw=0u64;let mut cost=0.;let mut acts=0;let mut drinks=0;
            let mut history=vec![];
            let mut stamp=14695981039346656037u64;let mut done=false;
            let mut decisions=0;let mut ply=vec![];
            for j in 0..160{
                if j>0{
                    player.spent=0.;
                    if rollout{
                        let ops=menu(&player.s);
                        path=vec![por12::list(&board(&player.s),&ops,&history)[0]];
                    }else{
                        // The same frozen continuation, no proposal or outcomes
                        // from the root comparison. The seed is the decision index.
                        algebra9::project(Rc::make_mut(&mut player.s));
                        let (v,_)=math12::solver::quote12(player.clone(),false,false,false,ix+j,7,58000)?;
                        path=v;
                    }
                }
                if path.is_empty(){return Err("empty forced fragment".into())}
                decisions+=1;
                if verify{ply.push((path.clone(),board(&player.s).hp,board(&player.s).turn))}
                for (offset,&bind) in path.iter().enumerate(){
                    let ops=menu(&player.s);
                    let op=ops.get(bind).ok_or("lost binding")?;
                    if matches!(op.run,Action::DrinkPotion{..}){drinks+=1}
                    if j>0||offset+1==path.len(){
                        if matches!(op.run,Action::EndTurn){history.clear()}else{history.push(bind)}
                    }
                    let p=edge(&mut w,&player,op,Some(wide12::rank(serial^draw)),0.)?;
                    if p.law.choices>0{draw+=1}
                    if offset+1<path.len()&&(p.pos.s.is_over||p.law.choices>0||p.pos.s.pending_choice.is_some()){
                        return Err("committed across information boundary".into())
                    }
                    cost+=p.pos.spent-player.spent;
                    acts+=1;
                    stamp=(stamp^bind as u64).wrapping_mul(1099511628211);
                    player=p.pos;
                }
                if player.s.is_over{done=true;break}
                if acts>=400{break}
            }
            let hp=if done{Some(wide12::hp(&player))}else{None};
            assert!(draw<4096);
            if rollout{
                let native=pool.sample(slot,serial);
                if native.is_some(){assert_eq!(hp,native)}
            }
            sample.push(json!([hp,cost,acts,decisions,draw,drinks,stamp,ns(tick),ply]));
        }
        report.push(sample)
    }
    let m=pool.fronts.iter().map(|f|f.seq.clone()).collect::<Vec<_>>();
    Ok(json!({"menu":m,"runs":report,"start":begin,"ids":ids,"checks":w.checks,"roll":rollout}))
}
