use crate::*;
// Conditional dealing. Grouped solver enumerates vectors using binomials;
// verifier enumerates the distinct physical subsets independently.
#[derive(Debug)]
pub(crate) struct Deal {
    den: u64,
    rows: Vec<(Bag, Bag, Bag, u64)>,
}
pub(crate) fn choose(n: u8, k: u8) -> u64 {
    assert!(n >= k);
    (1..=k.min(n - k)).fold(1, |v, r| v * (n - r + 1) as u64 / r as u64)
}
pub(crate) fn grouped(b: Bag, r: Bag, k: u8) -> Deal {
    let n = size(b);
    let (prefix, pool, k, discard) = if n >= k {
        (0, b, k, r)
    } else {
        (b, r, (k - n).min(size(r)), 0)
    };
    fn walk(ix: usize, p: Bag, k: u8, pick: Bag, w: u64, v: &mut Vec<(Bag, Bag, Bag, u64)>) {
        if k == 0 {
            v.push((pick, 0, 0, w));
            return;
        }
        if p == 0 {
            return;
        }
        let j = p.trailing_zeros() as usize / 8 + ix;
        let c = count(p, j - ix);
        let q = if j == 15 { 0 } else { p >> (8 * (j - ix + 1)) };
        for a in 0..=c.min(k) {
            walk(
                j + 1,
                q,
                k - a,
                pick + one(j) * a as u128,
                w * choose(c, a),
                v,
            )
        }
    }
    let den = choose(size(pool), k);
    let mut rows = vec![];
    walk(0, pool, k, 0, 1, &mut rows);
    for v in &mut rows {
        v.1 = pool - v.0;
        v.0 += prefix;
        v.2 = discard
    }
    assert_eq!(rows.iter().map(|x| x.3).sum::<u64>(), den);
    Deal { den, rows }
}
pub(crate) fn physical(b: Bag, r: Bag, k: u8) -> Deal {
    let expand = |x: Bag| {
        (0..TYPES)
            .flat_map(move |i| core::iter::repeat(i).take(count(x, i) as usize))
            .collect::<Vec<_>>()
    };
    let mut ids = expand(b);
    let mut h = 0;
    let mut left = k as usize;
    let mut trash = r;
    if left > ids.len() {
        left -= ids.len();
        for j in ids {
            add(&mut h, j)
        }
        ids = expand(r);
        left = left.min(ids.len());
        trash = 0
    }
    let mut bag = 0;
    for &j in &ids {
        add(&mut bag, j)
    }
    fn take_set(
        i: usize,
        k: usize,
        m: &[usize],
        h: Bag,
        b: Bag,
        sum: &mut alloc::collections::BTreeMap<(Bag, Bag), u64>,
    ) {
        if k == 0 {
            *sum.entry((h, b)).or_default() += 1;
            return;
        }
        for j in i..=m.len() - k {
            let piece = one(m[j]);
            take_set(j + 1, k - 1, m, h + piece, b - piece, sum);
        }
    }
    let mut counts = alloc::collections::BTreeMap::new();
    take_set(0, left, &ids, h, bag, &mut counts);
    Deal {
        den: counts.values().sum(),
        rows: counts
            .into_iter()
            .map(|((h, b), w)| (h, b, trash, w))
            .collect(),
    }
}
/// Draw through attacks up to a non-attack or hand capacity. An unordered
/// k-prefix A has weight product(binomial(n_i,a_i)) / binomial(N,k).
/// If we stop on type j, multiply by n_j/(N-k). We may move a whole
/// all-attack bag before shuffling. The source stays out until completion.
pub(crate) fn prefix_run(
    g: &Game,
    mut s: State,
    source: usize,
    physical_slots: bool,
) -> (u64, Mass) {
    let done = |mut y: State| {
        add(&mut y.r, source);
        (1, vec![(y, 1)])
    };
    if s.x[NO_DRAW] > 0 {
        return done(s);
    }
    while s.x[TOP] != 0 && size(s.h) < 10 {
        let j = s.x[TOP] as usize - 1;
        pop_top(&mut s);
        take(&mut s.b, j);
        add(&mut s.h, j);
        if g.cards[j].hit == 0 {
            return done(s);
        }
    }
    loop {
        let room = 10 - size(s.h);
        if room == 0 {
            return done(s);
        }
        if s.b == 0 {
            s.b = core::mem::take(&mut s.r)
        }
        if s.b == 0 {
            return done(s);
        }
        let n = size(s.b);
        let mut att = 0;
        for i in 0..g.n {
            if g.cards[i].hit != 0 {
                att += one(i) * count(s.b, i) as u128
            }
        }
        if att == s.b && n <= room {
            s.h += s.b;
            s.b = 0;
            continue;
        }
        let mut den = 1;
        let mut rows = vec![];
        for k in 0..=room.min(size(att)) {
            let capped = k == room;
            if !capped && s.b == att {
                continue;
            }
            let part = choose(n, k) * if capped { 1 } else { u64::from(n - k) };
            let common = den / gcd64(den, part) * part;
            if common != den {
                for (_, w) in &mut rows {
                    *w *= common / den;
                }
            }
            den = common;
            let sub = if physical_slots {
                physical(att, 0, k)
            } else {
                grouped(att, 0, k)
            };
            for (pick, _, _, mass) in sub.rows {
                let mut x = s;
                x.h += pick;
                x.b -= pick;
                add(&mut x.r, source);
                let base = mass * (den / part);
                if capped {
                    rows.push((x, base));
                    continue;
                }
                for (j, w) in items(s.b - att, false) {
                    let mut y = x;
                    take(&mut y.b, j);
                    add(&mut y.h, j);
                    rows.push((y, w * base))
                }
            }
        }
        assert_eq!(rows.iter().map(|r| r.1).sum::<u64>(), den);
        return (den, rows);
    }
}
// Uniform subset of up to three physical cards, neither drawn nor
// removed until selection. The adapter rejects distinct instances tied
// under the native sort, where display order could disclose future order.
pub(crate) fn seek_law(s: State, verify: bool) -> (u64, Mass) {
    let k = size(s.b).min(3);
    let deal = if verify {
        physical(s.b, 0, k)
    } else {
        grouped(s.b, 0, k)
    };
    let mut rows = vec![];
    for (picked, _, _, w) in deal.rows {
        let mut t = s;
        let mut i = SEEK_SLOTS;
        for j in 0..TYPES {
            for _ in 0..count(picked, j) {
                t.x[i] = j as u8 + 1;
                i += 1
            }
        }
        rows.push((t, w));
    }
    (deal.den, rows)
}
pub(crate) fn prepare(mut m: Move) -> (State, u8) {
    let z = &mut m.state;
    if z.x[FORK] != 0 {
        return (*z, 1);
    }
    m.draw = m.draw.min(10 - size(z.h));
    if z.x[EXTRA_DRAWS] != 0 {
        // Top, ordinary bag and a single reshuffle are disjoint. The played
        // source is still out of the discard pile until this draw is complete.
        if m.turn {
            z.x[EXTRA_DRAWS] = 1
        } else {
            z.x[EXTRA_DRAWS] += m.draw.min(size(z.b) + size(z.r))
        }
    }
    while m.draw > 0 && z.x[TOP] > 0 {
        let k = z.x[TOP] as usize - 1;
        take(&mut z.b, k);
        add(&mut z.h, k);
        on_draw(z, 1);
        void_payment(z, one(k));
        m.draw -= 1;
        pop_top(z);
    }
    (*z, m.draw)
}
pub(crate) fn finish(mut state: State, row: (Bag, Bag, Bag, u64), after: usize) -> State {
    if state.x[ABACUS] != 0 && size(row.0) > size(state.b) {
        grant_block(&mut state, 6, false, 1)
    }
    on_draw(&mut state, size(row.0));
    void_payment(&mut state, row.0);
    state.h += row.0;
    state.b = row.1;
    state.r = row.2;
    if after < TYPES {
        dispose(&mut state, after)
    }
    after_throw(&mut state);
    state
}
pub fn branches(g: &Game, m: Move, physical_slots: bool) -> (u64, Vec<(State, u64)>) {
    if m.state.x[KUSA_WAIT] != 0 {
        return after_third(g, m, physical_slots);
    }
    if m.draw == 0 && m.state.x[FORK] == 0 {
        return (1, vec![(m.state, 1)]);
    }
    if let Some(v) = power_branches(g, m, physical_slots) {
        return v;
    }
    plain_branches(g, m, physical_slots)
}
pub(crate) fn plain_branches(g: &Game, m: Move, physical_slots: bool) -> (u64, Mass) {
    if let Some(d) = generation_mass(&m) {
        return (
            d,
            (0..d)
                .map(|i| {
                    (
                        reveal_generation(g, m, if physical_slots { d - 1 - i } else { i })
                            .expect("admitted generation"),
                        1,
                    )
                })
                .collect(),
        );
    }
    if m.draw > 0 {
        event(Event::Distribution)
    }
    if m.state.x[FORK] != 0 {
        return special(g, m, physical_slots);
    }
    if m.draw == 0 && m.state.x[AUTOSTRIKE] == 0 {
        return (1, vec![(m.state, 1)]);
    }
    let (s, n) = prepare(m);
    let deal = if physical_slots {
        physical(s.b, s.r, n)
    } else {
        grouped(s.b, s.r, n)
    };
    let mut v = Vec::new();
    for phase in 0..8 {
        if m.intents != 0 && m.intents & (1 << phase) == 0 {
            continue;
        }
        for &r in &deal.rows {
            let mut x = finish(s, r, m.after);
            wake_redirect(g, &mut x);
            if m.intents != 0 {
                x.x[PH] = phase
            }
            v.push((x, r.3 * phase_mass(g.enemy, m.intents, phase)))
        }
        if m.intents == 0 {
            break;
        }
    }
    let den = deal.den * phase_sum(g.enemy, m.intents);
    assert_eq!(v.iter().map(|p| p.1).sum::<u64>(), den);
    (den, v)
}

// Independent of the draw operator. Resolve the complete random event before
