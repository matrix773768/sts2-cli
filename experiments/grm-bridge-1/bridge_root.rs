
// Additive research endpoint for the isolated, public fixed-opportunity panel.
pub fn bridge_inputs(q:&Value)->Result<(Frame,Frame,Value), &'static str>{
    let orig=q["origin"].as_u64().unwrap() as u32;
    let new=||Driver::from_environment(Environment::cd_base(orig));
    let mut seq=q["prefix"].as_array().unwrap().clone();
    let (d,f)=replay(new(),&seq)?;
    let items=q["rp6"]["items"].as_array().unwrap();
    if items.last().unwrap()["pick"]!=3{return Err("not_pre");}
    for it in items {seq.extend(it["gap"].as_array().unwrap().iter().cloned());}
    let (own,frame,trace)=rp6_draft(d,f,q)?;
    let (_,last)=replay(new(),&seq)?;
    let before=inventory(own.environment(),&frame);
    Ok((frame,last,json!({"pre":before,"audit":trace["audit"]})))
}
pub fn turn_test(q:&Value)->Result<Value,&'static str>{
    let mut d=Driver::from_environment(Environment::enter(&q["combat"]));
    let mut f=d.observe();let mut states=vec![public_frame(&f)];
    let path=q["actions"].as_array().ok_or("actions")?;
    if path.len()>24{return Err("budget");}
    for k in path{
        let n=k.as_u64().unwrap() as usize;
        if f.native_index(n)!=Some(n){return Err("masked");}
        f=d.step(&f,n).map_err(|_|"step")?;
        states.push(public_frame(&f));
    }
    Ok(json!(states))
}
