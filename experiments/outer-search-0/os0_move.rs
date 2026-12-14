
// The true origin is only used to recover the physical prefix. The job's
// synthetic seed supplies the unrelated B-policy key domain.
pub fn os0_origin(q: &Value) -> Result<Option<u32>, &'static str> {
    match q.get("os0_origin") {
        None => Ok(None),
        Some(x) => Ok(Some(u32::try_from(x.as_u64().ok_or("bad_origin")?)
                           .map_err(|_|"bad_origin")?)),
    }
}

pub fn os0_replay(driver: Driver, tape: &[Value]) -> Result<(Driver,Frame), &'static str> {
    replay(driver, tape)
}

fn os0_move(driver: Driver, frame: Frame, q: &Value) -> Result<(Driver, Frame, Value), &'static str> {
    let environment = driver.environment();
    let rs = &environment.rm.run_state;
    let view = frame.view();
    if rs.game_version!=GameVersion::V0_113_0 || rs.character_id!=CharacterId::Ironclad
        || rs.ascension_level!=10 || rs.act_index!=2 || rs.event_combat.is_some()
        || view.combat.is_some() || environment.outcome().is_some()
        || view.run.floor!=30 || view.run.phase!="MapChoice" || q["hp"]!="actual"
        || q["act2_standard"]!=true || q["terminal"]==true || q["tp8_natural"]==true
        || !q["tp8_resume"].is_null() || !q["tp8_world_key"].is_null()
        || rs.current_act_map.as_ref().and_then(|m|m.boss.as_ref()).is_none() {
        return Err("os0_context");
    }
    let boss=rs.generated_rooms.get(1).ok_or("act2_missing")?.boss_id;
    if q["enc"].as_str()!=Some(boss) { return Err("os0_wrong_boss"); }
    let moves: Vec<_>=view.menu.iter().enumerate().filter_map(|(i,a)|{
        if view.masked!=Some(i) && matches!(a,sts2_core::RunAction::Move{..}) {Some(i)}else{None}
    }).collect();
    if moves.len()!=1 || q["os0_move"].as_u64()!=Some(moves[0] as u64) {return Err("os0_move");}
    let pre=inventory(environment,&frame);
    let mut env=environment.clone();
    if q["os0_witness"]==true {
        if !q["key"].is_null() || !q["os0_origin"].is_null(){return Err("os0_witness_only");}
    } else {
        let key=q["key"].as_u64().ok_or("os0_key")?;
        env.rm.run_state.rng=RunRngSet::new_for(rs.game_version,key);
    }
    let d=Driver::from_environment(env);
    let (d,f)=replay(d, &[json!(moves[0])])?;
    let env=d.environment();
    if env.encounter().map(|v|(v.0,v.1))!=Some((boss,"Boss")) ||
        f.view().combat.is_none() || env.outcome().is_some() || f.view().run.floor!=31 {
        return Err("os0_not_direct_boss");
    }
    let entered=inventory(env,&f);
    let root=json!({"pre_move":pre,"move":moves[0],"source":entered,"entered":entered,
        "entry_hp":entered["hp"],"initial":public_frame(&f),"encounter":boss,"room":"Boss"});
    Ok((d,f,root))
}
