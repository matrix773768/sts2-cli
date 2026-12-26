use crate::*;
// returning control. Death ends a branch, including midway through an attack.
pub const FORK: usize = 52;
pub(crate) const SURPRISE: u8 = 44;
pub(crate) const NEST: usize = 28;
pub(crate) const TAKEN: usize = 29;
pub(crate) const WALLET: usize = 30;
// Both spawns use the same pre-spawn set of live HP exclusions (empty).
// The newly spawned carrier does not remove a value from the second roll.
pub(crate) fn surprise(g: &Game, mut m: Move, reverse: bool) -> (u64, Mass) {
    m.state.x[FORK] = 0;
    m.draw = m.state.x[NEST];
    m.state.x[NEST] = 0;
    m.state.x[PH] = 3;
    m.state.x[BOOST] = 0;
    let (d, rows) = branches(g, m, reverse);
    let mut all = Vec::with_capacity(rows.len() * 25);
    for (s, n) in rows {
        for j in 0..25 {
            let mut t = s;
            t.x[1] = 11 + if reverse { 4 - j % 5 } else { j / 5 };
            t.x[2] = 14 + if reverse { 4 - j / 5 } else { j % 5 };
            all.push((t, n))
        }
    }
    (d * 25, all)
}
pub(crate) const HAVOC: u8 = 40;
pub(crate) const CINDER: u8 = 42;
pub(crate) const SWORD: u8 = 43;
pub type Mass = Vec<(State, u64)>;
pub(crate) fn merge(out: &mut Mass, s: State, w: u64) {
    if let Some(x) = out.iter_mut().find(|z| z.0 == s) {
        x.1 += w
    } else {
        out.push((s, w))
    }
}
pub(crate) fn gcd64(mut a: u64, mut b: u64) -> u64 {
    while b > 0 {
        (a, b) = (b, a % b)
    }
    a
}
pub(crate) fn conditional(parts: Vec<(u64, u64, Mass)>) -> (u64, Mass) {
    let common = parts.iter().fold(1, |d, (_, r, _)| d / gcd64(d, *r) * r);
    let mut sum = 0;
    let mut v = vec![];
    for (w, d, row) in parts {
        sum += w;
        for (s, n) in row {
            merge(&mut v, s, n * w * (common / d))
        }
    }
    assert!(sum > 0);
    (common * sum, v)
}
pub(crate) fn items(b: Bag, physical: bool) -> Vec<(usize, u64)> {
    let mut v = Vec::new();
    for j in 0..TYPES {
        if count(b, j) == 0 {
            continue;
        }
        if physical {
            for _ in 0..count(b, j) {
                v.push((j, 1))
            }
        } else {
            v.push((j, count(b, j) as u64))
        }
    }
    if physical {
        v.reverse()
    }
    v
}
pub(crate) fn forced(
    g: &Game,
    mut s: State,
    k: usize,
    hand: usize,
    target: u8,
    verify: bool,
) -> (u64, Mass) {
    // One copy of Havoc. Legal pool excludes another automatic effect,
    // loss of HP, counterattacks, permanent powers, and pending choices.
    let c = g.cards[k];
    assert!(matches!(
        c.kind,
        0..=3 | 4 | 5 | 6 | 7 | 11 | 12 | 13 | 23 | 26 | 27 | 29 | 38 | 39 | 41 | 47
    ));
    take(&mut s.b, k);
    if s.x[TOP] != 0 {
        assert_eq!(s.x[TOP] as usize, k + 1);
        pop_top(&mut s)
    }
    let mut z = if ethereal(c) {
        Move::new(s)
    } else {
        assert_eq!(s.x[CHEAP], 0);
        add(&mut s.h, k);
        s.x[CHEAP] = k as u8 + 1;
        let mut a = play(g, s, 88 + target);
        assert!(a.cost == 0 && a.state.x[CHOICE] == 0 && a.state.x[FORK] == 0);
        if !a.state.won() && a.draw == 0 && !matches!(c.kind, 29 | 41) {
            take(&mut a.state.r, k)
        }
        a
    };
    z.state.x[USED] = 1;
    z.after = TYPES;
    let (den, mut v) = branches(g, z, verify);
    for (b, _) in &mut v {
        add(&mut b.r, hand)
    }
    (den, v)
}
pub(crate) fn special(g: &Game, m: Move, verify: bool) -> (u64, Mass) {
    let mut s = m.state;
    let id = s.x[FORK];
    s.x[FORK] = 0;
    let k = m.after;
    let (d, v) = match id {
        CASCADE => collect_chain(g, s, &mut vec![], k, verify),
        TRUE_GRIT => random_grit(g, s, k, verify),
        PILLAGE_FORK => chain_draw(g, s, k, verify),
        THRASH_FORK => random_fold(g, s, k, verify),
        BROOD => spawn_mass(g, m, verify),
        SURPRISE => surprise(g, m, verify),
        ON_KILL => on_kill(g, s, k, verify),
        TWO_BURNS => dual_exhaust(s, k, verify),
        POST_PLAY => post_play(g, s, verify),
        HAVOC => {
            if s.b == 0 {
                s.b = s.r;
                s.r = 0
            }
            if s.b == 0 {
                add(&mut s.r, k);
                (1, vec![(s, 1)])
            } else {
                assert!(s.x[2] == 0 && s.x[57] == 0);
                let input = if s.x[TOP] > 0 {
                    one(s.x[TOP] as usize - 1)
                } else {
                    s.b
                };
                let mut parts = vec![];
                for (j, w) in items(input, verify) {
                    let targets = if g.cards[j].target == 1 {
                        (0..2u8).filter(|&t| s.x[t as usize] > 0).collect()
                    } else {
                        vec![0]
                    };
                    let branches = targets
                        .into_iter()
                        .map(|t| {
                            let (d, r) = forced(g, s, j, k, t, verify);
                            (1, d, r)
                        })
                        .collect();
                    let (den, row) = conditional(branches);
                    parts.push((w, den, row))
                }
                conditional(parts)
            }
        }
        CINDER => {
            assert_eq!(s.x[CHEAP], 0);
            let mut rows = vec![];
            add(&mut s.r, k);
            s.x[USED] = 1;
            if s.x[ASH] > 0 {
                s.x[ASH] += 1
            }
            for (j, w) in items(s.h, verify) {
                let mut y = s;
                take(&mut y.h, j);
                merge(&mut rows, y, w)
            }
            (size(s.h) as u64, rows)
        }
        SWORD => {
            add(&mut s.r, k);

            let mut c = g.cards[k];
            if s.x[PRE_SWORD] != 0 {
                c.up = s.x[PRE_SWORD] - 1
            }
            s.x[PRE_SWORD] = 0;
            toss(s, c, g.enemy, verify)
        }
        _ => unreachable!(),
    };
    assert!(d > 0 && v.iter().map(|x| x.1).sum::<u64>() == d);
    (d, v)
}
