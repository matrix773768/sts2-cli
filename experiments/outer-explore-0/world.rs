//! Fixed-tape public observer. No policy, branch step, card insertion or resampling.
use serde_json::{Value,json};
use spire_engine::{entity_input::{Driver,View},environment::Outcome,outer_value,public::CardFact};
use std::io::{self,BufRead,Write};
use sts2_core::run_manager::RunAction;
fn focus(k:&str)->bool {matches!(k,"RuptureCard"|"InfernoCard")}
fn small(c:&CardFact)->Value{json!([c.kind,c.level,c.cost,c.base_cost])}
fn deck(v:View)->Value{json!(v.run.deck.iter().map(small).collect::<Vec<_>>())}
fn receipt(d:&Driver,v:View,i:usize,raw:usize)->Value{
    let r=v.run;
    let mut p=json!({"i":i,"act":r.act,"floor":r.floor,"room":d.environment().oe_room(),
        "hp":r.hp,"max":r.max_hp,"gold":r.gold,"n":r.deck.len(),"phase":r.phase,"mask":v.masked,
        "menu":v.menu.iter().map(|a|format!("{a:?}")).collect::<Vec<_>>(),"raw":raw});
    if !r.card_reward.is_empty() || r.phase=="CardReward"{
        p["cards"]=json!(r.card_reward);p["ench"]=json!(r.card_reward_enchants);
        p["bundles"]=json!(r.card_reward_bundles);
        if let Some(adds)=d.environment().card_projection(v.menu,true){
            p["projection"]=json!(adds.iter().map(|(cs,g)|json!([cs.iter().map(small).collect::<Vec<_>>(),g])).collect::<Vec<_>>());
            if r.card_reward.iter().any(|x|focus(&x.0)){
                // Same named public fields and hypothetical deterministic additions as collect::Ledger.
                let mut cards=r.deck.clone();let mut states=vec![];let mut physical=vec![];
                for (a,(more,delta)) in adds.iter().enumerate(){
                    if !matches!(v.menu[a],RunAction::PickCardReward{..}){continue}
                    let mut ids=(0..r.deck.len()).collect::<Vec<_>>();
                    for c in more{ids.push(cards.len());cards.push(c.clone());}
                    states.push(json!({"deck":ids,"relics":r.relics,"potions":r.potions,"slots":r.potion_slots,
                       "cap":r.belt_capacity,"hp":r.hp,"max":r.max_hp,"gold":r.gold+delta,"floor":r.floor,
                       "pos":r.route.last(),"phase":"AfterCardChoice","boss":d.environment().visible_boss(),"map":0,"moves":[]}));
                    physical.push(a);
                }
                p["query"]=json!({"states":states,"cards":cards,"maps":[v.map]});p["physical"]=json!(physical);
            }
        }
    }
    if r.phase=="Shop" || v.menu.iter().any(|x|matches!(x,RunAction::ShopBuyCard{..}|RunAction::LeaveShop)){
        p["shop"]=json!(r.shop);p["relics"]=json!(r.relics);
    }
    if !v.offers.grant.is_empty(){p["grant"]=json!(v.offers.grant);p["bounds"]=json!(v.offers.grant_bounds);}
    if !r.rewards.is_empty(){p["rewards"]=json!(r.rewards);}
    if r.event.is_some(){p["event"]=json!(r.event);p["options"]=json!(r.options);}
    if !r.deck_selected.is_empty(){p["selected"]=json!(r.deck_selected);}
    p
}
fn replay(seed:u32,tape:&[Value])->Value{
    let mut d=Driver::new(seed);
    let mut frame=d.observe();
    let mut outside=vec![];let mut fights=vec![];let mut changes=vec![];
    let initial=deck(frame.view());
    let mut prior=None;let mut fp=0u64;
    for (i,a) in tape.iter().enumerate(){
        let raw=a.as_u64().unwrap() as usize;let v=frame.view();
        let Some(local)=(0..v.menu.len()).find(|&k|frame.native_index(k)==Some(raw)) else{
            return json!({"failure":"binding","step":i});
        };
        let fight=d.environment().encounter().map(|e|(v.run.floor,e));
        if let Some((floor,(enc,room,boss)))=fight.filter(|x|Some(*x)!=prior){
            fights.push(json!([i,v.run.act,floor,room,enc,boss,v.combat.map(|b|b.hp)]));
        }
        if v.combat.is_none(){outside.push(receipt(&d,v,i,raw));}
        let next=match d.step(&frame,local){Ok(n)=>n,Err(e)=>return json!({"failure":format!("{e:?}"),"step":i})};
        let g=next.view();
        if v.run.deck!=g.run.deck {changes.push(json!([i,deck(g)]));}
        if v.combat.is_none(){
            let row=outside.last_mut().unwrap();
            row["after"]=json!([g.run.hp,g.run.max_hp,g.run.gold,g.run.deck.len(),g.run.phase]);
        }
        fp=fp.rotate_left(7)^raw as u64;
        frame=next;prior=fight;
    }
    let v=frame.view();
    json!({"fp":fp,"steps":tape.len(),"initial":initial,"changes":changes,"outside":outside,"fights":fights,
           "death":d.environment().outcome()==Some(Outcome::Death),"end":outer_value::snapshot(&d,&frame),
           "act":v.run.act,"floor":v.run.floor})
}
fn main(){
    let mut out=io::BufWriter::new(io::stdout().lock());
    for l in io::stdin().lock().lines(){
        let j:Value=serde_json::from_str(&l.unwrap()).unwrap();
        let r=std::panic::catch_unwind(||replay(j["seed"].as_u64().unwrap().try_into().unwrap(),j["tape"].as_array().unwrap()))
             .unwrap_or_else(|_|json!({"failure":"native panic"}));
        serde_json::to_writer(&mut out,&r).unwrap();writeln!(out).unwrap();out.flush().unwrap();
    }
}
