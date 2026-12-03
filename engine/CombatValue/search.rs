fn ranked_actions(p:&Packed,scores:&[f32])->Vec<usize>{
    let mut indices:Vec<_>=(0..scores.len()).collect();
    indices.sort_by(|&i,&j|scores[j].total_cmp(&scores[i]));
    indices.iter().map(|&i|p.actions[i][2] as usize).collect()
}

thread_local! {
    static SEARCH_COST:std::cell::RefCell<[usize;5]>=const {std::cell::RefCell::new([0;5])};
    static PLAN_C: std::cell::RefCell<Option<sts2_core::CombatState>>=const {std::cell::RefCell::new(None)};
}
fn planning_boundary(s:&sts2_core::CombatState,mark:i32,_:bool){
    if mark == -12 {
        PLAN_C.with(|v|*v.borrow_mut()=Some(s.clone()));
        std::panic::resume_unwind(Box::new("rep12-c"));
    }
    // Keep RNG and draw barriers active through post-combat settlement.
}
fn simple(board:&Board,action:RunAction)->bool{
    match action {
        EndTurn=>true,
        PlayCard{hand_idx,..}=>{
            let c=&board.hand[hand_idx];
            matches!(c.kind.as_str(),"DefendIronclad"|"Bash"|"StrikeIronclad"|"Taunt"|"Peck"|"UltimateStrike"|"IronWave"|"TwinStrike"|"Cleave"|"BodySlam"|"HeavyBlade"|"Thunderclap"|"Inflame"|"Flex")
              && c.enchantments.is_empty() && c.affliction=="None"
        },
        _=>false
    }
}
fn continuation(v:View,a:&Assets,f:&Features,r:&Rules,net:&Policy)->usize{
    let mut encoder=Encoder::default(); let raw=encoder.encode(v,a);
    let local=battle_local::local(&raw,v,true);
    let mut p=prepare(&local,a,f);
    battle_local::forecast(&local,&mut p,v);
    preview::add(&mut p,v);
    let g=net.graph(&local,&p,r);
    let pred=net.1.borrow_mut().run_phase(&p,&g,false,1.5,false);
    ranked_actions(&p,&pred.logits)[0]
}
fn plan(root:&Driver,a:&Assets,f:&Features,r:&Rules,net:&Policy,ranked:&[usize],salt:u64)->Vec<Value>{
    SEARCH_COST.with(|c|*c.borrow_mut()=[0;5]);
    let shell=root.environment().search_copy(salt);
    let mut out=vec![];
    let mut states:Vec<Option<sts2_core::CombatState>>=vec![];
    for (trial,&first) in ranked.iter().take(4).enumerate(){
        SEARCH_COST.with(|c|c.borrow_mut()[0]+=1);
        let mut branch=Driver::from_environment(shell.clone());
        let mut frame=branch.observe();
        let mut actions=vec![];
        let mut end=None;
        let mut state=None;
        for depth in 0..8{
            let v=frame.view();let Some(b)=v.combat else{break};
            let native=if depth==0 {first} else {continuation(v,a,f,r,net)};
            if !simple(b,v.menu[native]) || b.choice.is_some(){break}
            let Some(local)=(0..v.menu.len()).find(|&i|frame.native_index(i)==Some(native)) else{break};
            let draw_belief=(&b.bag,&b.top,&b.bottom);
            actions.push(native);
            SEARCH_COST.with(|c|c.borrow_mut()[1]+=1);
            sts2_core::combat_loop::REP9B_PRE_DRAW.with(|v|v.set(Some(planning_boundary)));
            sts2_core::REP12_SPECULATIVE.with(|v|v.set(true));
            let moved=std::panic::catch_unwind(std::panic::AssertUnwindSafe(||branch.step(&frame,local)));
            sts2_core::REP12_SPECULATIVE.with(|v|v.set(false));
            sts2_core::combat_loop::REP9B_PRE_DRAW.with(|v|v.set(None));
            match moved {
                Err(e)=>{
                    match e.downcast_ref::<&str>() {
                        Some(&"rep12-chance")=>{SEARCH_COST.with(|c|c.borrow_mut()[2]+=1);},
                        Some(&"rep12-c")=>{
                            let s=PLAN_C.with(|v|v.borrow_mut().take().unwrap());
                            let boundary=spire_engine::public::board(&s);
                            if !STRICT_BELIEF || draw_belief==(&boundary.bag,&boundary.top,&boundary.bottom){
                                end=Some(json!(boundary));state=Some(s);
                            }
                        },
                        _=>std::panic::resume_unwind(e)
                    }
                    break
                }
                Ok(Ok(next))=>{
                    if next.view().combat.is_none() || branch.environment().outcome().is_some(){
                        let death=matches!(branch.environment().outcome(),Some(Outcome::Death));
                        end=Some(json!({"terminal":true,"hp":if death{0}else{hp(next.view())}}));break
                    }
                    if STRICT_BELIEF {
                        let after=next.view().combat.unwrap();
                        if draw_belief!=(&after.bag,&after.top,&after.bottom){break}
                    }
                    frame=next;
                }
                Ok(Err(_))=>break
            }
        }
        if let Some(value)=end{
            if let Some(i)=out.iter().position(|v:&Value|v["end"]==value){
                // A matching observation alone cannot certify equivalence of latent mechanism counters.
                // Ambiguous duplicate projections exclude this entire root.
                if state.is_none() || states[i]!=state {SEARCH_COST.with(|c|c.borrow_mut()[3]+=1);return vec![]}
                SEARCH_COST.with(|c|c.borrow_mut()[4]+=1);
                continue
            }
            states.push(state);
            out.push(json!({"actions":actions,"end":value,"rank":trial}));
        } else if trial==0{return vec![]}
    }
    out
}
