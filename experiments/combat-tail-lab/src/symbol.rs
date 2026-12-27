//! Verify a disjoint partition algebraically, without constructing its completions.
//! Shares the pinned rule profile and the move engine. Does not call cover::partition,
//! cover::reveal, the tactical search, or a future draw for a covered hand.
use super::*;
use std::collections::BTreeSet;

fn binom(n: u8, k: u8) -> u64 {
    if k > n {
        return 0;
    }
    let mut row = [0u64; 6];
    row[0] = 1;
    for i in 1..=n as usize {
        for j in (1..=i.min(k as usize)).rev() {
            row[j] += row[j - 1]
        }
    }
    row[k as usize]
}
fn size(b: Bag) -> u8 {
    (0..TYPES).map(|i| count(b, i)).sum()
}
fn sub(a: Bag, b: Bag) -> Bag {
    assert!((0..TYPES).all(|i| count(a, i) >= count(b, i)));
    a - b
}
fn allows(m: Move, phase: u8) -> bool {
    if m.intents == 0 {
        phase == m.state.x[12]
    } else {
        phase < 8 && m.intents & (1 << phase) != 0
    }
}
fn script(g: &Game, s: State, path: &[u8], finish: bool) -> (Move, u64) {
    assert!(!path.is_empty());
    for (i, &a) in path.iter().enumerate() {
        if !finish && i + 1 == path.len() {
            assert_eq!(a, 0);
            continue;
        }
        assert!((1..=64).contains(&a));
        let card = g.cards[(a - 1) as usize / 4];
        assert!(cover::pure(card) || (!finish && card.kind == 1));
    }
    let (end, cost) = advance(g, s, path, true);
    if finish {
        assert!(
            end.state.won() && cost == 0 && !end.turn && end.draw == 0 && end.state.x[FORK] == 0
        )
    } else {
        assert!(cover::eligible(g, end))
    }
    (end, cost)
}
fn certify(g: &Game, r: &cover::Rule, mut seen: State, required: Bag, extra: bool) -> u64 {
    if extra {
        let slot = (r.extra - 1) as usize / 4;
        assert_eq!(count(seen.h, slot), 0);
        assert_eq!(g.cards[slot].kind, 1);
        seen.h += one(slot);
    }
    seen.b = required;
    let (end, cost) = script(g, seen, &r.path(&seen), r.next.is_empty());
    if !r.next.is_empty() {
        assert!(seen.x[73] == 0 && required != 0 && end.state.b == required);
        for phase in 0..8 {
            if !allows(end, phase) {
                continue;
            }
            let mut last = end.state;
            last.h = required;
            last.b = 0;
            last.x[12] = phase;
            script(g, last, &r.next, true);
        }
        if end.intents == 0 && end.state.x[12] >= 8 {
            let mut last = end.state;
            last.h = required;
            last.b = 0;
            script(g, last, &r.next, true);
        }
    }
    cost
}
fn covered(g: &Game, m: Move) -> (Bag, Bag, Bag, u8) {
    assert!(cover::eligible(g, m));
    let s = m.state;
    if size(s.b) < 5 {
        (s.b, s.r, 0, (5 - size(s.b)).min(size(s.r)))
    } else {
        (0, s.b, s.r, 5)
    }
}
pub fn verify(p: &Plan, v: &Node, id: usize) -> (u64, u64) {
    let (m, paid) = advance(p.g, v.s, &v.path, true);
    assert_eq!(paid, v.paid);
    let (prefix, pool, discard, pick) = covered(p.g, m);
    let n = size(pool);
    let den = binom(n, pick) * u64::from(m.intents.count_ones().max(1));
    assert_eq!(den, v.den);
    let mut count_all = 0u64;
    let mut fee = 0;
    let mut gross = 0;
    let masks: BTreeSet<_> = v.rules.iter().map(|b| b.mask).collect();
    // Certificates use a chain of type masks. Disjointness means no
    // two records agree on their common prefix in the same intent.
    let mut parent = 0;
    for &mask in &masks {
        assert_eq!(mask & parent, parent);
        parent = mask;
    }
    let mut signed = BTreeSet::new();
    for r in v.rules.iter() {
        assert!(
            allows(m, r.phase)
                && r.held & r.mask == r.held
                && signed.insert((r.phase, r.mask, r.held))
        );
    }
    for r in v.rules.iter() {
        for &part in masks.range(..r.mask) {
            assert!(!signed.contains(&(r.phase, part, r.held & part)));
        }
        let chosen = sub(r.held, prefix & r.mask);
        let fixed = sub(pool & r.mask, chosen);
        let rest = pool & !r.mask;
        let left = pick.checked_sub(size(chosen)).unwrap();
        let mut factor = 1;
        let mut minimum = 0;
        for k in 0..TYPES {
            let mode = count(r.mask, k);
            assert!(mode == 0 || mode == 255 && k < p.g.n);
            factor *= binom(count(pool, k), count(chosen, k));
            let guaranteed = count(fixed, k).saturating_sub((n - pick).saturating_sub(5));
            minimum += one(k) * u128::from(guaranteed);
        }
        let w = factor * binom(size(rest), left);
        assert!(w == r.count && w > 0);
        count_all += w;
        let mut seen = m.state;
        seen.x[12] = r.phase;
        seen.h = prefix + chosen;
        seen.r = discard;
        let full = certify(p.g, r, seen, minimum, false);
        assert_eq!(full, u64::from(r.base));
        let mut discounted = 0;
        if r.extra != 0 {
            assert!(!r.next.is_empty() && (r.extra - 1) % 4 == 0);
            let q = count(rest, (r.extra - 1) as usize / 4);
            assert!(q > 0);
            let cheaper = certify(p.g, r, seen, minimum, true);
            discounted = (w - factor * binom(size(rest) - q, left)) * (full - cheaper);
        }
        assert_eq!(discounted, r.refunds);
        gross += w * full;
        fee += w * full - discounted;
    }
    let mut residual = HashMap::<State, ()>::default();
    for &(j, w) in &v.edges {
        assert!(j < id);
        let y = p.arena[j].s;
        assert!(allows(m, y.x[12]) && residual.insert(y, ()).is_none());
        for &mask in &masks {
            assert!(!signed.contains(&(y.x[12], mask, y.h & mask)))
        }
        let added = sub(y.h, prefix);
        let mut refstate = m.state;
        refstate.h = prefix + added;
        refstate.b = sub(pool, added);
        refstate.r = discard;
        refstate.x[12] = y.x[12];
        assert!(refstate == y && size(added) == pick);
        let prob = (0..TYPES)
            .map(|k| binom(count(pool, k), count(added, k)))
            .product::<u64>();
        assert_eq!(prob, w);
        count_all += w;
    }
    assert_eq!(count_all, den);
    (fee, gross)
}
