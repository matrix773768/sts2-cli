use super::*;
fn state() -> State {
    let mut s = State::default();
    s.x[0] = 90;
    s.x[E] = 3;
    s
}
#[test]
fn smog_on_queued_skills_skips_play_but_routes_the_card() {
    let mut g = Game {
        enemy: 111,
        n: 2,
        ..Game::default()
    };
    g.cards[0] = Card {
        kind: 1,
        up: 0,
        energy: 1,
        hit: 0,
        block: 5,
        target: 0,
    };
    g.cards[1] = Card {
        kind: 0,
        up: 0,
        energy: 1,
        hit: 6,
        block: 0,
        target: 1,
    };
    let mut s = state();
    s.x[PH] = 1;
    for physical in [false, true] {
        for locked_in in [0, 1] {
            s.x[GATE] = locked_in;
            let (d, r) = cascade_play(&g, s, &[0, 0, 1], TYPES, physical);
            assert_eq!(d, 1);
            assert_eq!(r.len(), 1);
            let z = r[0].0;
            assert_eq!(
                (z.x[D], z.x[0], z.x[GATE], z.x[E]),
                (5 * (1 - locked_in), 84, 1, 3)
            );
            assert_eq!((count(z.r, 0), count(z.r, 1)), (2, 1));
            let mut a = s;
            add(&mut a.b, 0);
            let (d, q) = forced(&g, a, 0, 1, 0, physical);
            assert_eq!(d, 1);
            let y = q[0].0;
            assert_eq!(
                (y.x[D], count(y.r, 0), count(y.r, 1), y.x[USED]),
                (5 * (1 - locked_in), 0, 1, 1)
            );
        }
    }
    g.enemy = 101;
    let (_, r) = cascade_play(&g, s, &[0, 0], TYPES, false);
    assert_eq!(r[0].0.x[D], 10);
}
#[test]
fn health_crosses_both_thresholds_and_recovers() {
    let mut s = state();
    s.x[LIFE] = 41;
    s.x[MAX_LIFE] = 80;
    s.x[SKULL] = 1;
    s.x[POT] = 36;
    s.x[SECOND_POTION] = 23;
    assert_eq!(pay(&mut s.x, 2), 2);
    assert_eq!(s.x[STR], 3);
    let g = Game {
        enemy: 101,
        ..Game::default()
    };
    s = play(&g, s, 82).state;
    assert_eq!((s.x[LIFE], s.x[STR], s.x[POT]), (55, 0, 23));
    assert_eq!(pay(&mut s.x, 70), 55);
    assert_eq!((s.x[LIFE], s.x[STR], s.x[POT]), (24, 3, 0));
    assert_eq!(pay(&mut s.x, 27), 24 + LOSS_PENALTY);
    assert!(defeated(&s.x));
}
#[test]
fn reserve_block_and_potion_slot_are_distinct() {
    let g = Game {
        enemy: 101,
        ..Game::default()
    };
    let mut s = state();
    s.x[D] = 110;
    s.x[TRINKET] = 1;
    bind_potions(&mut s, 30, 35).unwrap();
    let mut v = play(&g, s, 87).state;
    assert_eq!(armor(&v.x), 330);
    assert_eq!(v.x[STR], 3);
    v = play(&g, v, 82).state;
    assert_eq!(v.x[STR], 11);
    let m = end_turn(&g, v);
    assert_eq!(m.state.x[STR], 0);
    assert_eq!(m.cost, 0);
    let discard = play(&g, s, 91);
    assert_eq!(discard.state.x[STR], 0)
}
#[test]
fn ordered_prefix_and_deal_agree() {
    let mut g = Game {
        enemy: 100,
        n: 5,
        ..Game::default()
    };
    g.cards[0].hit = 6;
    g.cards[1].hit = 3;
    g.cards[4].hit = 7;
    let mut n = 0;
    for i in 0..4 {
        for j in 0..=2 {
            for k in 0..=2 {
                for hand in [0, 7, 9] {
                    for top in [0, 1, 3] {
                        let mut s = state();
                        s.b = one(0) * i + one(1) * j + one(2) * k;
                        s.h = one(3) * hand;
                        s.r = one(1) * 2 + one(2) + one(3);
                        if top > 0 {
                            s.x[TOP] = top;
                            s.b += one(top as usize - 1)
                        }
                        let (den, a) = chain_draw(&g, s, 4, true);
                        for audit in [false, true] {
                            let (d, b) = prefix_run(&g, s, 4, audit);
                            assert_eq!(a.len(), b.len());
                            for (row, w) in &a {
                                let v = b.iter().find(|r| r.0 == *row).unwrap().1;
                                assert_eq!(w * d, v * den);
                            }
                        }
                        n += 1
                    }
                }
            }
        }
    }
    assert_eq!(n, 324);
}
#[test]
fn two_start_costs_survive_first_reaction() {
    let mut s = state();
    s.x[0] = 5;
    s.x[MANTLE] = 7;
    s.x[CONSEQUENCE] = 1;
    s.x[BURN] = 1;
    s.x[INFERNO] = 9;
    let g = Game {
        enemy: 103,
        ..Game::default()
    };
    let m = end_turn(&g, s);
    assert!(m.state.won());
    assert_eq!(m.cost, 2);
}
#[test]
fn companion_splits_one_hit_and_leaves_player_block() {
    let g = Game {
        enemy: 101,
        ..Game::default()
    };
    let mut s = state();
    s.x[WUPPY] = 17;
    s.x[D] = 9;
    s.x[HOLD_BLOCK] = 1;
    s.x[INJURIES] = 1;
    let m = end_turn(&g, s);
    assert_eq!(
        (
            m.cost,
            m.state.x[WUPPY],
            armor(&m.state.x),
            m.state.x[INJURIES]
        ),
        (0, 4, 9, 1)
    );
    s.x[WUPPY] = 3;
    let n = end_turn(&g, s);
    assert_eq!(
        (
            n.cost,
            n.state.x[WUPPY],
            armor(&n.state.x),
            n.state.x[INJURIES]
        ),
        (1, 0, 0, 2)
    );
    let mut t = state();
    t.x[PH] = 1;
    t.x[WUPPY] = 3;
    t.x[D] = 1;
    t.x[INJURIES] = 1;
    let y = end_turn(
        &Game {
            enemy: 102,
            ..Game::default()
        },
        t,
    );
    assert_eq!((y.cost, y.state.x[INJURIES]), (4, 3));
}
#[test]
fn residual_energy_and_opening_clocks() {
    let mut s = state();
    s.x[CANDLE] = 1;
    s.x[CHANDELIER] = 2;
    s.x[WHEEL] = 2;
    s.x[ICE] = 1;
    s.x[WAR] = 1;
    s.x[E] = 2;
    s.x[WATCH] = 4;
    let g = Game {
        enemy: 101,
        ..Game::default()
    };
    let m = end_turn(&g, s);
    assert_eq!((m.state.x[E], m.draw, armor(&m.state.x)), (8, 8, 0));
    s = m.state;
    s.x[E] = 0;
    s.x[WAR] = 2;
    s.x[WATCH] = 5;
    let z = end_turn(&g, s);
    assert_eq!((z.state.x[E], z.draw, armor(&z.state.x)), (6, 5, 18));
}
#[test]
fn injury_persists_and_attack_counters_reset() {
    let mut g = Game {
        enemy: 101,
        n: 2,
        ..Game::default()
    };
    g.cards[0] = Card {
        kind: 0,
        energy: 1,
        hit: 6,
        target: 1,
        ..Card::default()
    };
    g.cards[1] = Card {
        kind: INJURY,
        ..Card::default()
    };
    let mut s = state();
    s.h = 3 + one(1);
    s.x[NUNCHAKU] = 8;
    s.x[SHURIKEN] = 1;
    s.x[KUNAI] = 1;
    s.x[KUSA] = 1;
    let mut items = [0; 96];
    assert_eq!(legal(&g, s, &mut items), 2);
    assert!(!simple2(&g, &s));
    for _ in 0..3 {
        s = play(&g, s, 1).state
    }
    assert_eq!((s.x[E], s.x[STR], s.x[DEX], s.x[0]), (1, 1, 1, 66));
    assert_eq!(s.h, one(1));
    assert_eq!(legal(&g, s, &mut items), 1);
    let m = end_turn(&g, s);
    assert_eq!(m.state.r, s.h + 3);
    assert_eq!(m.state.x[SHURIKEN], 1);
}

#[test]
fn shield_target_and_damage_are_joint() {
    let g = Game {
        enemy: 105,
        ..Game::default()
    };
    let mut s = state();
    s.x[..3].copy_from_slice(&[6, 6, 6]);
    s.x[PH] = 1;
    s.x[PARRY] = 1;
    s.x[D] = 10;
    // The intents are 4x3, 0 and 8. Removing one attacker gives
    // 0, 10 or 2 loss. No player actions are legal between the two.
    for physical in [true, false] {
        let (d, rows) = branches(&g, end_turn(&g, s), physical);
        assert_eq!((d, rows.len()), (3, 3));
        for (v, n) in rows {
            assert_eq!(n, 1);
            let k = v.x[..3].iter().position(|&hp| hp == 0).unwrap();
            let cost = [0, 10, 2][k];
            assert_eq!(v.x[REFLECTED], cost);
            if cost != 0 {
                let mut list = [0; 96];
                assert_eq!(legal(&g, v, &mut list), 1);
                assert_eq!(list[0], 0);
                let bill = play(&g, v, 0);
                assert_eq!(bill.cost, cost);
                assert_eq!(bill.state.x[REFLECTED], 0)
            }
        }
    }
    s.x[D] = 9;
    let m = end_turn(&g, s);
    assert_eq!(m.cost, 11);
    assert_eq!(&m.state.x[..3], &[6, 6, 6]);
}

#[test]
fn attack_source_is_outside_the_kusa_target_set() {
    let mut g = Game {
        enemy: 104,
        n: 1,
        ..Game::default()
    };
    g.cards[0] = Card {
        hit: 6,
        energy: 1,
        target: 1,
        ..Card::default()
    };
    let mut s = state();
    s.x[..3].copy_from_slice(&[6, 5, 9]);
    s.x[KUSA] = 3;
    s.h = 1;
    let (d, v) = branches(&g, play(&g, s, 1), false);
    assert_eq!((d, v.len()), (2, 2));
    for (y, n) in v {
        assert_eq!(n, 1);
        assert!([&[0, 0, 9][..], &[0, 5, 3][..]].contains(&&y.x[..3]));
        assert_eq!(y.x[KUSA_WAIT], 0);
    }
}

#[test]
fn card_multipliers_precede_frail_rounding() {
    let mut s = state();
    s.x[ATTEMPT] = 1;
    s.x[DOUBLE_FIRST] = 1;
    grant_scaled(&mut s, 5, true, 1, true);
    assert_eq!(armor(&s.x), 7);
    grant_scaled(&mut s, 5, true, 1, true);
    assert_eq!(armor(&s.x), 10);
}

#[test]
fn thorns_end_of_turn_actor_order_and_theft() {
    let mut g = Game {
        enemy: 111,
        ..Game::default()
    };
    let mut s = state();
    s.x[0] = 3;
    s.x[1] = 2;
    s.x[PH] = 2;
    s.x[THORNS] = 3;
    let m = play(&g, s, 0);
    assert!(m.state.won());
    assert_eq!(m.cost, 18);
    g.enemy = 113;
    for health in [3, 4, 7] {
        let mut a = state();
        a.x[0] = health;
        a.x[PH] = 1;
        a.x[WALLET] = 45;
        a.x[TAKEN] = 20;
        a.x[THORNS] = 3;
        let m = play(&g, a, 0);
        assert_eq!(m.cost, if health == 3 { 7 } else { 14 });
        assert_eq!(m.state.x[PW], 2);
        assert_eq!(m.state.x[WALLET], if health == 7 { 25 } else { 45 });
        assert_eq!(m.state.x[TAKEN], if health == 7 { 40 } else { 20 });
        assert_eq!(m.state.x[FORK] == SURPRISE, health <= 6);
        assert!(!m.state.won());
    }
}
