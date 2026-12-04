fn revised_rpc(payload:Value)->Value{
    println!("{}",payload);std::io::stdout().flush().unwrap();
    let mut line=String::new();std::io::stdin().read_line(&mut line).unwrap();
    serde_json::from_str(&line).unwrap()
}
fn revised_dispatch(d:&Driver,v:View,a:&Assets,f:&Features,r:&Rules,net:&Policy,p:&Packed,logits:&[f32],job:&Value,steps:usize,
    queued:&mut std::collections::VecDeque<usize>,expected:&mut Value,logs:&mut Vec<Value>){
    let now=Instant::now();
    let mode=job["rep12d"].as_str().unwrap();
    let salt=129;
    let ranked=ranked_actions(p,logits);
    let legal=v.menu.len()-usize::from(v.masked.is_some());
    let contract=revised_rpc(json!({"organize":full_obs(d,v,false),"mode":mode,"limit":job["limit"].as_u64().unwrap_or(32)}));
    let limit=contract["limit"].as_u64().unwrap() as usize;
    let mut log=json!({"step":steps,"turn":v.combat.unwrap().round,"floor":v.run.floor,"deck_size":v.run.deck.len(),"legal":legal,"limit":limit,
        "dimensions":contract["dimensions"],"proposals":contract["proposal_counts"],"actor_witness":contract["decision"],"preflight":[]});
    let mut pre=NightStats::default();
    let mut reveal=None;let mut preflight=Vec::new();let mut memory=std::collections::HashMap::new();
    let shell=Driver::from_environment(d.environment().search_copy(salt));
    let mut observer=shell.clone();let frame=observer.observe();
    // Two distinct legal checks at most. The real game state is not advanced by a probe.
    for i in ints(&contract["preflight"]){
        if pre.steps>=2{break;}
        let Some(local)=(0..v.menu.len()).find(|&l|frame.native_index(l)==Some(i)) else{continue};
        let moved=deterministic_step(observer.clone(),local,&mut pre);
        if matches!(&moved,SavedStep::Error(_)){pre.illegal+=1;}
        let why=match &moved{SavedStep::Reveal(s)=>*s,SavedStep::Error(s)=>*s,SavedStep::End(_)=>"closed",SavedStep::Next(_)=>"deterministic"};
        preflight.push(json!({"action":i,"name":format!("{:?}",v.menu[i]),"reason":why}));
        if let SavedStep::Reveal(_) = &moved {
            if contract["commit"].as_u64()==Some(i as u64) {reveal=Some(i);}
        }
        memory.insert(vec![i],moved);
    }
    log["preflight"]=json!(preflight);
    if let Some(i)=reveal {
        queued.push_back(i);
        log["actual_reveal"]=json!(i);
        log["revealed_card"]=match v.menu[i]{PlayCard{hand_idx,..}=>json!(v.combat.unwrap().hand[hand_idx].kind),_=>Value::Null};
        log["reference_exit"]=json!("preflight_learned_reveal");
        log["stats"]=json!({"legal":legal,"admitted":legal,"steps":pre.steps,"chance":1,"active_reveal":1,"skipped_budget":limit.saturating_sub(pre.steps),"invalid":pre.illegal});
        log["options"]=json!([]);log["count"]=json!(0);log["generation_ns"]=json!(now.elapsed().as_nanos() as u64);
        logs.push(log);return;
    }
    let (options,reference,exit,allowed)=if mode=="B"{
        let result=open_plan(d,a,f,r,net,&ranked,salt,limit.saturating_sub(pre.steps));
        log["stats"]=result.stats();
        log["stats"]["steps"]=json!(result.transitions+pre.steps);
        log["stats"]["invalid"]=json!(result.invalid+pre.illegal);
        log["prefixes"]=json!(result.prefixes);
        let reason=if result.reference{"complete"}else if result.prefixes.iter().any(|x|x["reference"]==true && x.get("reveal_action").is_some()){
            "random_information"
        }else if result.budget>0{"budget"}else if result.invalid>0{"native_error"}else{"no_boundary"};
        let may=contract["commit"].as_u64();
        let constrained=result.choices.iter().enumerate().filter_map(|(i,m)|(may.is_some()&&m["actions"][0].as_u64()==may).then_some(i)).collect::<Vec<_>>();
        (result.choices,result.reference,reason.to_string(),constrained)
    }else{
        let (result,trace,ref_exit,refreshes)=joint_routes(&shell,a,f,r,net,&ranked,mode,&contract,memory,pre);
        let st=&result.stats;
        log["stats"]=json!({"legal":legal,"admitted":legal,"steps":st.steps,"chance":st.chance,"unknown_draw":st.draw,"known_draws":st.known,"attempts":st.paths,
            "root_tried":result.first.len(),"invalid":st.illegal,"duplicates":st.repeated,"uncertain_kept":st.uncertain,"budget_frontiers":st.exhausted,
            "cache_hits":st.cache_hits,"logical":st.logical,"order_unlock":st.locks_released,"target_rebind":st.target_rebound,"mechanism_block":st.blocked,"rolling":st.rolled,"refreshes":refreshes});
        log["trace"]=json!(trace);log["prefixes"]=json!(result.prefixes);
        let may=contract["commit"].as_u64();
        let constrained=result.choices.iter().enumerate().filter_map(|(i,m)|(may.is_some()&&m["actions"][0].as_u64()==may).then_some(i)).collect::<Vec<_>>();
        (result.choices,result.reference,ref_exit,constrained)
    };
    log["reference_exit"]=json!(exit);log["has_reference"]=json!(reference);
    log["generation_ns"]=json!(now.elapsed().as_nanos() as u64);log["count"]=json!(options.len());
    let unresolved_reveal=matches!(exit.as_str(),"random_information"|"rep12-draw"|"rep12-chance");
    let compare:Vec<_>=if reference{(0..options.len()).collect()}else if unresolved_reveal{vec![]}else{allowed};
    // Without a reference C, evaluate alternate endings only within a first action
    // independently committed by the public actor. No cardinal comparison with a reveal.
    let deploy=compare.len()>=2;
    log["comparable"]=json!(compare.len());log["fallback"]=json!(!deploy);
    if deploy {
        let menu:Vec<_>=compare.iter().map(|&i|&options[i]).collect();
        let chosen=revised_rpc(json!({"c_menu":menu,"deck":v.run.deck})).as_u64().unwrap() as usize;
        let i=compare[chosen];
        queued.extend(ints(&options[i]["actions"]));*expected=options[i]["end"].clone();log["chosen"]=json!(i);
    }else if !reference {
        if let Some(i)=contract["commit"].as_u64().map(|n|n as usize){
            if matches!(log["preflight"].as_array().and_then(|checks|checks.iter().find(|test|test["action"].as_u64()==Some(i as u64))).and_then(|check|check["reason"].as_str()),Some("closed"|"deterministic")){
                queued.push_back(i);log["committed_replan"]=json!(i);log["fallback"]=json!(false);
            }
        }
    }
    log["options"]=json!(options);logs.push(log);
}
fn joint_routes(shell:&Driver,a:&Assets,f:&Features,r:&Rules,net:&Policy,prior:&[usize],mode:&str,contract:&Value,
    mut memory:std::collections::HashMap<Vec<usize>,SavedStep>,pre:NightStats)->(NightMenu,Vec<Value>,String,usize){
    use std::{collections::{HashMap,BTreeSet},rc::Rc};
    let mut out=NightMenu{choices:vec![],trace:vec![],prefixes:vec![],reference:false,reveal:None,stats:pre,first:Default::default()};
    let hand=shell.environment().night_hand();let enemies=shell.environment().night_enemies();
    let mut root=shell.clone();let fr=root.observe();let v0=fr.view();let b0=v0.combat.unwrap();
    let root_energy=b0.energy;let initial_alive=b0.enemies.iter().filter(|e|e.hp>0).count();
    let root_power=&b0.powers;
    let limit=contract["limit"].as_u64().unwrap() as usize;
    let plans=contract["plans"].as_array().unwrap();
    let mut seen=BTreeSet::new();let mut priors:HashMap<Vec<usize>,usize>=HashMap::new();
    let mut refresh:HashMap<(Vec<usize>,Vec<usize>,&'static str),Value>=HashMap::new();
    let mut logs=vec![];let mut ref_exit="unattempted".to_string();
    let mut used:HashMap<&str,usize>=HashMap::new();
    for trial in 0..=plans.len(){
        if out.stats.steps>=limit||out.stats.logical>=limit*7{out.stats.exhausted+=plans.len()+1-trial;break;}
        let plan=trial.checked_sub(1).map(|i|&plans[i]);let reference=plan.is_none();
        let dimension=plan.map_or("reference",|p|p["tag"].as_str().unwrap_or("use"));
        let cap=contract["dimensions"][dimension].as_u64().unwrap_or(limit as u64) as usize;
        if !reference && *used.get(dimension).unwrap_or(&0)>=cap {continue;}
        let mut guide=plan.map(Guided::new);
        let mut bindings=hand.clone();let mut target_bindings=enemies.clone();
        let mut branch=Rc::new(shell.clone());let mut actions=vec![];let mut end=None;let reason;
        let start=out.stats.steps;let mut refreshed=false;let mut refresh_reason=None;
        let mut expected_energy=root_energy;
        out.stats.paths+=1;
        loop{
            if out.stats.steps>=limit||out.stats.logical>=limit*7 || (reference&&out.stats.steps-start>=cap) ||
                (!reference && out.stats.steps-start+used.get(dimension).copied().unwrap_or(0)>=cap) {
                reason="budget";out.stats.exhausted+=1;break;
            }
            let mut observer=(*branch).clone();let frame=observer.observe();let v=frame.view();let b=v.combat.unwrap();
            if matches!(mode,"D"|"S") && !reference && !refreshed && !actions.is_empty() && b.choice.is_none(){
                let current=branch.environment().night_hand();
                let cheaper=current.iter().zip(&b.hand).any(|(id,card)|hand.iter().position(|u|u==id).is_some_and(|i|b0.hand[i].cost>card.cost));
                let extended=b.energy>expected_energy || cheaper || current.iter().any(|u|!hand.contains(u));
                let lost=b.enemies.iter().filter(|e|e.hp>0).count()<initial_alive;
                let changed=b.powers!=*root_power || b.enemies.len()!=b0.enemies.len() || b.enemies.iter().zip(&b0.enemies).any(|(after,before)|after.powers!=before.powers);
                let cause=if extended{Some("resources")}else if lost{Some("targets")}else if changed{Some("order")}else{None};
                if let Some(tag)=cause {
                    let prior_left:Vec<_>=guide.as_ref().unwrap().left.iter().map(|s|bindings[*s]).collect();
                    let slots:Vec<_>=current.iter().enumerate().filter_map(|(i,u)|prior_left.contains(u).then_some(i)).collect();
                    let key=(actions.clone(),slots.clone(),tag);
                    if !refresh.contains_key(&key) && refresh.len()<2 {
                        let choice=revised_rpc(json!({"organize":full_obs(&branch,v,false),"mode":"refresh","intent":tag,"left":slots,"limit":limit}));
                        refresh.insert(key.clone(),choice);
                    }
                    if let Some(choice)=refresh.get(&key){
                        guide=Some(Guided::new(&choice["plans"][0]));bindings=current;
                        target_bindings=branch.environment().night_enemies();refreshed=true;refresh_reason=Some(tag);
                    }
                }
            }
            let greedy=||*priors.entry(actions.clone()).or_insert_with(||if actions.is_empty(){prior[0]}else{open_scores(v,a,f,r,net)[0]});
            let next=match guide.as_mut(){Some(g)=>g.choose(&branch,v,&bindings,&target_bindings,greedy,&mut out.stats),None=>Some({let mut g=greedy;g()})};
            let Some(next)=next else{reason="unavailable";break;};
            let Some(local)=(0..v.menu.len()).find(|&i|frame.native_index(i)==Some(next))else{reason="binding";out.stats.illegal+=1;break;};
            if actions.is_empty(){out.first.insert(next);}
            expected_energy=b.energy-match v.menu[next]{PlayCard{hand_idx,..}=>b.hand[hand_idx].cost.max(0),_=>0};
            actions.push(next);out.stats.logical+=1;
            let moved=if let Some(t)=memory.get(&actions){out.stats.cache_hits+=1;t.clone()}else{
                let m=deterministic_step(observer,local,&mut out.stats);memory.insert(actions.clone(),m.clone());m
            };
            match moved{
                SavedStep::Next(next)=>branch=next,
                SavedStep::End(value)=>{reason=if value["terminal"]==true{"terminal"}else{"boundary"};end=Some(value);break;}
                SavedStep::Error(why)=>{reason=why;out.stats.illegal+=1;break;}
                SavedStep::Reveal(why)=>{
                    reason=why;out.stats.chance+=1;out.stats.draw+=usize::from(why=="rep12-draw");
                    out.prefixes.push(json!({"prefix":&actions[..actions.len()-1],"reveal_action":next,"reference":reference,"reason":why}));
                    break;
                }
            }
        }
        *used.entry(dimension).or_default()+=out.stats.steps-start;
        if reference{ref_exit=reason.to_string();}
        if let Some(end)=end{
            if reference{out.reference=true;}
            if seen.insert(actions.clone()){
                if out.choices.iter().any(|q|q["end"]==end){out.stats.uncertain+=1;}
                out.choices.push(json!({"actions":actions,"end":end,"rank":trial,"reference":reference}));
            }else{out.stats.repeated+=1;}
        }
        logs.push(json!({"dimension":dimension,"trial":trial,"steps":out.stats.steps-start,"exit":reason,"path":actions,"refreshed":refreshed,"refresh_reason":refresh_reason}));
    }
    (out,logs,ref_exit,refresh.len())
}
