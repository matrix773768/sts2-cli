
pub(super) fn bridge(q:&Value,a:&Assets,f:&Features,r:&Rules,net:&Policy)->Result<Value,&'static str>{
    if q["combat"].is_object(){return spire_engine::outer_build::turn_test(q);}
    let (x,y,mut out)=spire_engine::outer_build::bridge_inputs(q)?;
    let first=x.view();let last=y.view();
    let mut run=first.run.clone();
    run.card_reward=last.run.card_reward.clone();
    run.card_reward_enchants=last.run.card_reward_enchants.clone();
    run.card_reward_bundles=last.run.card_reward_bundles.clone();
    let v=View{run:&run,menu:last.menu,targets:last.targets,masked:last.masked,..first};
    let mut enc=Encoder::default();
    let s=enc.encode(v,a);
    let mut p=prepare(s,a,f);
    preview::add(&mut p,v);
    if p.actions.len()!=4{return Err("legal");}
    let g=net.graph(s,&p,r);
    let pred=net.1.borrow_mut().run_phase(&p,&g,true,1.0,false);
    let mut scores=[0.0f32;4];let mut order=Vec::new();
    for (i,act) in p.actions.iter().enumerate(){let j=act[2] as usize;scores[j]=pred.logits[i];order.push(j);}
    let best=order.iter().copied().reduce(|i,j|if scores[j]>scores[i]{j}else{i}).unwrap();
    out["legacy"]=json!({"pick":best,"logits":scores,"order":order,"cards":v.run.card_reward});
    Ok(out)
}
