use super::*;
use crate::environment::Environment;
use crate::inference::{Lightweight, Model};
use std::collections::BTreeMap;

fn opening() -> (World,RunFacts) {
    for seed in 941000..941040 {
        let mut e=Environment::new(seed);
        for _ in 0..60 {
            let o=e.observe();
            if let Some(b)=o.combat.as_ref(){
                if let Ok(w)=World::opening(b,&o.run){return (w,o.run);}
                break;
            }
            let i=Lightweight.batch(&[&o])[0].best().unwrap();
            e.step(&o,i).unwrap();
        }
    }
    panic!("no supported root")
}
#[test]
fn posterior_draws_and_invariance(){
    let (mut w,r)=opening();
    // Construct distinguishable types with one duplicate in an independent fixture.
    let mut cards=w.state.player.draw.to_vec();
    cards.extend_from_slice(&w.state.player.hand);
    let mut by_type=BTreeMap::new();
    for u in cards {by_type.entry(card(&w.state,u).kind).or_insert_with(Vec::new).push(u);}
    let strike=&by_type["StrikeIronclad"];
    let defend=&by_type["DefendIronclad"];
    let p=&mut w.state.player;
    p.hand.clear();p.draw.clear();p.discard.clear();
    p.draw.extend([strike[0],strike[1],defend[0],strike[2],defend[1]]);
    p.pinned_top.push(strike[0]);p.pinned_bottom.push(defend[1]);
    p.discard.extend([strike[3],defend[2]]);
    let mut perturbed=w.clone();
    perturbed.state.player.draw[1..4].reverse();
    perturbed.state.run_rng=sts2_core::run_rng_set::RunRngSet::new_for(w.state.game_version,987654);
    let mut pairs=[0;3];
    for seed in 0..1200{
        let mut n=w.sample(seed);
        let other=perturbed.sample(seed);
        assert_eq!(n.state.player.draw,other.state.player.draw);
        if seed==0 {assert_eq!(n.packet(&r),other.packet(&r));}
        n.state.draw_into_hand(2);
        let hand=&n.state.player.hand;
        assert_eq!(hand[0],strike[0]);
        let a=card(&n.state,hand[1]).kind=="DefendIronclad";
        n.state.draw_into_hand(4);
        let hand=&n.state.player.hand;
        let b=card(&n.state,hand[2]).kind=="DefendIronclad";
        assert!(!(a&&b));
        pairs[if a{0}else if b{1}else{2}]+=1;
        assert_eq!(hand[4],defend[1]);
        assert!([strike[3],defend[2]].contains(&hand[5]));
    }
    assert!(pairs.iter().all(|n|(340..460).contains(n)),"{pairs:?}");
    println!("pair strata {pairs:?}");
}
#[test]
fn condition_after_real_observations(){
    let (mut belief,r)=opening();
    for seed in [13,31,791]{
        let mut actual=belief.sample(seed).step(&json!(["end"])).unwrap();
        let Some((draw,side))=actual.boundary.take() else {break};
        sts2_core::combat_loop::engine_resume_draw(&mut actual.state,draw,side);
        let observed=board(&actual.state);
        belief=belief.condition(&json!(["end"]),&observed).unwrap();
        assert_eq!(belief.sample(92).packet(&r)["board"],json!(observed));
        assert!(belief.step(&json!(["play",0,999])).is_err());
        let menu=belief.packet(&r);
        for key in menu["bindings"].as_array().unwrap().iter().filter(|a|a[0]=="play"){
            assert!(belief.step(key).is_ok());
        }
    }
}
