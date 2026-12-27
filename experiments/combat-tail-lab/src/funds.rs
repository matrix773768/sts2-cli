//! Stop the public process at a proved tail. At each explicit node the
//! Bellman charge includes the conditional cost of every stopped event.
//! The sum of charges weighted by reach telescopes to U(root)-L(root).
include!(concat!(env!("OUT_DIR"), "/grow.rs"));
// A separate reserve for the incremental risk from paid terminal shortcuts.
// This does not pay for the explicit moves, whose whole cost still has to
// pass the root regret test. Quantize only downward, never across outcomes.
pub fn remaining(split: &Split, bank: u64) -> u64 {
    let stake = u128::from(bank) * u128::from(split.den);
    let toll = split
        .rules
        .iter()
        .map(|r| r.count * u64::from(r.base) - r.refunds)
        .sum::<u64>();
    let available = stake
        .checked_sub(u128::from(toll) * u128::from(HP))
        .unwrap();
    let unresolved = split
        .rows
        .iter()
        .filter(|(s, _)| !s.won())
        .map(|z| z.1)
        .sum::<u64>();
    if unresolved == 0 {
        return 0;
    }
    let conditional = available / u128::from(unresolved);
    [
        8 * HP,
        4 * HP,
        2 * HP,
        HP,
        HP / 2,
        HP / 4,
        HP / 8,
        HP / 16,
        0,
    ]
    .into_iter()
    .find(|&b| u128::from(b) <= conditional)
    .unwrap()
}
pub struct Report {
    pub root: usize,
    pub floor: HashMap<State, u64>,
}
type Attempt = (State, u128, u8, Bag, Bag);
struct Offer {
    at: usize,
    rule: Option<usize>,
    score: f64,
    key: Attempt,
}
fn agenda(p: &Plan, root: usize, c: &Grow, tried: &HashMap<Attempt, ()>) -> Vec<Offer> {
    let mut reach = vec![0f64; root + 1];
    reach[root] = 1.;
    let mut queue = vec![];
    for i in (0..=root).rev() {
        let flow = reach[i];
        if flow == 0. {
            continue;
        }
        let n = &p.arena[i];
        let unit = flow / n.den as f64;
        let mut estimate = 0.;
        for &(j, w) in &n.edges {
            let mass = unit * w as f64;
            reach[j] += mass;
            estimate += mass * c.probe(&p.arena[j].s) as f64;
        }
        let word = n
            .path
            .iter()
            .rev()
            .fold(0u128, |a, &b| a * 256 + u128::from(b));
        let mut possible = 0.;
        for (k, b) in n.rules.iter().enumerate() {
            let amount = unit * (u64::from(b.base) * b.count - b.refunds) as f64 * HP as f64;
            let key = (n.s, word, b.phase, b.mask, b.held);
            if amount > 0. && !tried.contains_key(&key) {
                possible += amount;
                queue.push(Offer {
                    at: i,
                    rule: Some(k),
                    score: amount,
                    key,
                });
            }
        }
        // Heuristic ordering only. All monetary decisions use integers.
        // Keep the opening prefix fixed across every arm.
        let key = (n.s, 0, 255, 0, 0);
        if i != root && !tried.contains_key(&key) {
            let local = estimate + flow * ((n.paid * HP) as f64 - c.probe(&n.s) as f64);
            let room = flow * n.upper.saturating_sub(c.probe(&n.s)) as f64;
            let score = 0.56 * local.max(0.) + 0.18 * (room - possible).max(0.);
            if score > 0. {
                queue.push(Offer {
                    at: i,
                    rule: None,
                    score,
                    key,
                })
            }
        }
    }
    queue.sort_by(|a, b| b.score.total_cmp(&a.score));
    queue
}

// Build a new immutable version. Every edge references a strictly earlier
// node, even if a new path returns to a state of an older fallback.
fn replace(p: &mut Plan, root: usize, i: usize, new: usize) -> usize {
    assert!(p.arena[i].s == p.arena[new].s && p.arena[new].upper < p.arena[i].upper);
    if root == i {
        return new;
    }
    let mut changes = vec![None; root + 1];
    changes[i] = Some(new);
    let mut live = vec![false; root + 1];
    live[root] = true;
    for j in (i + 1..=root).rev() {
        if live[j] {
            for &(t, _) in &p.arena[j].edges {
                live[t] = true
            }
        }
    }
    for j in i + 1..=root {
        if !live[j] || !p.arena[j].edges.iter().any(|&(t, _)| changes[t].is_some()) {
            continue;
        }
        let mut alt = p.arena[j].clone();
        for (t, _) in &mut alt.edges {
            *t = changes[*t].unwrap_or(*t)
        }
        let k = p.insert(alt);
        assert!(p.arena[k].upper <= p.arena[j].upper);
        changes[j] = Some(k);
    }
    changes[root].unwrap()
}
fn refine(p: &mut Plan, offer: &Offer) -> Option<usize> {
    let mut n = p.arena[offer.at].clone();
    if let Some(k) = offer.rule {
        let mut rules = (*n.rules).clone();
        let b = rules.remove(k);
        let (m, _) = advance(p.g, n.s, &n.path, false);
        let rows = cover::reveal(p.g, m, &b);
        p.rows += rows.len();
        let mut cost = 0u128;
        let cap = u128::from(u64::from(b.base) * b.count - b.refunds) * u128::from(HP);
        for (y, w) in rows {
            let j = p.quote(y, 0, 0)?;
            cost += u128::from(p.arena[j].upper) * u128::from(w);
            if cost >= cap {
                return None;
            }
            n.edges.push((j, w));
        }
        n.rules = std::rc::Rc::new(rules);
        Some(p.insert(n))
    } else {
        let path = proposals::strong(p.g, n.s)?;
        if path == n.path {
            return None;
        }
        p.extend(n.s, path, p.level.min(1), 0, 0)
    }
}
pub fn allocate(p: &mut Plan, j: usize, budget: usize, improve: usize) -> Report {
    let mut c = Grow {
        game: p.g,
        v: HashMap::default(),
        max: budget,
        cap: 1200,
        round: 0,
        work: 0,
        nodes: 0,
        moves: 0,
        rows: 0,
        cuts: 0,
        skips: 0,
    };
    let s = p.arena[j].s;
    let goal = p.arena[j].upper.saturating_sub(TOL);
    let at = Instant::now();
    for t in 0..=7 {
        if c.probe(&s) >= goal || c.v.len() >= budget || c.nodes >= budget * 4 {
            break;
        }
        c.round = t + 1;
        c.work = (c.nodes + budget).min(4 * budget);
        c.push(s, t, 0, goal + HP / 8);
    }
    let time = at.elapsed().as_nanos();
    let review = Instant::now();
    let (pos, moves, atoms, _) = check(p.g, &c.v);
    let lower = c.probe(&s);
    println!(
        "lower {} {} {} {} {} {} {} {}",
        lower,
        c.nodes,
        pos,
        moves,
        atoms,
        c.cuts,
        time,
        review.elapsed().as_nanos()
    );
    let start = Instant::now();
    let mut root = j;
    let mut tried = HashMap::default();
    let (mut open, mut better, mut strong, mut use_strong) = (0, 0, 0, 0);
    let mut ledger = String::new();
    while p.arena[root].upper > lower + TOL
        && tried.len() < improve
        && p.work < p.limit
        && p.rows < p.limit * 32
    {
        let Some(o) = agenda(p, root, &c, &tried).into_iter().next() else {
            break;
        };
        tried.insert(o.key, ());
        if o.rule.is_some() {
            open += 1
        } else {
            strong += 1
        }
        let Some(k) = refine(p, &o) else { continue };
        if p.arena[k].upper >= p.arena[o.at].upper {
            continue;
        }
        let before = p.arena[root].upper;
        root = replace(p, root, o.at, k);
        assert!(lower <= p.arena[root].upper && p.arena[root].upper <= before);
        if o.rule.is_some() {
            better += 1
        } else {
            use_strong += 1
        }
        ledger += &format!(
            " {} {} {} {}",
            tried.len(),
            u8::from(o.rule.is_some()),
            before,
            p.arena[root].upper
        );
    }
    println!(
        "repair {open} {better} {strong} {use_strong} {} {} {} {} {}{ledger}",
        p.arena[root].raw,
        p.arena[root].upper,
        p.work,
        p.rows,
        start.elapsed().as_nanos()
    );
    let floor =
        c.v.into_iter()
            .filter(|(_, v)| v.value > 0)
            .map(|(k, v)| (k, v.value))
            .collect();
    Report { root, floor }
}
