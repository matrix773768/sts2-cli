pub fn turn_test(q:&Value)->Result<Value,&'static str>{
    let mut env=Environment::enter(&q["combat"]);
    if q["plus"]==true {
        use sts2_core::{PowerKind,card_effects::apply_power_to_creature_cardless};
        let s=env.rm.combat.as_mut().ok_or("missing")?;
        let u=s.player.creature_uid.ok_or("no player")?;
        let a=s.player_power_amount(PowerKind::Strength);
        apply_power_to_creature_cardless(s,u,PowerKind::Strength,1);
        if s.player_power_amount(PowerKind::Strength)!=a+1 {return Err("intervention");}
    }
    let mut d=Driver::from_environment(env);
    let mut f=d.observe();let mut states=vec![public_frame(&f)];
    let path=q["actions"].as_array().ok_or("actions")?;
    if path.len()>240{return Err("budget");}
    for k in path{
        let n=k.as_u64().unwrap() as usize;
        if f.native_index(n)!=Some(n){return Err("masked");}
        f=d.step(&f,n).map_err(|_|"step")?;
        states.push(public_frame(&f));
    }
    Ok(json!(states))
}
