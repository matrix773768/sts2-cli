// Discard instance IDs before presenting a model or emitting a search request.
fn full_obs(d:&Driver,v:View,labels:bool)->Value{
    let mut base=night_obs(d,v);
    let m=base.as_object_mut().unwrap();
    m.remove("c");m.remove("e");m.remove("g");
    if !labels {m.remove("uids");m.remove("enemy_ids");}
    m.insert("board".into(),json!(v.combat.unwrap()));
    m.insert("deck".into(),json!(v.run.deck));
    m.insert("forecast".into(),json!(d.environment().public_follow_ups(v.combat.unwrap())));
    base
}
