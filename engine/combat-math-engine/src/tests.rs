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
fn generator() -> (Game, State) {
    let mut g = Game::default();
    g.enemy = 7;
    g.n = 1;
    g.cards[0] = Card {
        kind: BLADE,
        energy: 1,
        ..Card::default()
    };
    let mut s = State {
        h: one(0),
        ..State::default()
    };
    s.x[HP] = 70;
    s.x[1] = 70;
    s.x[E] = 3;
    s.x[ASH] = 1;
    s.x[INJURIES] = 1;
    s.x[WOUNDED] = 1;
    s.x[STOMP] = 1;
    (g, s)
}
#[test]
fn support_is_bijective_and_skip_is_not_a_purchase() {
    let (g, mut s) = generator();
    s.x[POT] = ATTACK_POTION;
    let m = play(&g, s, 82);
    assert_eq!(generation_mass(&m), Some(32736));
    for i in 0..MENU_COUNT {
        let ids = offer_at(i).unwrap();
        assert_eq!(offer_rank(ids).unwrap(), i);
        assert_ne!(ids[0], ids[1]);
        let v = reveal_generation(&g, m, i).unwrap();
        assert_eq!(v.h, s.h);
        assert_eq!(v.x[POT], 0);
        assert_eq!(v.x[CHOICE], OFFER_CHOICE);
        assert_eq!(choose_offer(&g, v, 101).unwrap().state.h, s.h);
        let q = choose_offer(&g, v, 99).unwrap().state;
        assert_eq!(q.x[136], ids[1]);
        assert_eq!(q.h, s.h + one(1));
    }
    assert_eq!(offer_rank([1, 2, 1]), Err(Fault::Illegal));
    assert_eq!(offer_rank([1, 2, 34]), Err(Fault::Illegal));
    assert_eq!(reveal_generation(&g, m, MENU_COUNT), Err(Fault::Illegal));
    let a = reveal_generation(&g, m, 0).unwrap();
    let b = reveal_generation(&g, m, 1).unwrap();
    assert_ne!(a, b);
    assert_eq!(play(&g, a, 98), play(&g, b, 98));
    assert_ne!(play(&g, a, 100), play(&g, b, 100));
    assert_eq!(choose_offer(&g, a, 102), Err(Fault::Illegal));
    assert_eq!(s.x[POT], ATTACK_POTION);
}
#[test]
fn direct_is_not_a_menu_and_capacity_is_checked() {
    let (mut g, s) = generator();
    let m = play(&g, s, 1);
    assert_eq!(generation_mass(&m), Some(33));
    assert_eq!((m.state.x[E], m.state.x[ASH]), (2, 2));
    let (d, v) = branches(&g, m, false);
    assert_eq!(d, 33);
    for (i, (y, w)) in v.iter().enumerate() {
        assert_eq!(*w, 1);
        let child = generation_view(&g, y).unwrap().unwrap();
        assert_eq!(child.cards[1], ATTACKS[i]);
        assert_eq!(child.n, 2);
        assert_eq!(g.n, 1);
        assert_eq!(y.x[CHOICE], 0);
        let mut buf = [0; 96];
        let n = legal(&child, *y, &mut buf);
        assert!(n >= 2);
        assert_eq!(y.x[CHEAP], if ATTACKS[i].kind == WIND { 0 } else { 2 });
        for &a in &buf[..n] {
            let _ = play(&child, *y, a);
        }
    }
    g.n = 16;
    assert_eq!(generation_capacity(&g), Err(Fault::Limit));
    assert_eq!(reveal_generation(&g, m, 0), Err(Fault::Limit));
    g.n = 15;
    assert!(generation_capacity(&g).is_ok());
    g.razor = true;
    assert_eq!(generation_capacity(&g), Err(Fault::Unsupported));
}
#[test]
fn grants_expire_and_distinct_fees_share_no_action() {
    let (mut g, mut s) = generator();
    g.cards[1] = ATTACKS[2];
    g.n = 2;
    s.h += one(1);
    let m = play(&g, s, 1);
    let mut v = reveal_generation(&g, m, 2).unwrap();
    assert_eq!(count(v.h, 1), 2);
    v.x[E] = 3;
    let mut a = [0; 96];
    let n = legal(&g, v, &mut a);
    assert!(a[..n].contains(&88) && a[..n].contains(&5));
    let paid = play(&g, v, 5).state;
    let free = play(&g, v, 88).state;
    assert_eq!((paid.x[E], free.x[E]), (0, 3));
    assert_eq!((paid.x[CHEAP], free.x[CHEAP]), (2, 0));
    assert_ne!(free, paid);
    let t = play(&g, v, 0);
    assert_eq!(t.state.x[CHEAP], 0);
    for (s, _) in branches(&g, t, false).1 {
        assert_eq!(count(s.h, 1), 2);
        assert_eq!(s.x[CHEAP], 0)
    }
}
#[test]
fn overflow_and_recycle() {
    let (g, mut s) = generator();
    s.x[POT] = ATTACK_POTION;
    s.h = 10;
    let v = reveal_generation(&g, play(&g, s, 82), 0).unwrap();
    let y = choose_offer(&g, v, 98).unwrap().state;
    assert_eq!((y.r, size(y.h), y.x[CHEAP]), (one(1), 10, 0));
    let mut w = y;
    w.h = 9;
    w.r = 0;
    w.h += one(1);
    wake_redirect(&g, &mut w);
    assert_eq!(w.x[CHEAP], 2);
    let m = play(&g, s, 1);
    assert_eq!(
        reveal_generation(
            &g,
            Move {
                state: State {
                    x: {
                        let mut x = y.x;
                        x[FORK] = DIRECT_FORK;
                        x
                    },
                    ..y
                },
                ..m
            },
            0
        ),
        Err(Fault::Limit)
    );
    let fresh = reveal_generation(&g, m, 16).unwrap();
    let child = generation_view(&g, &fresh).unwrap().unwrap();
    let gone = play(&child, fresh, 88).state;
    assert_eq!(gone.x[ASH], 3);
    let clear = retire_exhausted(&g, gone).unwrap();
    assert_eq!(clear.x[136], 0);
    assert!(reveal_generation(&g, play(&g, clear, 1), 0).is_ok());
}
#[test]
fn redirect_same_name_is_distinct_until_redrawn() {
    let (mut g, mut s) = generator();
    g.n = 2;
    g.cards[1] = ATTACKS[2];
    s.h = one(0) * 9 + one(1);
    s.x[POT] = ATTACK_POTION;
    let y = reveal_generation(&g, play(&g, s, 82), 0).unwrap();
    let mut z = choose_offer(&g, y, 100).unwrap().state;
    assert_eq!(z.r, one(2));
    assert_eq!(z.x[CHEAP], 0);
    let view = generation_view(&g, &z).unwrap().unwrap();
    assert_eq!(view.n, 3);
    take(&mut z.h, 0);
    let mut m = Move::new(z);
    m.draw = 1;
    let a = branches(&view, m, false).1[0].0;
    assert_eq!(count(a.h, 1), 2);
    assert_eq!(count(a.h, 2), 0);
    assert_eq!(a.x[CHEAP], 2);
    let next = play(&view, z, 0).state;
    assert_eq!(count(next.r, 1), 2);
    assert_eq!(next.x[CHEAP], 0);
}
#[test]
fn local_zero_does_not_override_tangled() {
    let (g, mut s) = generator();
    s.x[TANGLED] = 1;
    let mut v = reveal_generation(&g, play(&g, s, 1), 2).unwrap();
    let view = generation_view(&g, &v).unwrap().unwrap();
    assert_eq!(play(&view, v, 88).state.x[E], 1);
    let mut moves = [0; 96];
    v.x[E] = 0;
    let n = legal(&view, v, &mut moves);
    assert_eq!(&moves[..n], &[0]);
    v.x[NEXT_FREE] = 1;
    assert!(legal(&view, v, &mut moves) > 1);
}
#[test]
fn power_law_and_recovery() {
    let g = sample();
    let mut s = State {
        h: 0,
        b: 0,
        r: 0,
        x: [0; KEYS],
    };
    s.x[0] = 40;
    s.x[POT] = POWER_POTION;
    let m = play(&g, s, 82);
    assert_eq!(generation_mass(&m), Some(4896));
    let mut weights = [0; 18];
    for i in 0..4896 {
        let ids = power_at(i).unwrap();
        assert_eq!(power_rank(ids), Ok(i));
        assert!(offer_rank(ids).is_err());
        let y = reveal_generation(&g, m, i).unwrap();
        assert_eq!(y.x[POT], 0);
        assert_eq!(y.h, 0);
        assert_eq!(y.x[CHOICE], 18);
        let mut menu = [0; 96];
        assert_eq!(legal(&g, y, &mut menu), 4);
        let skip = choose_offer(&g, y, 101).unwrap().state;
        assert_eq!(skip.x[EDGE], 0);
        assert_eq!(skip.h, 0);
        for j in 0..3 {
            let id = ids[j];
            weights[(id - 65) as usize] += 1;
            let pick = choose_offer(&g, y, 98 + j as u8).unwrap().state;
            let view = generation_view(&g, &pick).unwrap().unwrap();
            assert_eq!(pick.h, one(g.n));
            assert_eq!(pick.x[CHEAP], 1 + g.n as u8);
            assert_eq!(view.cards[g.n], POWERS[(id - 65) as usize]);
            assert_eq!(pick.x[EDGE], id);
        }
        assert_eq!(choose_offer(&g, y, 101).unwrap().state, skip);
    }
    assert_eq!(weights, [816; 18]);
    for ids in [[65, 65, 66], [64, 65, 66], [65, 66, 83]] {
        assert_eq!(power_rank(ids), Err(Fault::Illegal));
    }
    assert!(power_at(4896).is_err());
    assert!(choose_offer(&g, s, 98).is_err());
    let mut b = s;
    b.x[EDGE] = 65;
    assert_eq!(reveal_generation(&g, play(&g, b, 82), 0), Err(Fault::Limit));
    assert_eq!(core::mem::size_of::<State>(), 432)
}
#[test]
fn physical_grant_and_block_history() {
    let mut g = sample();
    g.cards[1] = POWERS[16];
    let mut s = State {
        h: one(1),
        b: 0,
        r: 0,
        x: [0; KEYS],
    };
    s.x[0] = 40;
    s.x[POT] = POWER_POTION;
    s.x[E] = 3;
    s.x[ATTEMPT] = 1;
    let m = play(&g, s, 82);
    let reveal = reveal_generation(&g, m, power_rank([81, 82, 65]).unwrap()).unwrap();
    let pick = choose_offer(&g, reveal, 98).unwrap().state;
    let mut paid = play(&g, pick, 5).state;
    assert_eq!((paid.x[E], paid.x[CHEAP], paid.x[DOUBLE_FIRST]), (1, 2, 1));
    card_gain(&mut paid, 5, 1);
    grant_block(&mut paid, 4, false, 1);
    let mut both = play(&g, paid, 88).state;
    assert_eq!(both.x[DOUBLE_FIRST], 2);
    assert_eq!(both.x[EDGE], 0);
    card_gain(&mut both, 5, 1);
    card_gain(&mut both, 5, 1);
    assert_eq!(armor(&both.x), 29);
    let mut free = play(&g, pick, 88).state;
    assert_eq!(free.x[E], 3);
    assert_eq!(free.x[CHEAP], 0);
    card_gain(&mut free, 5, 2);
    assert_eq!(armor(&free.x), 20);
    let mut bank = both;
    bank.x[HOLD_BLOCK] = 1;
    grant_block(&mut bank, 200, false, 6);
    assert_eq!(armor(&bank.x), 999);
    start_guard(&mut bank.x, 12);
    assert_eq!(armor(&bank.x), 987);
}
#[test]
fn suspended_block_retort_and_event_keys() {
    let g = sample();
    let mut s = State {
        h: 0,
        b: 0,
        r: 0,
        x: [0; KEYS],
    };
    s.x[0] = 6;
    s.x[1] = 10;
    s.x[BLOCK_HIT] = 6;
    s.x[POT] = 3;
    let m = play(&g, s, 82);
    assert_eq!(m.state.x[POT], 0);
    let (d, r) = branches(&g, m, false);
    assert_eq!(d, 2);
    assert_eq!(r.len(), 2);
    assert!(r
        .iter()
        .all(|(z, w)| z.x[D] == 12 && z.x[FORK] == 0 && *w == 1));
    assert_ne!(r[0].0, r[1].0);
    assert_eq!(branches(&g, m, false), (d, r));
    let mut alt = m;
    alt.state.x[165] += 1;
    assert_ne!(m, alt);
    alt = m;
    alt.state.x[EMBRACE] += 1;
    assert_ne!(m, alt);
    alt = m;
    alt.state.x[CHEAP] += 1;
    assert_ne!(m, alt);
    let mut z = s;
    z.x[1] = 0;
    z.x[PAIN] = 3;
    z.x[EMBRACE] = 1;
    grant_block(&mut z, 0, false, 1);
    assert_eq!(z, s_with_pain(s));
    assert_eq!(exhaust_draw(&mut z), 1);
    assert!(z.won());
    fn s_with_pain(mut s: State) -> State {
        s.x[1] = 0;
        s.x[PAIN] = 3;
        s.x[EMBRACE] = 1;
        s
    }
}
#[test]
fn late_installation_and_no_draw_cleanup() {
    let mut g = sample();
    g.cards[0] = Card {
        kind: 0,
        energy: 1,
        hit: 6,
        target: 1,
        ..Default::default()
    };
    g.cards[1] = POWERS[11];
    g.cards[2] = ATTACKS[18];
    g.strikes = 4;
    let mut s = State {
        h: one(0) * 3 + one(1) + one(2),
        b: 0,
        r: 0,
        x: [0; KEYS],
    };
    s.x[E] = 6;
    s.x[0] = 100;
    s.x[STRIKE_MASK] = 5;
    s.x[164] = 1;
    for a in [1, 5, 1, 1] {
        s = play(&g, s, a).state
    }
    assert_eq!(s.h, one(0) + one(2));
    assert_eq!(s.x[COPIED_STRIKES], 1);
    assert_eq!(play(&g, s, 9).state.x[0], 66);
    s.x[NO_DRAW] = 1;
    s.x[EMBRACE] = 1;
    assert_eq!(at_cleanup(&mut s), 0);
}
#[test]
fn fast_path_reentry_and_full_hand() {
    let mut g = sample();
    g.cards[0] = Card {
        kind: 0,
        energy: 1,
        hit: 6,
        target: 1,
        ..Default::default()
    };
    let mut s = State {
        h: one(0) * 10,
        b: 0,
        r: 0,
        x: [0; KEYS],
    };
    s.x[0] = 40;
    s.x[POT] = POWER_POTION;
    s.x[ATTEMPT] = 1;
    s.x[164] = 1;
    s.x[E] = 3;
    assert!(!simple2(&g, &s));
    let ticket = power_rank([81, 75, 76]).unwrap();
    let m = reveal_generation(&g, play(&g, s, 82), ticket).unwrap();
    let y = choose_offer(&g, m, 98).unwrap().state;
    assert_eq!(y.x[CHEAP], 0);
    assert_eq!(y.h, s.h);
    assert_eq!(y.r, one(3));
    let z = choose_offer(&g, m, 101).unwrap().state;
    assert!(simple2(&g, &z));
    same_move(hot(&g, z, 1), play(&g, z, 1));
    let mut x = z;
    x.x[EMBRACE] = 1;
    assert!(!simple2(&g, &x));
    let mut table = g;
    table.n = TYPES;
    assert_eq!(power_capacity(&table), Err(Fault::Limit));
}
