fn token(s:&str)->i32{(s.bytes().fold(2166136261u32,|h,b|(h^b as u32).wrapping_mul(16777619))%2047+1) as i32}
fn night_obs(d:&Driver,v:View)->Value{
    let b=v.combat.unwrap();let cards=d.environment().night_cards();let enemies=d.environment().night_enemies();
    let mut ids=vec![];let mut rows=vec![];
    for (uid,z,c) in &cards{
        ids.push(*uid);
        rows.push(json!([token(&c.kind),token(&c.card_type),token(&c.target),*z,c.cost,c.base_cost,c.damage,c.block,c.level,c.replay,c.enchantments.len(),(c.affliction!="None") as i32]));
    }
    let er:Vec<_>=b.enemies.iter().map(|e|json!([token(&e.kind),token(e.intent.as_deref().unwrap_or("")),e.hp,e.max_hp,e.block,e.attack.map_or(0,|a|a.0),e.attack.map_or(0,|a|a.1),e.powers.len()])).collect();
    assert_eq!(enemies.len(),er.len());
    let legal:Vec<_>=v.menu.iter().enumerate().filter(|(i,_)|Some(*i)!=v.masked).map(|(i,m)|match m{
        PlayCard{hand_idx,target}=>json!([i,*hand_idx as i32,target.map_or(-1,|x|x as i32)]),
        EndTurn=>json!([i,-1,-1]),_=>json!([i,-2,-1])
    }).collect();
    json!({"c":rows,"e":er,"g":[b.hp,b.max_hp,b.energy,b.block,b.round as i32,b.hand.len() as i32,b.bag.iter().map(|x|x.1).sum::<usize>() as i32,b.discard.len() as i32,b.powers.len() as i32,b.relics.len() as i32,b.potions.len() as i32,v.run.deck.len() as i32],"uids":ids,"enemy_ids":enemies,"legal":legal})
}
fn teacher_worlds(jobs:&Value,work:&Path){
    let mut result=vec![];
    for job in jobs.as_array().unwrap(){
        let mut d=Driver::new(job["seed"].as_u64().unwrap() as u32);let mut frame=d.observe();let mut rows=vec![];let mut checks=vec![];
        for (step,a) in job["native_tape"].as_array().unwrap().iter().enumerate(){
            let native=a.as_u64().unwrap() as usize;let v=frame.view();
            let local=(0..v.menu.len()).find(|&i|frame.native_index(i)==Some(native)).expect("teacher native binding");
            let combat=v.combat.is_some();let floor=v.run.floor;
            if combat{
                rows.push(json!([step,floor,v.combat.unwrap().round,native,night_obs(&d,v)]));
            }
            let next=d.step(&frame,local).expect("teacher native replay");
            if combat && (next.view().combat.is_none() || next.view().run.floor!=floor || d.environment().outcome().is_some()){
                checks.push(json!([step,if d.environment().outcome()==Some(Outcome::Death){0}else{hp(next.view())}]));
            }
            frame=next;
        }
        result.push(json!({"world":job["seed"],"obs":rows,"settlements":checks}));
    }
    fs::write(work.join("episodes.json"),serde_json::to_vec(&result).unwrap()).unwrap();
}
