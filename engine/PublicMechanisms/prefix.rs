/// Diagnostic only. A body-level checkpoint has its own event unit. It is not an action endpoint.
fn draw_prefixes(truth:&CombatState,belt:bool,edges:&Value)->Value{
    let mut out=vec![];
    for edge in edges.as_array().unwrap(){
        let path=edge[0].as_array().unwrap();
        if path.len()!=1 || edge[1]!="chance"{continue}
        let i=path[0].as_u64().unwrap() as usize;
        let m=menu(truth,belt)[i].clone();
        let Move::Core(Action::PlayCard{hand_index,..})=&m else{continue};
        let b=board(truth);
        if !matches!(b.hand[*hand_index as usize].kind.as_str(),"PommelStrike"|"ShrugItOff") || !guard(truth,&b,&m){continue}
        let mut observations=vec![];
        for blind in [true,false]{
            let mut s=truth.clone();
            if blind{sts2_core::blindfold::belief_root(&mut s,122901);}
            let fp=s.run_rng.combat_counter_fingerprint();let legacy=s.rng.counter();
            sts2_content::observed_draw::start();let _=apply(&mut s,&m);
            let Some(mid)=sts2_content::observed_draw::take() else{break};
            if mid.run_rng.combat_counter_fingerprint()!=fp || mid.rng.counter()!=legacy || mid.enemy_uids!=truth.enemy_uids{break}
            let v=board(&mid);
            if v.bag.len()<2 || !v.top.is_empty() || v.hand.len()>=10 || v.terminal.is_some(){break}
            observations.push(json!({"hp":v.hp,"block":v.block,"energy":v.energy,"enemy_hp":v.enemies.iter().map(|e|e.hp).collect::<Vec<_>>()}));
        }
        if observations.len()==2{assert_eq!(observations[0],observations[1]);out.push(json!([i,observations[0]]));}
    }
    json!(out)
}
