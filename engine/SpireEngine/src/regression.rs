use super::*;
use crate::{
    environment::{Environment, Outcome},
    inference::{Lightweight, Model},
};
use CardId::*;
fn play(n: &PublicRoot, hand: u8, target: Option<u8>) -> usize {
    n.legal()
        .iter()
        .position(
            |a| matches!(a,Action::PlayCard{hand_index,target:t}if *hand_index==hand&&*t==target),
        )
        .unwrap()
}
fn natural() -> (Environment, PublicRoot) {
    let mut env = Environment::new(1011);
    for _ in 0..20 {
        if let Ok(n) = env.public_root() {
            return (env, n);
        }
        let o = env.observe();
        let i = Lightweight.batch(&[&o])[0].best().unwrap();
        env.step(&o, i).unwrap();
    }
    panic!("expected natural Seapunk opening")
}
#[test]
fn ordered_draws_match_six_world_oracle() {
    let bag = [
        (StrikeIronclad, false),
        (DefendIronclad, true),
        (StrikeIronclad, false),
    ];
    let n = PublicRoot::laboratory(&[(PommelStrike, true)], &bag, &[]).unwrap();
    let i = play(&n, 0, Some(0));
    let e = n.expand(i);
    assert_eq!(e.physical_steps, 3);
    assert_eq!(e.unresolved, 0.);
    let observed: BTreeMap<_, _> = e
        .children
        .iter()
        .map(|(p, c)| (c.observe().hand, (*p * 6.).round() as u32))
        .collect();
    let mut oracle = BTreeMap::new();
    for a in 0..3 {
        for b in 0..3 {
            if a == b {
                continue;
            }
            let mut w = n.state.clone();
            let ids = w.player.draw.clone();
            w.player.draw.clear();
            w.player.draw.extend([ids[a], ids[b], ids[3 - a - b]]);
            sts2_core::apply(&mut w, n.legal()[i].clone());
            *oracle.entry(board(&w).hand).or_insert(0) += 1;
        }
    }
    assert_eq!(observed, oracle);
    let other =
        PublicRoot::laboratory(&[(PommelStrike, true)], &[bag[1], bag[0], bag[2]], &[]).unwrap();
    for seed in 0..24 {
        assert_eq!(
            n.sample(seed).expand(i).unwrap().observe(),
            other.sample(seed).expand(i).unwrap().observe()
        );
    }
}
#[test]
fn choice_pins_are_controlled() {
    let n = PublicRoot::laboratory(
        &[(Headbutt, false), (PommelStrike, false)],
        &[(DefendIronclad, true)],
        &[(StrikeIronclad, true), (DefendIronclad, false)],
    )
    .unwrap();
    let q = n.expand(play(&n, 0, Some(1))).children.pop().unwrap().1;
    assert!(q.observe().choice.is_some());
    let mut selected = vec![];
    for (i, a) in q.legal().iter().enumerate() {
        assert!(matches!(a, Action::ResolveChoice { .. }));
        let edge = q.expand(i);
        assert_eq!(edge.unresolved, 0.);
        assert_eq!(edge.children.len(), 1);
        let c = &edge.children[0].1;
        if let Some(top) = c.observe().top.first() {
            let draw = c.expand(play(c, 0, Some(0)));
            assert_eq!(draw.children.len(), 1);
            assert_eq!(draw.children[0].1.observe().hand.last(), Some(top));
            selected.push(top.clone());
        }
    }
    selected.sort();
    selected.dedup();
    assert!(selected.len() >= 2);
}
#[test]
fn upgrade_positions_and_order_survive() {
    let n = PublicRoot::laboratory(
        &[
            (StrikeIronclad, false),
            (StrikeIronclad, true),
            (StrikeIronclad, false),
            (DefendIronclad, false),
        ],
        &[],
        &[],
    )
    .unwrap();
    let left = n.expand(play(&n, 0, Some(0))).children.pop().unwrap().1;
    let right = n.expand(play(&n, 2, Some(0))).children.pop().unwrap().1;
    assert_eq!(left.observe().enemies, right.observe().enemies);
    assert_ne!(left.observe().hand, right.observe().hand);
    assert_ne!(left.semantic_key("v1"), right.semantic_key("v1"));
    let a = n.describe_play(play(&n, 1, Some(0))).unwrap();
    let b = n.describe_play(play(&n, 3, None)).unwrap();
    let [ab, ba] = n.play_orders(&a, &b).unwrap();
    assert_eq!(ab.observe().enemies, ba.observe().enemies);
    assert_ne!(ab.observe().discard, ba.observe().discard);
    assert_ne!(ab.semantic_key("v1"), ab.semantic_key("v2"));
}
#[test]
fn random_target_and_generation() {
    let n = PublicRoot::laboratory(&[(SwordBoomerang, false), (InfernalBlade, false)], &[], &[])
        .unwrap();
    let i = play(&n, 0, None);
    let edge = n.expand(i);
    assert_eq!(edge.children.len(), 8);
    assert_eq!(edge.physical_steps, 15);
    let mut distribution = BTreeMap::new();
    for (p, s) in &edge.children {
        assert_eq!(*p, 0.125);
        *distribution.entry(s.observe().enemies[0].hp).or_insert(0) += 1;
    }
    assert_eq!(
        distribution.values().copied().collect::<Vec<_>>(),
        [1, 3, 3, 1]
    );
    let gen = play(&n, 1, None);
    let generated = n.expand(gen);
    let count = generated.children.len();
    assert!(count > 10);
    assert!((generated.children.iter().map(|(p, _)| p).sum::<f64>() - 1.).abs() < 1e-10);
    assert!(generated
        .children
        .iter()
        .all(|(_, b)| b.observe().hand.last().unwrap().cost == 0));
    let mut low = n.clone();
    let uid = low.state.enemy_uids[0];
    low.state
        .creatures
        .iter_mut()
        .find(|c| c.id == uid.0)
        .unwrap()
        .current_hp = 1;
    let edge = low.expand(i);
    assert!((edge.children.iter().map(|x| x.0).sum::<f64>() - 1.).abs() < 1e-10);
    assert!(edge.children.len() < 8);
}
#[test]
fn paused_c_equals_uninterrupted_rule_state() {
    let (mut env, root) = natural();
    let saved = env.checkpoint();
    let o = env.observe();
    env.step(&o, 0).unwrap();
    assert_eq!(env.step(&o, 0), Err(Outcome::Illegal));
    env.restore(&saved);
    assert_eq!(env.observe().menu, o.menu);
    let menu = root.legal();
    let end = menu
        .iter()
        .position(|a| matches!(a, Action::EndTurn))
        .unwrap();
    for seed in 0..8 {
        let sample = root.sample(seed);
        let mut straight = sample.state.clone();
        sts2_core::apply(&mut straight, Action::EndTurn);
        let c = sample.expand(end).unwrap();
        assert_eq!(c.boundary().unwrap().draw_count, 5);
        assert!(c.legal().is_empty());
        assert!(c.observe().hand.is_empty());
        let resumed = c.resume().unwrap();
        assert_eq!(format!("{:?}", resumed.state), format!("{straight:?}"));
    }
    let c = root.expand(end).children.pop().unwrap().1;
    let partial = c.resume_limited(3);
    assert_eq!(partial.physical_steps, 3);
    assert!(partial.unresolved > 0.);
    assert!(
        (partial.children.iter().map(|x| x.0).sum::<f64>() + partial.unresolved - 1.).abs() < 1e-10
    );
    let all = c.resume();
    assert_eq!(all.children.len(), 500);
    assert!((all.children.iter().map(|x| x.0).sum::<f64>() - 1.).abs() < 1e-10);
}
#[test]
fn pinned_top_middle_bottom() {
    let n = PublicRoot::laboratory_piles(
        &[(PommelStrike, true)],
        &[(DefendIronclad, true)],
        &[],
        &[(StrikeIronclad, false)],
        &[],
    )
    .unwrap();
    let e = n.expand(play(&n, 0, Some(0)));
    assert_eq!(e.children.len(), 1);
    let b = e.children[0].1.observe();
    assert!(b.top.is_empty() && b.bottom.is_empty());
    assert_eq!(
        b.hand
            .iter()
            .map(|v| (&*v.kind, v.level))
            .collect::<Vec<_>>(),
        [("DefendIronclad", 1), ("StrikeIronclad", 0)]
    );
}
#[test]
fn crystal_stops_before_payment_and_can_be_retried() {
    let mut env = Environment::new(1074);
    for _ in 0..4000 {
        let o = env.observe();
        let a = Lightweight.batch(&[&o])[0].best().unwrap();
        if o.run.event.as_deref() == Some("CrystalSphere") {
            let key = env.physical_key();
            assert_eq!(
                env.step(&o, a),
                Err(Outcome::Unresolved("CrystalSphereDigMenu".into()))
            );
            assert!(key == env.physical_key());
            assert_eq!(env.observe().run, o.run);
            return;
        }
        env.step(&o, a).unwrap();
    }
    panic!("missing expected blocking event")
}

#[test]
fn truncation_and_illegal_are_distinct_from_death() {
    let mut env = Environment::new(1011);
    let o = env.observe();
    let key = env.physical_key();
    assert_eq!(env.step(&o, o.menu.len()), Err(Outcome::Illegal));
    assert!(env.physical_key() == key);
    let mut output = Vec::new();
    let summary =
        crate::production::run_batch(&[1011], &Lightweight, &Lightweight, 0, &mut output).unwrap();
    assert_eq!(summary["runs"][0]["outcome"], "Truncated");
    assert_eq!(summary["samples"], 0);
}
#[test]
fn condition_on_next_real_decision() {
    let (mut env, root) = natural();
    let index = play(&root, 0, Some(0));
    let result = root.expand(index);
    let o = env.observe();
    let crate::environment::Menu::Run(actions) = &o.bindings else {
        panic!()
    };
    let binding = actions
        .iter()
        .position(|a| {
            matches!(
                a,
                sts2_core::run_manager::RunAction::PlayCard {
                    hand_idx: 0,
                    target: Some(0)
                }
            )
        })
        .unwrap();
    env.step(&o, binding).unwrap();
    let (p, next) = result
        .condition(&env.observe().combat.unwrap(), None)
        .unwrap();
    assert_eq!(p, 1.);
    assert!(next.legal().len() > 1);
}
