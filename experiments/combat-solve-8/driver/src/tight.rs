//! Certify a target REGRET offline. No new observation enters live play.
//! Lower bounds use the public state alone. Cached entries are monotone,
//! even if a successor was derived under an earlier, smaller horizon.
use super::*;
const ONE: u64 = 1_000_000_000;
#[derive(Default, Clone, Copy)]
struct Mark {
    value: u64,
    round: u8,
    depth: u8,
    visiting: bool,
}
struct Grow<'a> {
    game: &'a Game,
    v: HashMap<State, Mark>,
    round: u8,
    max: usize,
    cap: usize,
    work: usize,
    nodes: usize,
    moves: u64,
    rows: usize,
    cuts: u64,
    skips: u64,
}
impl Grow<'_> {
    fn probe(&self, s: &State) -> u64 {
        self.v.get(s).map_or(0, |e| e.value)
    }
    fn push(&mut self, s: State, t: u8, h: u8, want: u64) -> u64 {
        if s.won() {
            return 0;
        }
        let prior = self.v.get(&s).copied().unwrap_or_default();
        let floor = prior.value;
        if floor >= want || prior.visiting || prior.round == self.round && prior.depth >= t {
            self.skips += 1;
            return floor;
        }
        if h >= 52
            || self.nodes >= self.work
            || self.rows >= self.work * 24
            || self.v.len() >= self.max
        {
            self.cuts += 1;
            return floor;
        }
        self.nodes += 1;
        self.v.insert(
            s,
            Mark {
                value: floor,
                round: self.round,
                depth: t,
                visiting: true,
            },
        );
        let view = generation_view(self.game, &s).expect("propose actions");
        let g = view.as_ref().unwrap_or(self.game);
        let mut a = [0; 96];
        let n = legal(g, s, &mut a);
        assert!(n > 0);
        let mut menu: Vec<_> = a[..n].iter().map(|&a| play(g, s, a)).collect();
        menu.sort_by_key(|m| {
            (
                !m.state.won(),
                m.cost,
                m.turn,
                m.draw > 0 || m.state.x[FORK] != 0,
                life(&m.state),
            )
        });
        let mut best = want;
        for m in menu {
            if best <= floor {
                break;
            }
            self.moves += 1;
            let fee = u64::from(m.cost) * ONE;
            if fee >= best {
                continue;
            }
            if m.state.won() {
                best = fee;
                continue;
            }
            let next = t.saturating_sub(u8::from(m.turn));
            let recurse = !m.turn || t > 0;
            if m.draw == 0 && m.state.x[FORK] == 0 {
                let estimate = if recurse {
                    self.push(m.state, next, h + 1, best - fee)
                } else {
                    self.probe(&m.state)
                };
                best = best.min(fee + estimate);
                continue;
            }
            if self.rows >= self.work * 24
                || generation_mass(&m).is_some_and(|n| n > self.cap as u64)
            {
                self.cuts += 1;
                best = fee;
                continue;
            }
            let view = generation_view(self.game, &m.state).expect("outcomes");
            let g = view.as_ref().unwrap_or(self.game);
            if DealTickets::new(g, m).is_some_and(|d| d.total() > 180000) {
                self.cuts += 1;
                best = fee;
                continue;
            }
            let (d, mut rows) = branches(g, m, false);
            assert!(d > 0 && rows.iter().map(|x| x.1).sum::<u64>() == d);
            self.rows += rows.len();
            if rows.len() > self.cap {
                self.cuts += 1;
                best = fee;
                continue;
            }
            // Sum known value on ALL siblings first; no renormalization.
            let mut sum = 0u128;
            let mut before = Vec::with_capacity(rows.len());
            rows.sort_by_key(|(_, weight)| std::cmp::Reverse(*weight));
            for (z, w) in &rows {
                let credit = self.probe(z);
                sum += u128::from(credit) * u128::from(*w);
                before.push(credit)
            }
            let aim = u128::from(best - fee) * u128::from(d);
            if recurse && sum < aim {
                let mut left = d;
                for ((z, w), credit) in rows.into_iter().zip(before) {
                    // Suggest prices only for the residual mass. The answer
                    // uses the realized improvement, never the suggestion.
                    let more = (aim - sum)
                        .div_ceil(u128::from(left))
                        .min(512 * ONE as u128) as u64;
                    let ask = (credit + more * 2 + ONE).min(512 * ONE);
                    let now = self.push(z, next, h + 1, ask);
                    assert!(now >= credit);
                    sum += u128::from(now - credit) * u128::from(w);
                    left -= w;
                    if sum >= aim || self.nodes >= self.work {
                        break;
                    }
                }
            }
            best = best.min(fee + (sum / u128::from(d)) as u64)
        }
        let top = best.max(floor);
        let q = self.v.get_mut(&s).unwrap();
        q.value = top;
        q.visiting = false;
        top
    }
}

fn check(game: &Game, v: &HashMap<State, Mark>) -> (u64, u64, u64, u64) {
    let (mut items, mut moves, mut rows, mut biggest) = (0, 0, 0, 0);
    for (&s, &mark) in v {
        assert!(!mark.visiting);
        if mark.value == 0 {
            continue;
        }
        items += 1;
        assert!(!s.won());
        biggest = biggest.max(mark.value);
        let view = generation_view(game, &s).expect("audit state");
        let g = view.as_ref().unwrap_or(game);
        let mut a = [0; 96];
        let len = auditor_menu(g, s, &mut a);
        let mut b = [0; 96];
        let count = legal(g, s, &mut b);
        a[..len].sort_unstable();
        b[..count].sort_unstable();
        assert!(len > 0 && a[..len] == b[..count]);
        for &id in a[..len].iter().rev() {
            let m = play(g, s, id);
            moves += 1;
            let fee = u64::from(m.cost) * ONE;
            if fee >= mark.value {
                continue;
            }
            assert!(!m.state.won());
            let after = generation_view(game, &m.state).expect("audit chance");
            let (d, atoms) = branches(after.as_ref().unwrap_or(game), m, true);
            let mut seen = 0u128;
            let mut sum = 0u128;
            for (y, w) in atoms {
                rows += 1;
                assert!(w > 0);
                seen += u128::from(w);
                if !y.won() {
                    if let Some(z) = v.get(&y) {
                        sum += u128::from(w) * u128::from(z.value)
                    }
                }
            }
            assert!(seen == u128::from(d) && seen > 0);
            assert!(u128::from(mark.value - fee) * seen <= sum);
        }
    }
    (items, moves, rows, biggest)
}
pub(super) fn run(game: &Game, s: State, x: &mut Tokens) -> Result5<String> {
    if s.x[121] != 0 {
        return Err("life");
    }
    let turns: u8 = num(x);
    let max: usize = num(x);
    let cap: usize = num(x);
    let goal: u64 = num(x);
    if turns > 14 || max > 425000 || cap > 4096 || goal > 255 * ONE {
        return Err("limit");
    }
    let mut c = Grow {
        game,
        v: HashMap::default(),
        max,
        cap,
        round: 0,
        work: 0,
        nodes: 0,
        moves: 0,
        rows: 0,
        cuts: 0,
        skips: 0,
    };
    let start = Instant::now();
    let mut trend = String::new();
    let mut lo = 0;
    for t in 0..=turns {
        c.round = t + 1;
        c.work = (c.nodes + max).min(4 * max);
        let next = c.push(s, t, 0, goal + ONE / 8);
        assert!(next >= lo);
        lo = next;
        trend += &format!(
            " {t} {lo} {} {} {} {} {}",
            c.v.len(),
            c.nodes,
            c.rows,
            c.cuts,
            start.elapsed().as_nanos()
        );
        if lo >= goal || c.nodes >= 4 * max || c.v.len() >= max || c.rows >= 96 * max {
            break;
        }
    }
    let ns = start.elapsed().as_nanos();
    let when = Instant::now();
    let (pos, checked, atoms, big) = check(game, &c.v);
    let audit = when.elapsed().as_nanos();
    if let Some(b) = x.next() {
        let margin: u64 = b.parse().unwrap();
        let allowance: usize = x.next().map_or(150000, |q| q.parse().unwrap());
        if allowance > 150000 || margin > 2 * ONE {
            return Err("witness limit");
        }
        let at = Instant::now();
        let mut z = Trace {
            guide: &c,
            known: HashMap::default(),
            pending: HashMap::default(),
            work: 0,
            rows: 0,
            cycles: 0,
            cutoff: 0,
            margin,
            allowance,
        };
        let best = z.cost(s, 0);
        assert!(z.pending.is_empty());
        let (count, pi) = if best == INF {
            (0, String::new())
        } else {
            z.emit(s)
        };
        let ms = at.elapsed().as_nanos();
        return Ok(format!("{ONE} {lo} {best} {} {} {pos} {checked} {atoms} {ns} {audit} {} {} {} {} {ms} {count}{pi}",c.v.len(),c.cuts,z.work,z.rows,z.cycles,z.cutoff));
    }
    Ok(format!(
        "{ONE} {lo} {} {} {} {} {} {pos} {checked} {atoms} {big} {ns} {audit}{trend}",
        c.v.len(),
        c.moves,
        c.rows,
        c.cuts,
        c.skips
    ))
}

// Look for a real competing policy. Infinite or cyclic replies cannot
// support a finite offer. Only complete DAGs are used as witnesses.
const INF: u64 = u64::MAX;
struct Trace<'a> {
    guide: &'a Grow<'a>,
    known: HashMap<State, (u64, u8)>,
    pending: HashMap<State, ()>,
    work: usize,
    rows: usize,
    cycles: usize,
    cutoff: usize,
    margin: u64,
    allowance: usize,
}
impl Trace<'_> {
    fn atoms(&self, m: Move) -> Option<(u64, Mass)> {
        if m.state.won() {
            return Some((1, vec![(m.state, 1)]));
        }
        if m.draw == 0 && m.state.x[FORK] == 0 {
            return Some((1, vec![(m.state, 1)]));
        }
        let w = self.guide;
        if generation_mass(&m).is_some_and(|n| n > w.cap as u64) {
            return None;
        }
        let view = generation_view(w.game, &m.state).expect("trace");
        let g = view.as_ref().unwrap_or(w.game);
        if DealTickets::new(g, m).is_some_and(|t| t.total() > 180000) {
            return None;
        }
        let (n, rows) = branches(g, m, false);
        assert!(n > 0 && rows.iter().map(|z| z.1).sum::<u64>() == n);
        if rows.len() > w.cap {
            return None;
        }
        Some((n, rows))
    }
    fn cost(&mut self, s: State, depth: u8) -> u64 {
        if s.won() {
            return 0;
        }
        if let Some(z) = self.known.get(&s) {
            return z.0;
        }
        if self.pending.contains_key(&s) {
            self.cycles += 1;
            return INF;
        }
        if depth >= 72 || self.work >= self.allowance || self.rows >= self.allowance * 20 {
            self.cutoff += 1;
            return INF;
        }
        self.work += 1;
        self.pending.insert(s, ());
        let w = self.guide;
        let view = generation_view(w.game, &s).expect("trace menu");
        let g = view.as_ref().unwrap_or(w.game);
        let mut a = [0; 96];
        let n = legal(g, s, &mut a);
        let mut list = vec![];
        for &act in &a[..n] {
            if self.rows >= 20 * self.allowance {
                self.cutoff += 1;
                break;
            }
            let m = play(g, s, act);
            if let Some((den, atoms)) = self.atoms(m) {
                self.rows += atoms.len();
                let low = atoms
                    .iter()
                    .map(|(t, h)| u128::from(*h) * u128::from(w.probe(t)))
                    .sum::<u128>();
                let fee = u64::from(m.cost) * ONE;
                let estimate = fee + (low / u128::from(den)) as u64;
                let order = (estimate, !m.state.won(), m.cost, life(&m.state), act);
                list.push((order, fee, den, atoms));
            }
        }
        list.sort_by_key(|q| q.0);
        let mut best = INF;
        let mut act = 0;
        'candidate: for ((estimate, _, _, _, id), paid, den, rows) in list {
            if best < INF && estimate.saturating_add(self.margin) >= best {
                break;
            }
            if self.work >= self.allowance || self.rows >= 20 * self.allowance {
                self.cutoff += 1;
                break;
            }
            let mut sum = u128::from(paid) * u128::from(den);
            for (t, h) in rows {
                let p = self.cost(t, depth + 1);
                if p == INF {
                    continue 'candidate;
                }
                sum += u128::from(p) * u128::from(h);
                if sum >= u128::from(best) * u128::from(den) {
                    continue 'candidate;
                }
            }
            let rate = sum.div_ceil(u128::from(den)) as u64;
            if rate < best {
                best = rate;
                act = id
            }
            if best <= w.probe(&s).saturating_add(self.margin) {
                break;
            }
        }
        self.pending.remove(&s);
        if best < INF {
            assert!(w.probe(&s) <= best);
            self.known.insert(s, (best, act));
        }
        best
    }
    fn emit(&self, root: State) -> (usize, String) {
        use std::fmt::Write;
        let mut out = String::new();
        let mut stack = vec![root];
        let mut seen = HashMap::default();
        while let Some(s) = stack.pop() {
            if s.won() || seen.insert(s, ()).is_some() {
                continue;
            }
            let (upper, a) = self.known[&s];
            let game = self.guide.game;
            let view = generation_view(game, &s).expect("trace emit");
            let m = play(view.as_ref().unwrap_or(game), s, a);
            let (den, atoms) = self.atoms(m).unwrap();
            let mut total = u128::from(m.cost) * u128::from(ONE) * u128::from(den);
            for (t, h) in atoms {
                if !t.won() {
                    total += u128::from(self.known[&t].0) * u128::from(h);
                    stack.push(t)
                }
            }
            assert_eq!(total.div_ceil(u128::from(den)), u128::from(upper));
            write!(
                &mut out,
                " {a} {} {upper} {} {} {} {}",
                self.guide.probe(&s),
                s.h,
                s.b,
                s.r,
                s.x.iter().filter(|x| **x != 0).count()
            )
            .unwrap();
            for (j, &n) in s.x.iter().enumerate() {
                if n != 0 {
                    write!(&mut out, " {j} {n}").unwrap()
                }
            }
        }
        (seen.len(), out)
    }
}
