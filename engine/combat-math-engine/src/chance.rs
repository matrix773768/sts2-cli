use crate::*;
// returning control. Death ends a branch, including midway through an attack.
pub const FORK: usize = 52;
pub(crate) const SURPRISE: u8 = 44;
pub(crate) const SPAWN_THEN: usize = 285;
pub(crate) const NEST: usize = 28;
pub(crate) const TAKEN: usize = 29;
pub(crate) const WALLET: usize = 30;
// Both spawns use the same pre-spawn set of live HP exclusions (empty).
// The newly spawned carrier does not remove a value from the second roll.
pub(crate) fn surprise_pair(s: &mut State, k: u8) {
    s.x[PH] = 3;
    s.x[BOOST] = 0;
    s.x[1] = 11 + k / 5;
    s.x[2] = 14 + k % 5;
}
pub(crate) fn surprise(g: &Game, mut m: Move, reverse: bool) -> (u64, Mass) {
    m.state.x[FORK] = core::mem::take(&mut m.state.x[SPAWN_THEN]);
    m.draw = m.state.x[NEST];
    m.state.x[NEST] = 0;
    m.state.x[PH] = 3;
    m.state.x[BOOST] = 0;
    let (d, rows) = branches(g, m, reverse);
    let mut all = Vec::with_capacity(rows.len() * 25);
    for (s, n) in rows {
        for j in 0..25 {
            let mut t = s;
            surprise_pair(&mut t, if reverse { 24 - j } else { j });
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
pub(crate) const FORCED_EXHAUST: usize = 232;
pub(crate) fn forced(
    g: &Game,
    mut s: State,
    k: usize,
    hand: usize,
    target: u8,
    verify: bool,
) -> (u64, Mass) {
    // The caller has already made the random card and target public.
    // Keep the source outside the reshuffle until the play finishes.
    let c = g.cards[k];
    assert!(can_collect(c));
    take(&mut s.b, k);
    if s.x[TOP] != 0 {
        assert_eq!(s.x[TOP] as usize, k + 1);
        pop_top(&mut s)
    }
    let z = if unplayable(c) || smogged(g, &s, c) {
        let mut m = Move::new(s);
        m.state.x[USED] = 1;
        let extra = exhaust_draw(&mut m.state);
        if m.state.x[NO_DRAW] == 0 {
            m.draw = extra
        }
        m
    } else {
        assert_eq!(s.x[CHEAP], 0);
        add(&mut s.h, k);
        s.x[CHEAP] = k as u8 + 1;
        s.x[FORCED_EXHAUST] = 1;
        let mut a = play(g, s, if target == 3 { 93 } else { 88 + target });
        if !matches!(a.state.x[FORK], CINDER | SWORD) {
            a.state.x[FORCED_EXHAUST] = 0;
        }
        assert!(matches!(a.state.x[CHOICE], 0 | 9));
        a
    };
    let (den, mut v) = branches(g, z, verify);
    for (b, _) in &mut v {
        if b.x[CHOICE] != 0 {
            suspend_chain(b, hand, &[])
        } else {
            add(&mut b.r, hand)
        }
        if b.x[FORCED_EXHAUST] != 0 {
            b.x[FORCED_EXHAUST] = 0;
            take(&mut b.r, k);
            b.x[USED] = 1;
            assert_eq!(exhaust_draw(b), 0);
        }
        b.x[REFLECTED] += z.cost;
    }
    (den, v)
}
pub(crate) fn special(g: &Game, m: Move, verify: bool) -> (u64, Mass) {
    let mut s = m.state;
    let id = s.x[FORK];
    s.x[FORK] = 0;
    let k = m.after;
    let (d, v) = match id {
        SEEKER => seek_law(s, verify),
        REJOIN => rejoin(g, s, verify),
        ZAP_END | ZAP_NOW => lightning_law(g, m, verify),
        SHIELD_FORK => shield_branches(g, s, verify),
        ROLL_GROUP => roll_swarm(s, verify),
        CASCADE => collect_chain(g, s, &mut vec![], k, verify),
        TRUE_GRIT => random_grit(g, s, k, verify),
        PILLAGE_FORK => prefix_run(g, s, k, verify),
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
                let input = if s.x[TOP] > 0 {
                    one(s.x[TOP] as usize - 1)
                } else {
                    s.b
                };
                let mut parts = vec![];
                for (j, w) in items(input, verify) {
                    let targets = if g.cards[j].target == 1 {
                        (0..4u8).filter(|&t| s.x[loc(HP, t as usize)] > 0).collect()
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
        CINDER => random_grit(g, s, k, verify),
        SWORD => {
            let repeat = core::mem::take(&mut s.x[AGAIN]);
            if s.x[HORN] != 0 && repeat == 0 {
                return horn_volley(g, s, k, verify);
            }
            if repeat == 0 {
                add(&mut s.r, k)
            }

            let mut c = g.cards[k];
            if s.x[PRE_SWORD] != 0 {
                c.up = s.x[PRE_SWORD] - 1
            }
            s.x[PRE_SWORD] = 0;
            let law = toss(s, c, g.enemy, verify);
            if repeat == 0 {
                law
            } else {
                let mut parts = vec![];
                for (mut t, w) in law.1 {
                    if t.won() {
                        parts.push((w, 1, vec![(t, 1)]));
                        continue;
                    }
                    t.x[E] += price(c, t, k);
                    add(&mut t.h, k);
                    let next = copies(g, t, 1 + k as u8 * 4, k, repeat);
                    assert_eq!(next.cost, 0);
                    let (d, v) = branches(g, next, verify);
                    parts.push((w, d, v));
                }
                conditional(parts)
            }
        }
        _ => unreachable!(),
    };
    assert!(d > 0 && v.iter().map(|x| x.1).sum::<u64>() == d);
    (d, v)
}
