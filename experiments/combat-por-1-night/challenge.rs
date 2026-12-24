//! Compete **before** committing a deterministic plan. Compare its already available C
//! score against real, conditionally averaged immediate reveals on the same public board.
//! Do not touch accepted B/C interventions, actual native RNG, wins or any private draw.
use super::*;
#[allow(clippy::too_many_arguments)]
pub(crate) fn contest(a:&Assets, f:&Features,r:&Rules,net:&Policy,job:&Value,d:&Driver,
    v:View,lead:usize,ranked:&[usize],step:usize,entry:usize,room:&str,log:&Value)->usize{
    assert!(log["has_reference"]==true && log["chosen"].is_number() && log.get("chance_override").is_none());
    let Some(all)=log["prefixes"].as_array()else{return lead;};
    if !all.iter().any(|q|q.get("event").is_some() && q["prefix"].as_array().is_some_and(Vec::is_empty)
        && matches!(q["binding"]["kind"].as_str(),Some("card"|"potion"))){return lead;}
    let order=all_ranked(v,ranked);
    let table:Vec<_>=order.iter().map(|&i|json!([i,audit_binding(v,i)])).collect();
    let qty=cfg().challenge;
    let req=json!({"step":step,"entry":entry,"act":v.run.act,"room":room,"baseline":lead,
      "ranked":table,"dose":qty,"option":log["chosen"],"prefixes":all});
    let reply=request(json!({"por_keys":req}));
    if reply.is_null(){return lead;}
    let keys:Vec<u64>=serde_json::from_value(reply["keys"].clone()).unwrap();
    let actions:Vec<usize>=serde_json::from_value(reply["actions"].clone()).unwrap();
    assert!(keys.len()==qty && keys.iter().enumerate().all(|(i,k)|!keys[..i].contains(k)));
    assert!(actions.len()>=2&&actions.len()<=5&&actions[0]==lead&&actions.iter().enumerate().all(|(j,k)|order.contains(k)&&!actions[..j].contains(k)));
    chance(2);
    let test:Vec<_>=actions.iter().skip(1).map(|&i|cache_samples(a,f,r,net,job,d,v,i,&keys)).collect();
    let winner=request(json!({"por_eval":test,"deck":v.run.deck})).as_u64().unwrap()as usize;
    assert!(actions.contains(&winner)&&Some(winner)!=v.masked);
    winner
}
