//! Cold verifier. Default expands all physical chance events and cross-checks
//! the algebraic proof. --compact skips physical expansion of covered hands.
use super::*;
use std::collections::BTreeMap;
use std::fmt::Write as Fmt;

#[derive(Default)]
struct Totals {
    states: usize,
    early: usize,
    bridge: usize,
    atoms: usize,
    direct: usize,
    later: usize,
    follow: usize,
    tickets: u64,
    multi: usize,
}
fn physical(g: &Game, m: Move) -> (u64, Vec<(State, u64)>) {
    if m.state.won() {
        return (1, vec![(m.state, 1)]);
    }
    let view = generation_view(g, &m.state).unwrap();
    let (d, rows) = branches(view.as_ref().unwrap_or(g), m, true);
    assert!(d > 0 && rows.iter().all(|r| r.1 > 0) && d == rows.iter().map(|r| r.1).sum::<u64>());
    (d, rows)
}
fn audit(p: &Plan, v: &Node, id: usize, t: &mut Totals) -> (u64, u64) {
    let (m, paid) = advance(p.g, v.s, &v.path, true);
    assert_eq!(paid, v.paid);
    let (den, rows) = physical(p.g, m);
    assert_eq!(den, v.den);
    t.states += 1;
    t.atoms += rows.len();
    t.tickets += den;
    let mut residual = HashMap::<State, u64>::default();
    for &(j, w) in &v.edges {
        assert!(j < id && w > 0);
        *residual.entry(p.arena[j].s).or_default() += w
    }
    let mut found = vec![(0u64, 0u64, 0usize); v.rules.len()];
    for (y, w) in rows {
        if y.won() {
            continue;
        }
        let mut offers = v.rules.iter().enumerate().filter(|(_, b)| b.matches(&y));
        let Some((i, r)) = offers.next() else {
            let n = residual.get_mut(&y).expect("missing nonterminal outcome");
            *n = n.checked_sub(w).unwrap();
            continue;
        };
        assert!(offers.next().is_none() && !residual.contains_key(&y));
        let (end, loss) = advance(p.g, y, &r.path(&y), true);
        assert!(loss <= u64::from(r.base));
        if r.next.is_empty() {
            assert!(end.state.won() && loss == 0);
            t.direct += 1;
        } else {
            assert!(end.turn && !end.state.won());
            t.later += 1;
            let (_, replies) = physical(p.g, end);
            t.follow += replies.len();
            for (z, _) in replies {
                assert!(!z.won());
                let (kill, cost) = advance(p.g, z, &r.next, true);
                assert!(kill.state.won() && cost == 0)
            }
        }
        found[i].0 += w;
        found[i].1 += loss * w;
        found[i].2 += 1
    }
    assert!(residual.values().all(|&z| z == 0));
    let (mut toll, mut gross) = (0, 0);
    for ((weight, sum, fan), r) in found.into_iter().zip(v.rules.iter()) {
        assert_eq!(weight, r.count);
        assert_eq!(sum + r.refunds, r.count * u64::from(r.base));
        if r.next.is_empty() {
            t.early += 1
        } else {
            t.bridge += 1
        }
        t.multi += usize::from(fan > 1);
        toll += sum;
        gross += sum + r.refunds
    }
    (toll, gross)
}
fn key(s: &State) -> u64 {
    use std::hash::Hasher;
    let mut h = Fold::default();
    h.write(write_state(*s).as_bytes());
    h.finish()
}
fn path(p: &[u8]) -> u128 {
    p.iter().rev().fold(0u128, |a, &b| a * 256 + u128::from(b))
}
pub fn check(p: &Plan, old: usize, r: &funds::Report, compact: bool) {
    let start = Instant::now();
    let mut data = String::new();
    let mut ids = vec![0u8; p.arena.len()];
    ids[r.root] |= 2;
    ids[old] |= 1;
    for i in (0..ids.len()).rev() {
        if ids[i] == 0 {
            continue;
        }
        for &(t, _) in &p.arena[i].edges {
            assert!(t < i);
            ids[t] |= ids[i];
        }
    }
    let mut stats = Totals::default();
    let mut other = Totals::default();
    let mut programs = 0;
    let (mut symbol_ns, mut physical_ns, mut compressed) = (0, 0, 0);
    for (i, &tag) in ids.iter().enumerate() {
        if tag == 0 {
            continue;
        }
        let v = &p.arena[i];
        let stat = if tag >= 2 { &mut stats } else { &mut other };
        let (net, gross) = if v.rules.is_empty() {
            audit(p, v, i, stat)
        } else {
            compressed += 1;
            let a = Instant::now();
            let result = symbol::verify(p, v, i);
            symbol_ns += a.elapsed().as_nanos();
            if compact {
                stat.states += 1;
                stat.tickets += v.den;
                stat.atoms += v.edges.len();
                for b in v.rules.iter() {
                    if b.next.is_empty() {
                        stat.early += 1
                    } else {
                        stat.bridge += 1
                    }
                }
            } else {
                let b = Instant::now();
                assert_eq!(result, audit(p, v, i, stat));
                physical_ns += b.elapsed().as_nanos();
            }
            result
        };
        let lb = |s: &State| *r.floor.get(s).unwrap_or(&0);
        let mut expected =
            u128::from(v.paid * HP) * u128::from(v.den) + u128::from(net) * u128::from(HP);
        let mut grouped = BTreeMap::<usize, u64>::new();
        for &(j, w) in &v.edges {
            expected += u128::from(w) * u128::from(lb(&p.arena[j].s));
            *grouped.entry(j).or_default() += w;
        }
        assert!(expected >= u128::from(lb(&v.s)) * u128::from(v.den));
        // Sparse program + rational DAG. The parent state can be rebuilt
        // by cold replay from the root. Distinct histories may use different nodes.
        write!(
            data,
            "N {i} {tag} {} {} {} {} {} {} {net} {gross} {} {} {} {}",
            key(&v.s),
            lb(&v.s),
            v.upper,
            v.raw,
            v.paid,
            v.den,
            v.path.len(),
            path(&v.path),
            grouped.len(),
            v.rules.len()
        )
        .unwrap();
        for (j, w) in grouped {
            write!(data, " {j} {w}").unwrap()
        }
        if p.level >= 3 {
            let cash = v
                .edges
                .iter()
                .fold(u128::from(net) * u128::from(HP), |a, &(j, w)| {
                    a + u128::from(w) * u128::from(p.arena[j].bank)
                });
            assert!(cash <= u128::from(v.bank) * u128::from(v.den));
            write!(data, " {}", v.bank).unwrap();
        }
        data.push('\n');
        for b in v.rules.iter() {
            writeln!(
                data,
                "R {} {} {} {} {} {} {} {} {} {} {}",
                b.phase,
                b.mask,
                b.held,
                b.count,
                b.base,
                b.refunds,
                b.extra,
                b.now.len(),
                path(&b.now),
                b.next.len(),
                path(&b.next)
            )
            .unwrap()
        }
        programs += 1;
    }
    let t = stats;
    println!(
        "symbol {} {} {} {}",
        u8::from(compact),
        compressed,
        symbol_ns,
        physical_ns
    );
    println!(
        "verify {} {} {} {} {} {} {} {} {} {} {} {} {} {}",
        t.states,
        t.early,
        t.bridge,
        t.atoms,
        t.direct,
        t.later,
        t.follow,
        t.tickets,
        t.multi,
        programs,
        old,
        r.root,
        start.elapsed().as_nanos(),
        p.work
    );
    print!("{data}");
}
