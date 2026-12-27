thread_local! {static MINIMUM: std::cell::Cell<u32>=const{std::cell::Cell::new(24)};}
// A public conditional plan has two slots after the candidate segment.
// Each table is fitted on synthetic draws, then frozen for root comparison.
type Table9 = HashMap<State, Front>;
fn distinct(a: Front, b: Front) -> bool {
    a.spent != b.spent || a.m != b.m
}
fn label9(s: State) -> u64 {
    use std::hash::Hasher;
    let mut h = Fold::default();
    h.write(write_state(s).as_bytes());
    h.finish()
}
fn next9(t: &mut Trial, s: State) -> Option<Front> {
    let a = t.tail(s)?;
    Some(boundary(t.p.game, s, a))
}
fn invoke(t: &mut Trial, f: Front, rng: &mut Stream) -> State {
    t.p.w.steps += f.len as u64;
    t.p.w.trials += 1;
    draw(t.p.game, f.m, &mut t.p.w, rng)
}
fn sim9(t: &mut Trial, mut f: Front, i: u64, salt: u64, pol: &[&Table9]) -> Option<u32> {
    let mut rng = stream(i, salt, 12);
    let mut fee = 0;
    for j in 0..64 {
        fee += f.spent;
        let s = invoke(t, f, &mut rng);
        if s.won() {
            return Some(fee);
        }
        f = if let Some(&k) = pol.get(j).and_then(|a| a.get(&s)) {
            k
        } else {
            next9(t, s)?
        };
    }
    None
}
fn cost9(t: &mut Trial, f: Front, i: u64, salt: u64, pol: &[&Table9]) -> i64 {
    let Some(x) = sim9(t, f, i, salt, pol) else {
        t.p.w.open += 1;
        return 10000;
    };
    x as i64
}
#[derive(Default)]
struct Log9 {
    seen: usize,
    tested: usize,
    edits: usize,
    train: usize,
    visits: usize,
    hit: usize,
    joint: usize,
    altered: usize,
}
fn fit9(
    t: &mut Trial,
    states: &[State],
    sub: &[&Table9],
    width: usize,
    n: usize,
    salt: u64,
    log: &mut Log9,
) -> Table9 {
    let mut out = Table9::default();
    for &s in states {
        log.seen += 1;
        if forced_only(&s) {
            continue;
        }
        let Some(menu) = inventory(&mut t.p, s, width, 180) else {
            continue;
        };
        if menu.len() == 1 {
            continue;
        }
        let mut best = i64::MAX;
        let mut choice = menu[0];
        for a in menu {
            log.tested += 1;
            let mut price = 0;
            for i in 0..n {
                price += cost9(t, a, i as u64, salt, sub);
                log.train += 1;
                if price >= best {
                    break;
                }
            }
            if price < best {
                choice = a;
                best = price
            }
            if best == 0 {
                break;
            }
        }
        if distinct(choice, next9(t, s).unwrap()) {
            out.insert(s, choice);
            log.edits += 1
        }
    }
    out
}
fn from_word(g: &Game, s: State, w: u128, n: usize) -> Front {
    let (m, spent) = advance(g, s, &w.to_le_bytes()[..n], false);
    boundary(
        g,
        s,
        Front {
            m,
            path: w,
            len: n as u8,
            spent: spent as u32,
            turns: m.turn as u8,
        },
    )
}
fn draw_train(t: &mut Trial, fronts: &[Front], n: usize, deep: bool) -> (Vec<State>, Vec<State>) {
    let (mut x, mut y) = (vec![], vec![]);
    let (mut seen, mut seen2) = (HashMap::default(), HashMap::default());
    for i in 0..n {
        for &f in fronts {
            let mut rng = stream(i as u64, 0x85ae31, 12);
            let a = invoke(t, f, &mut rng);
            if a.won() {
                continue;
            }
            if seen.insert(a, ()).is_none() {
                x.push(a)
            }
            if !deep {
                continue;
            }
            let Some(b) = next9(t, a) else { continue };
            let z = invoke(t, b, &mut rng);
            if !z.won() && seen2.insert(z, ()).is_none() {
                y.push(z)
            }
        }
    }
    (x, y)
}
fn explain9(t: &mut Trial, f: Front, n: usize, early: &Table9, late: &Table9, z: &mut Log9) {
    for i in 0..n {
        let mut rng = stream(i as u64, 0xba3215, 12);
        let a = invoke(t, f, &mut rng);
        if a.won() {
            continue;
        }
        z.visits += 1;
        let b = if let Some(&c) = early.get(&a) {
            z.hit += 1;
            c
        } else if let Some(c) = next9(t, a) {
            c
        } else {
            continue;
        };
        if late.is_empty() {
            continue;
        }
        let d = invoke(t, b, &mut rng);
        if !d.won() && late.contains_key(&d) {
            z.altered += 1;
            z.joint += usize::from(early.contains_key(&a))
        }
    }
}
// Fit on demand from the revealed state using disjoint inner tickets.
// The value is a pure function of the state, not of the outer trial or its future.
fn aligned(
    t: &mut Trial,
    mut f: Front,
    i: usize,
    salt: u64,
    mode: usize,
    width: usize,
    count: usize,
    cache: &mut Table9,
    changed: &mut Table9,
    log: &mut Log9,
) -> Option<u32> {
    let mut rng = stream(i as u64, salt, 12);
    let (mut fee, mut crossed, mut done) = (0, false, false);
    for step in 0..64 {
        fee += f.spent;
        crossed |= f.m.turn;
        let s = invoke(t, f, &mut rng);
        if s.won() {
            return Some(fee);
        }
        let default = next9(t, s)?;
        if !done && !forced_only(&s) && step < 6 {
            if !cache.contains_key(&s) {
                let improve = fit9(t, &[s], &[], width, count, 0x75b413, log);
                let proposal = *improve.get(&s).unwrap_or(&default);
                if distinct(proposal, default) {
                    changed.insert(s, proposal);
                }
                cache.insert(s, proposal);
            }
            f = cache[&s];
            done = mode == 6 || crossed;
        } else {
            f = default
        }
    }
    None
}
pub(super) fn online9(g: &Game, s: State, x: &mut Tokens) {
    // r screen or cheaper variant. No IDs, budgets from P, revealed tapes or clock.
    let initial: String = (0..5)
        .map(|_| x.next().unwrap())
        .collect::<Vec<_>>()
        .join(" ");
    let mode: usize = num(x);
    let k: usize = num(x);
    let discover: usize = num(x);
    let width: usize = num(x);
    let count: usize = num(x);
    let evaluate: usize = num(x);
    let gate: i64 = num(x);
    let same: usize = num(x);
    let salt = x.next().map(|s| s.parse().unwrap()).unwrap_or(0xba3215u64);
    MINIMUM.with(|a| a.set(if mode == 8 { discover as u32 } else { 24 }));
    let row = dispatch(g, s, &mut initial.split_whitespace()).unwrap();
    // Only the unused ranking score is signed. Preserve all 128 path bits.
    let fields: Vec<_> = row.split_whitespace().collect();
    let off = fields.len() - 9 * fields[2].parse::<usize>().unwrap();
    let v: Vec<u128> = fields
        .iter()
        .enumerate()
        .map(|(i, z)| {
            if i >= off && (i - off) % 9 == 3 {
                let _: i32 = z.parse().unwrap();
                0
            } else {
                z.parse().unwrap()
            }
        })
        .collect();
    let (len, at) = (v[2] as usize, v[3] as usize);
    let start = v.len() - 9 * len;
    assert!(start >= 26 && len > 0);
    let best = from_word(g, s, v[0], v[1] as usize);
    let mut front = vec![best];
    let mut ids = vec![at];
    if mode != 0 && mode != 8 && len > 1 && v[start + at * 9 + 6] > 0 && !best.m.state.won() {
        let mut pool = vec![];
        for j in 0..len {
            if j == at {
                continue;
            }
            let u = &v[start + j * 9..];
            let f = from_word(g, s, u[0], u[1] as usize);
            if same == 1 && f.m.turn != best.m.turn {
                continue;
            }
            let mean = (u[6] * 10000) / u[5].max(1);
            pool.push((j, f, mean));
        }
        pool.sort_by_key(|a| a.2);
        // Offer a low immediate payment as well as close alternatives.
        if !pool.is_empty() && k >= 3 {
            let idx = (0..pool.len())
                .min_by_key(|&j| (pool[j].1.spent, pool[j].2))
                .unwrap();
            let spare = pool.remove(idx);
            pool.insert(1.min(pool.len()), spare);
        }
        for (j, f, _) in pool {
            if front.len() == k {
                break;
            }
            if front.iter().all(|&a| distinct(f, a)) {
                front.push(f);
                ids.push(j)
            }
        }
    }
    let mut p = Propose::new(g, s);
    p.style = 2;
    let mut t = Trial {
        p,
        cache: HashMap::default(),
        cap: 180,
        salt: 107,
        mode: 142,
        advanced: HashMap::default(),
        inner: 0,
        inner_open: 0,
    };
    let mut log = Log9::default();
    let (mut early, mut late) = (Table9::default(), Table9::default());
    let mut totals = vec![0i64; front.len()];
    let mut chosen = 0;
    if front.len() > 1 {
        let mut fit_cache = Table9::default();
        if (2..=4).contains(&mode) {
            let (a, b) = draw_train(&mut t, &front, discover, mode >= 3);
            if mode >= 3 {
                late = fit9(&mut t, &b, &[], width, count, 0xaa964b, &mut log)
            }
            early = if mode == 3 {
                fit9(&mut t, &a, &[&late], width, count, 0x75b413, &mut log)
            } else {
                fit9(&mut t, &a, &[], width, count, 0x75b413, &mut log)
            };
        }
        for j in 0..front.len() {
            for i in 0..evaluate {
                totals[j] += if mode == 5 || mode == 6 {
                    let val = aligned(
                        &mut t,
                        front[j],
                        i,
                        salt,
                        mode,
                        width,
                        count,
                        &mut fit_cache,
                        &mut early,
                        &mut log,
                    );
                    if val.is_none() {
                        t.p.w.open += 1
                    }
                    i64::from(val.unwrap_or(10000))
                } else {
                    cost9(&mut t, front[j], i as u64, salt, &[&early, &late])
                }
            }
            if totals[j] < totals[chosen] {
                chosen = j
            }
        }
        if (totals[0] - totals[chosen]) * 100 < gate * evaluate as i64 {
            chosen = 0
        }
        explain9(&mut t, front[chosen], evaluate, &early, &late, &mut log);
    }
    let f = front[chosen];
    let w = &t.p.w;
    println!("Q {} {} {len} {at} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {}",
        f.path,f.len,ids[chosen],best.path,best.len,v[6],v[7],v[18],v[20],w.nodes,w.edges,w.trials,w.open,
        log.seen,log.tested,log.edits,log.train,log.visits,log.hit,log.altered,log.joint,front.len(),
        totals[0],totals[chosen],u8::from(best.m.turn),u8::from(f.m.turn),label9(s));
    for (j, a) in front.iter().enumerate() {
        println!(
            "C {} {} {} {} {} {} {} {}",
            ids[j],
            a.path,
            a.len,
            a.spent,
            a.turns,
            totals[j],
            v[start + ids[j] * 9 + 5],
            v[start + ids[j] * 9 + 6]
        )
    }
    for (d, store) in [early, late].iter().enumerate() {
        for (s, a) in store {
            println!("M {d} {} {} {}", label9(*s), a.path, a.len)
        }
    }
}
