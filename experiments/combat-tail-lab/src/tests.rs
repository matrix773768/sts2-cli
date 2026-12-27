use super::*;
fn game() -> (Game, Move) {
    let mut g = Game {
        enemy: 103,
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
        kind: 130,
        ..Default::default()
    };
    let mut s = State::default();
    s.x[0] = 4;
    s.x[12] = 1;
    s.x[18] = 3;
    s.b = 2 * one(0) + 3 * one(1) + 5 * one(2);
    (
        g,
        Move {
            state: s,
            turn: true,
            draw: 5,
            after: TYPES,
            intents: 0,
            cost: 0,
        },
    )
}
#[test]
fn finite_hypergeometric_and_defense() {
    let (g, m) = game();
    let q = partition(&g, m, 2, 0);
    assert_eq!(q.den, 252);
    assert!(q.rows.is_empty());
    assert_eq!(
        q.rules
            .iter()
            .filter(|r| r.next.is_empty())
            .map(|r| r.count)
            .sum::<u64>(),
        196
    );
    // All 56 misses are covered by a guaranteed Strike on turn two.
    // This policy commits to at most one optional Defend on a miss.
    assert_eq!(
        q.rules
            .iter()
            .map(|r| r.count * u64::from(r.base) - r.refunds)
            .sum::<u64>(),
        8 + 55 * 3
    );
    for r in &q.rules {
        let a = cover::reveal(&g, m, r);
        let (_, b) = branches(&g, m, true);
        assert_eq!(a.iter().map(|z| z.1).sum::<u64>(), r.count);
        assert!(a.iter().all(|z| b.contains(z)));
        for (y, _) in a {
            let (z, c) = advance(&g, y, &r.path(&y), true);
            assert!(c <= u64::from(r.base));
            if !z.state.won() {
                for (next, _) in branches(&g, z, true).1 {
                    assert!(advance(&g, next, &r.next, true).0.state.won());
                }
            }
        }
    }
}
#[test]
fn rare_outcome_can_receive_more_than_two() {
    let (g, mut m) = game();
    m.state.b = 3 * one(0) + 2 * one(1) + 5 * one(2);
    let q = partition(&g, m, 1, 0);
    assert_eq!(q.rows.iter().map(|z| z.1).sum::<u64>(), 21);
    assert_eq!(funds::remaining(&q, HP / 2), 4 * HP);
}
#[test]
fn refuses_bad_shortcuts() {
    let (g, mut m) = game();
    m.state.x[23] = 1;
    assert!(partition(&g, m, 2, 0).rules.is_empty());
    m.state.x[23] = 0;
    m.state.x[349] = 1;
    assert!(partition(&g, m, 2, 0).rules.is_empty());
    m.state.x[349] = 0;
    m.state.x[0] = 80;
    assert!(partition(&g, m, 2, 0).rules.is_empty());
    m.state.x[0] = 4;
    m.state.b = one(0) + 3 * one(1) + 10 * one(2);
    let q = partition(&g, m, 2, 0);
    assert!(q.rules.iter().all(|r| r.next.is_empty()));
    assert!(!q.rows.is_empty())
}
#[test]
fn no_loss_of_mass_across_shuffle() {
    let (g, mut m) = game();
    m.state.b = one(1);
    m.state.r = one(0) + 3 * one(1) + 4 * one(2);
    let q = partition(&g, m, 3, HP / 2);
    let (d, real) = branches(&g, m, true);
    assert_eq!(q.den, d);
    let mut recovered = q.rows;
    for r in &q.rules {
        recovered.extend(cover::reveal(&g, m, r))
    }
    assert_eq!(real.len(), recovered.len());
    assert!(real.iter().all(|z| recovered.contains(z)))
}
#[test]
#[should_panic]
fn overspending_is_rejected() {
    let (g, m) = game();
    let q = partition(&g, m, 2, 0);
    funds::remaining(&q, 0);
}
#[test]
fn independent_partition_detects_omissions_and_wrong_weights() {
    let (g, m) = game();
    let mut s = m.state;
    s.x[12] = 0;
    let mut p = Plan::new(&g, 128, 2, 2);
    let id = p.extend(s, vec![0], 2, 0, 0).unwrap();
    let n = &p.arena[id];
    assert_eq!(symbol::verify(&p, n, id), (173, 448));
    let mut x = n.clone();
    std::rc::Rc::make_mut(&mut x.rules).pop();
    assert!(std::panic::catch_unwind(|| symbol::verify(&p, &x, id)).is_err());
    let mut x = n.clone();
    std::rc::Rc::make_mut(&mut x.rules)[0].count += 1;
    assert!(std::panic::catch_unwind(|| symbol::verify(&p, &x, id)).is_err());
    let mut x = n.clone();
    let b = std::rc::Rc::make_mut(&mut x.rules)
        .iter_mut()
        .find(|r| r.extra != 0)
        .unwrap();
    b.refunds += 1;
    assert!(std::panic::catch_unwind(|| symbol::verify(&p, &x, id)).is_err());
}
