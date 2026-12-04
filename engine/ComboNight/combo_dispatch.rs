if job["combo"]==true && combat && queued.is_empty(){
    let now=Instant::now();let mut obs=night_obs(&d,v);
    let map=obs.as_object_mut().unwrap();map.remove("uids");map.remove("enemy_ids");
    // Exploration schedule depends only on public observations and decision count.
    let b=v.combat.unwrap();let key=b.hand.iter().fold((b.round as u64)*131+b.hp.max(0) as u64,|h,c|h.wrapping_mul(16777619)^token(&c.kind) as u64);
    println!("{}",json!({"organize":obs,"explore_key":key}));std::io::stdout().flush().unwrap();
    let mut line=String::new();std::io::stdin().read_line(&mut line).unwrap();let contract:Value=serde_json::from_str(&line).unwrap();
    let ranked=ranked_actions(&p,&pred.logits);
    let result=night_plan(&d,a,f,r,net,&ranked,job["salt"].as_u64().unwrap_or(129),&contract);
    let st=&result.stats;let legal=obs["legal"].as_array().unwrap().len();
    let mut log=json!({"step":steps,"turn":v.combat.unwrap().round,"legal":legal,"deck_size":v.run.deck.len(),"count":result.choices.len(),"has_reference":result.reference,
        "limit":contract["limit"],"use":contract["use"],"target_locks":contract["target_locks"],"uncertain":contract["uncertain"],
        "plans":contract["plans"],"trace":result.trace,"prefixes":result.prefixes,"generation_ns":now.elapsed().as_nanos() as u64,
        "stats":{"legal":legal,"admitted":legal,"steps":st.steps,"chance":st.chance,"unknown_draw":st.draw,"known_draws":st.known,"attempts":st.paths,
        "root_tried":result.first.len(),"invalid":st.illegal,"duplicates":st.repeated,"uncertain_kept":st.uncertain,"budget_frontiers":st.exhausted,
        "order_unlock":st.locks_released,"target_rebind":st.target_rebound,"mechanism_block":st.blocked,"rolling":st.rolled}});
    if !result.choices.is_empty(){
        let deploy=result.reference && result.choices.len()>=2 && result.reveal.is_none();
        println!("{}",json!({"c_menu":result.choices,"deck":v.run.deck,"score_only":!deploy}));std::io::stdout().flush().unwrap();
        let mut line=String::new();std::io::stdin().read_line(&mut line).unwrap();let i:usize=line.trim().parse().unwrap();
        if deploy{queued=ints(&result.choices[i]["actions"]).into();expected=result.choices[i]["end"].clone();log["chosen"]=json!(i);}
        else{log["score_only"]=json!(i);}
    }
    if let Some(i)=result.reveal{queued.push_back(i);log["actual_reveal"]=json!(i);}
    log["options"]=json!(result.choices);menu_log.push(log);
}
