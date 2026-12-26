use super::*;
fn sample() -> Game {
    let mut g = Game {
        enemy: 7,
        n: 3,
        ..Default::default()
    };
    g.cards[0] = Card {
        kind: 43,
        energy: 1,
        hit: 3,
        target: 3,
        ..Default::default()
    };
    g.cards[1] = Card {
        kind: 121,
        energy: 1,
        hit: 7,
        target: 3,
        ..Default::default()
    };
    g.cards[2] = Card {
        kind: 28,
        ..Default::default()
    };
    g
}
#[test]
fn tickets_are_immutable_and_cancel_on_death() {
    let g = sample();
    let root = g
        .start(SCHEMA, one(0) | one(2), 0, [3, 3, 0], 50, 4)
        .unwrap();
    let p = root.play(9).unwrap().play(1).unwrap();
    let q = p.shots().unwrap();
    let save = q;
    let branch = |j| q.resolve(j).unwrap().resolve(1 - j).unwrap();
    let a = branch(0);
    let b = branch(1);
    assert_eq!((b, a), (branch(1), branch(0)));
    assert_eq!(q, save);
    assert!(
        q.finish().is_err() && a.resolve(0).is_err() && q.resolve(0).unwrap().resolve(0).is_err()
    );
    assert_eq!(a.finish().unwrap().x[19], 3);
    let (d, v) = p.outcomes().unwrap();
    assert_eq!((d, v.len(), v[0].1), (216, 1, 216));
    assert_eq!(
        v[0].0.boundary(),
        Boundary::Terminal {
            dead: false,
            loss: 0
        }
    );
    assert!(p.play(0).is_err() && p.resume().is_err() && p.state().is_err());
}
#[test]
fn same_board_different_work_is_not_equal() {
    let mut s = State::default();
    s.x[0] = 7;
    let mut a = Move::new(s);
    a.draw = 1;
    let mut b = a;
    b.draw = 2;
    assert_ne!(a, b);
    let mut c = a;
    c.after = 1;
    assert_ne!(a, c);
}
#[test]
fn revisit_choice_with_no_repayment() {
    let mut g = Game {
        enemy: 7,
        n: 3,
        ..Default::default()
    };
    g.cards[0] = Card {
        kind: 0,
        energy: 1,
        hit: 6,
        target: 1,
        ..Default::default()
    };
    g.cards[1] = Card {
        kind: 1,
        energy: 1,
        block: 5,
        ..Default::default()
    };
    g.cards[2] = Card {
        kind: 19,
        energy: 1,
        hit: 9,
        target: 1,
        ..Default::default()
    };
    let root = g
        .start(SCHEMA, one(0) + one(1) + one(2), 0, [40, 40, 0], 40, 8)
        .unwrap();
    let p = root.play(1).unwrap().play(5).unwrap().play(9).unwrap();
    assert_eq!(p.boundary(), Boundary::Choice);
    assert_eq!(p.menu(), [65, 66]);
    assert!(p.play(0).is_err());
    let fall = |a| p.play(a).unwrap().state().unwrap();
    let x = fall(65);
    let y = fall(66);
    assert_eq!((y, x), (fall(66), fall(65)));
    assert_eq!((x.x[TOP], y.x[TOP]), (1, 2));
    assert_eq!(x.x[E], 0);
    assert_eq!(x.x[0], 25);
    assert_eq!(x.r, one(1) + one(2));
}
#[test]
fn forced_random_never_opens_a_player_turn() {
    let mut g = sample();
    g.cards[2] = Card {
        kind: 49,
        energy: 2,
        ..Default::default()
    };
    let p = g
        .start(SCHEMA, one(0) + one(2), one(1), [40, 40, 0], 5, 5)
        .unwrap()
        .play(9)
        .unwrap()
        .play(0)
        .unwrap();
    let (d, rows) = p.outcomes().unwrap();
    assert_eq!(rows.len(), 4);
    assert_eq!(rows.iter().map(|t| t.1).sum::<u64>(), d);
    for (q, _) in rows {
        assert_eq!(q.boundary(), Boundary::Forced);
        assert!(q.menu().is_empty() && q.play(0).is_err());
        let t = q.resume().unwrap();
        assert_eq!(
            t.boundary(),
            Boundary::Terminal {
                dead: true,
                loss: 5
            }
        );
    }
}
#[test]
fn invalid_and_limit_are_distinct() {
    let mut g = sample();
    let start = |g: &Game, version: &str, hand, fuel| {
        g.start(version, hand, 0, [10, 10, 0], 20, fuel).err()
    };
    assert_eq!(start(&g, "wrong", 1, 3), Some(Fault::Unsupported));
    assert_eq!(start(&g, SCHEMA, 11, 3), Some(Fault::Limit));
    let root = g.start(SCHEMA, one(0), 0, [10, 10, 0], 20, 0).unwrap();
    assert_eq!(root.play(1).err(), Some(Fault::Limit));
    assert_eq!(root.play(70).err(), Some(Fault::Illegal));
    g.cards[0].hit += 1;
    assert_eq!(start(&g, SCHEMA, 1, 3), Some(Fault::Unsupported));
    g.cards[0] = Card {
        kind: 77,
        ..Default::default()
    };
    assert_eq!(start(&g, SCHEMA, 1, 3), Some(Fault::Unsupported));
    g.n = 17;
    assert_eq!(start(&g, SCHEMA, 1, 3), Some(Fault::Limit));
}
#[test]
fn death_reaction_is_per_kill_for_both_recipes() {
    for c in &sample().cards[..2] {
        let mut s = State::default();
        s.x[..3].copy_from_slice(&[3, 3, 40]);
        let (d, mut v) = toss(s, *c, 107, false);
        let (e, mut w) = toss(s, *c, 107, true);
        for m in [&mut v, &mut w] {
            m.sort_by_key(|&(s, _)| s.x)
        }
        assert_eq!((d, &v), (e, &w));
        assert_eq!(v.iter().map(|p| p.1).sum::<u64>(), d);
        assert!(v.iter().any(|(s, _)| s.x[BOOST] == 10 && s.x[STUN] == 1));
        for (y, _) in v {
            let n = y.x[..2].iter().filter(|&&h| h == 0).count() as u8;
            assert_eq!(y.x[BOOST], 5 * n)
        }
    }
}
#[test]
fn dying_aura_owner_changes_next_hit() {
    let mut s = State::default();
    s.x[0] = 2;
    s.x[1] = 22;
    s.x[SLIME] = 1;
    let (_, v) = toss(s, sample().cards[0], 110, false);
    assert!(v.iter().any(|(s, _)| s.x[1] == 16 && s.x[SLIME] == 0));
}

#[test]
fn strength_is_per_attacker_and_not_a_new_intent() {
    let mut s = State::default();
    s.x[0] = 30;
    s.x[1] = 30;
    s.x[FOE_STR] = 1;
    assert_eq!(intent_damage(125, s, 0), (15, 1));
    assert_eq!(intent_damage(18, s, 0), (0, 0));
    s.x[PH] = 2;
    assert_eq!(intent_damage(108, s, 0), (6, 3));
    s.x[WEAK] = 1;
    assert_eq!(intent_damage(108, s, 0), (4, 3));
    assert_eq!(intent_damage(7, s, 1), (7, 1));
}
#[test]
fn unlisted_pair_and_fourth_target_roundtrip() {
    let g = sample();
    let mut s = State::default();
    s.x[0] = 32;
    s.x[57] = 35;
    s.x[BUCKLE] = 1;
    bind_potions(&mut s, 25, 2).unwrap();
    let mut buf = [0; 96];
    let n = legal(&g, s, &mut buf);
    assert_eq!(&buf[..n], &[84, 92, 83, 94, 97, 91, 0]);
    let mut alt = [0; 96];
    let m = auditor_menu(&g, s, &mut alt);
    alt[..m].sort();
    buf[..n].sort();
    assert_eq!(&buf[..n], &alt[..m]);
    let t = play(&g, s, 97).state;
    assert_eq!(
        (t.x[57], t.x[POT], t.x[SECOND_POTION], t.x[DEX]),
        (15, 25, 0, 0)
    );
    let v = play(&g, t, 84).state;
    assert_eq!((v.x[WEAK], v.x[DEX]), (3, 2));
    assert_eq!(play(&g, s, 83).state.x[POT], 2);
    assert_eq!(play(&g, s, 91).state.x[POT], 25);
    assert_ne!(s, t);
}
#[test]
fn only_primitive_items_can_share_the_two_lanes() {
    let mut s = State::default();
    for k in [0, 12, 13, 20, 22, 23, 27, 255] {
        assert_eq!(bind_potions(&mut s, 2, k), Err(Fault::Unsupported));
        assert_eq!(s, State::default());
    }
    bind_potions(&mut s, 6, 6).unwrap();
    let t = play(&sample(), s, 87).state;
    assert_eq!(t, play(&sample(), s, 82).state);
    assert_eq!(t.x[DEX], 2);
    assert_eq!(t.x[POT], 6);
}
