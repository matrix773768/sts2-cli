// The prefix already entered the observed room. Keep its native world intact.
fn tp8_natural_root(driver: &Driver, frame: &Frame, query: &Value) -> Result<Value, &'static str> {
    let env = driver.environment();
    let run = &env.rm.run_state;
    let view = frame.view();
    let (encounter, room, _) = env.encounter().ok_or("tp8_missing_encounter")?;
    let board = view.combat.ok_or("tp8_missing_combat")?;
    if run.game_version != GameVersion::V0_113_0 || run.character_id != CharacterId::Ironclad
        || run.ascension_level != 10 || run.act_index != 2 || run.event_combat.is_some()
        || env.outcome().is_some() || !matches!(room, "Weak" | "Normal" | "Ordinary")
        || query["act2_standard"] != true || query["enc"].as_str() != Some(encounter)
        || query["room"].as_str() != Some(room) || query["floor"].as_i64() != Some(view.run.floor.into())
        || query["hp"] != "actual" || !query["key"].is_null() || board.hp <= 0
    {
        return Err("tp8_natural_identity");
    }
    let inventory = inventory(env, frame);
    Ok(json!({"entry_hp":board.hp, "source":inventory, "entered":inventory,
        "initial":public_frame(frame), "encounter":encounter, "room":room}))
}

fn tp8_resume_root(driver: Driver, frame: Frame, mut root: Value, query: &Value)
    -> Result<(Driver, Frame, Value), &'static str>
{
    let Some(tape) = query["tp8_resume"].as_array() else { return Ok((driver, frame, root)); };
    let (mut driver, mut frame) = replay(driver, tape)?;
    if frame.view().combat.is_none() || driver.environment().outcome().is_some() {
        return Err("tp8_resume_not_in_combat");
    }
    let public = public_frame(&frame);
    if let Some(key) = query["tp8_world_key"].as_u64() {
        let sampled = driver.environment().paired_world(key);
        driver = Driver::from_environment(sampled);
        frame = driver.observe();
        if public_frame(&frame) != public { return Err("tp8_resume_public_mismatch"); }
    }
    root["resume"] = public;
    Ok((driver, frame, root))
}
