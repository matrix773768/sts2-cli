use combat_math_engine::*;
mod cert;
mod lower;
mod roll;
mod tight;
use std::{
    collections::HashMap as Map,
    io::{self, BufRead, Write},
    time::Instant,
};
// Small keys only, HashMap still tests full key equality.
#[derive(Default)]
struct Fold(u64);
impl std::hash::Hasher for Fold {
    fn finish(&self) -> u64 {
        self.0
    }
    fn write(&mut self, b: &[u8]) {
        for x in b.chunks(8) {
            let mut a = [0; 8];
            a[..x.len()].copy_from_slice(x);
            self.0 =
                (self.0.rotate_left(9) ^ u64::from_le_bytes(a)).wrapping_mul(0x9e3779b97f4a7c15);
        }
    }
}
type HashMap<K, T> = Map<K, T, std::hash::BuildHasherDefault<Fold>>;
// A segment ends *at* the first draw, random event, turn change or kill.
// Only complete terminal paths contribute to the estimate.
fn life(s: &State) -> u32 {
    [0, 1, 2, 57].iter().map(|&k| s.x[k] as u32).sum()
}
#[derive(Clone, Copy)]
struct Front {
    m: Move,
    spent: u32,
    path: u128,
    len: u8,
    turns: u8,
}
impl Front {
    fn rank(&self, r: u32) -> (u32, u32, u128) {
        (
            self.spent * 10 + life(&self.m.state) * r,
            self.spent,
            self.path,
        )
    }
}
#[derive(Default)]
struct Counts {
    nodes: u64,
    edges: u64,
    hits: u64,
    fast: u64,
    barriers: u64,
    truncated: u64,
    discarded: u64,
    rows: u64,
    drawn: u64,
    depth: u8,
    turns: u8,
    closed: u64,
    open: u64,
    peaks: u64,
    guards: u64,
    generated: u64,
    menus: u64,
    expanded: u64,
    support: u64,
    options: u64,
    reused: u64,
    roots: u64,
    sources: u64,
}
struct Search<'a> {
    g: &'a Game,
    mode: u8,
    c: Counts,
    width: usize,
    picks: usize,
    shift: u64,
    seen: HashMap<(State, u8), u32>,
    cut: u64,
    limit: u64,
    queue: Vec<Front>,
    best: u32,
}
const MAX: u32 = u32::MAX;
fn select(v: &mut [Front], n: usize, root: bool) -> Vec<Front> {
    if v.len() <= n {
        return v.to_vec();
    }
    // Stable on insertion ties. Include both ends of the cost-damage tradeoff
    // and reserve a reveal and a turn boundary when available.
    let mut out = Vec::new();
    let mut tail = v;
    for i in 0..n {
        let scale = [5, 2, 11, 4, 6, 3][i % 6];
        let k = tail
            .iter()
            .enumerate()
            .min_by_key(|(_, r)| {
                let less = match i {
                    0 => r.m.turn,
                    1 => !r.m.turn,
                    _ => false,
                };
                (less, r.rank(scale))
            })
            .unwrap()
            .0;
        tail.swap(0, k);
        out.push(tail[0]);
        tail = &mut tail[1..]
    }
    if root {
        out.sort_by_key(|r| r.path)
    }
    out
}
// No state is shared across separate quotes. The local transposition
// table only discards an identical state reached for no less paid damage.
impl Search<'_> {
    fn visit(&mut self, s: State, spent: u32, path: u128, len: u8, turns: u8, root: bool) {
        if spent >= self.best {
            return;
        }
        if self.c.edges >= self.limit || self.c.nodes >= self.cut || len == 16 {
            self.c.truncated += 1;
            return;
        }
        if self.mode != 3 {
            if let Some(v) = self.seen.get(&(s, len)) {
                if *v <= spent {
                    self.c.hits += 1;
                    if !self.g.razor && s.x[136] > 0 && s.x[CHOICE] != OFFER_CHOICE {
                        self.c.reused += 1;
                    }
                    return;
                }
            }
            self.seen.insert((s, len), spent);
        }
        self.c.nodes += 1;
        let mut a = [0; 96];
        let view = generation_view(self.g, &s).expect("valid child");
        let g = view.as_ref().unwrap_or(self.g);
        let n = legal(g, s, &mut a);
        let hot = self.mode != 0 && simple2(g, &s);
        self.c.guards += hot as u64;
        for &act in a[..n].iter().rev() {
            if self.c.edges >= self.limit {
                self.c.truncated += 1;
                return;
            }
            self.c.edges += 1;
            let m = if active(g, &s, hot, act) {
                self.c.fast += 1;
                let m = crate::hot(g, s, act);
                if self.mode == 2 {
                    same_move(m, play(g, s, act))
                }
                m
            } else {
                play(g, s, act)
            };
            if generation_mass(&m).is_some() {
                self.c.sources += 1;
            }
            if (98..=101).contains(&act) {
                self.c.options += 1;
            }
            let q = spent + m.cost as u32;
            if q >= self.best {
                continue;
            }
            let word = path | ((act as u128) << (len * 8));
            let t = turns + u8::from(m.turn);
            if m.state.won() {
                self.best = q;
                self.c.closed += 1;
                if root {
                    self.queue.push(Front {
                        m,
                        spent: q,
                        path: word,
                        len: len + 1,
                        turns: t,
                    })
                }
            } else if m.turn || m.draw != 0 || m.state.x[FORK] != 0 {
                if t < 16 {
                    self.queue.push(Front {
                        m,
                        spent: q,
                        path: word,
                        len: len + 1,
                        turns: t,
                    })
                } else {
                    self.c.truncated += 1
                }
            } else {
                self.visit(m.state, q, word, len + 1, t, root)
            }
        }
    }
    fn chance(&mut self, m: Move, n: usize) -> (u64, Mass, u64, u64) {
        if let Some(d) = generation_mass(&m) {
            // One representative per contiguous equal-size stratum. Only the
            // public generation law and the fixed offset enter sampling.
            let n = (n as u64).min(d);
            assert!(n > 0);
            self.c.generated += 1;
            self.c.menus += u64::from(d == MENU_COUNT || d == POWER_MENU_COUNT);
            self.c.expanded += n;
            self.c.support += d;
            self.c.barriers += 1;
            self.c.rows += d;
            self.c.drawn += n;
            self.c.peaks = self.c.peaks.max(d);
            let rows = (0..n)
                .map(|j| {
                    let lo = d * j / n;
                    let hi = d * (j + 1) / n;
                    // Q is a separate rank packet. Direct pulls and all one-ticket
                    // continuations retain their default midpoint under Q.
                    let ticket = if self.shift >= 1_000_000_000 {
                        if n == 3 && d != 33 {
                            ((self.shift - 1_000_000_000) >> (j * 16)) & 65535
                        } else {
                            lo + (hi - lo) / 2
                        }
                    } else {
                        lo + ((hi - lo) / 2 + self.shift) % (hi - lo)
                    };
                    (
                        reveal_generation(self.g, m, ticket).expect("admitted result"),
                        hi - lo,
                    )
                })
                .collect();
            return (d, rows, d - n, d);
        }
        let view = generation_view(self.g, &m.state).expect("valid child");
        let (d, rows) = branches(view.as_ref().unwrap_or(self.g), m, false);
        self.c.barriers += 1;
        self.c.rows += rows.len() as u64;
        self.c.peaks = self.c.peaks.max(rows.len() as u64);
        assert!(d > 0 && rows.iter().map(|x| x.1).sum::<u64>() == d);
        if rows.len() <= n {
            self.c.drawn += rows.len() as u64;
            return (d, rows, 0, d);
        }
        // Midpoints in the deterministic order of the count expansion.
        let mut out = Vec::new();
        let mut p = 0;
        let mut unseen = d;
        for (s, w) in rows {
            let mut a = 0;
            for j in 0..n {
                let i = (((2 * j + 1) as u128 * d as u128) / (2 * n) as u128) as u64;
                if p <= i && i < p + w {
                    a += 1
                }
            }
            if a != 0 {
                unseen -= w;
                out.push((s, a))
            }
            p += w;
        }
        self.c.drawn += out.len() as u64;
        (n as u64, out, unseen, d)
    }
    fn beam(&mut self, s: State, t: u8, allowance: u64) -> u32 {
        if s.won() {
            return 0;
        }
        self.best = MAX;
        self.limit = self.c.edges + allowance;
        let mut fringe = vec![(s, 0, t)];
        for depth in 1..=36 {
            if fringe.is_empty() || self.best == 0 || self.c.edges >= self.limit {
                break;
            }
            self.c.depth = self.c.depth.max(depth);
            self.seen.clear();
            self.queue.clear();
            for (v, y, turns) in fringe.drain(..) {
                self.c.turns = self.c.turns.max(turns);
                self.cut = self.c.nodes + 256;
                // Fixed turn in a local equivalence class. No off-by-one reuse.
                self.seen.clear();
                self.visit(v, y, 0, 0, turns, false);
            }
            if self.best == 0 {
                break;
            }
            let best = self.best;
            self.queue.retain(|r| r.spent < best);
            let chosen = select(&mut self.queue, self.width * 3, false);
            self.c.discarded += (self.queue.len() - chosen.len()) as u64;
            for r in chosen {
                let (_, mass, _, _) = self.chance(r.m, 1);
                let v = mass[0].0;
                if v.won() {
                    self.best = self.best.min(r.spent);
                    self.c.closed += 1;
                    continue;
                }
                if fringe
                    .iter()
                    .any(|&(x, y, t)| x == v && y <= r.spent && t <= r.turns)
                {
                    continue;
                }
                if fringe.len() < self.width {
                    fringe.push((v, r.spent, r.turns))
                } else {
                    self.c.discarded += 1;
                    break;
                }
            }
        }
        if self.best == MAX {
            self.c.open += 1
        }
        self.best
    }
    fn search(&mut self, s: State) -> Result5<(Front, f64, u64, u64, Mass)> {
        self.cut = 1400;
        self.limit = 12000;
        self.visit(s, 0, 0, 0, 0, true);
        let mut best = self.best as f64;
        let mut choice = self
            .queue
            .iter()
            .find(|r| r.m.state.won() && r.spent == self.best)
            .map(|&v| (v, best, 0, 1, vec![]));
        self.queue
            .retain(|v| !v.m.state.won() && v.spent < self.best);
        let n = if life(&s) <= 14 && self.queue.len() <= 16 {
            16
        } else {
            7
        };
        let source = self
            .queue
            .iter()
            .filter(|r| generation_mass(&r.m).is_some())
            .min_by_key(|r| r.rank(5))
            .copied();
        let mut candidates = select(&mut self.queue, n, true);
        // Keep one generating prefix inside, never on top of, the old cap.
        if let Some(v) = source {
            if !candidates.iter().any(|p| generation_mass(&p.m).is_some()) {
                *candidates.last_mut().unwrap() = v;
                candidates.sort_by_key(|p| p.path);
            }
        }
        self.c.roots = candidates.len() as u64;
        self.c.discarded += (self.queue.len() - candidates.len()) as u64;
        for r in candidates {
            if r.spent as f64 >= best {
                continue;
            }
            let (den, mass, missing, total) = self.chance(r.m, self.picks);
            let mut price = 0u64;
            let mut valid = true;
            for &(x, w) in &mass {
                let q = self.beam(x, r.turns, 34000);
                if q == MAX {
                    valid = false;
                    break;
                }
                price += w * q as u64
            }
            if !valid {
                continue;
            }
            let value = r.spent as f64 + price as f64 / den as f64;
            if value < best {
                best = value;
                choice = Some((r, value, missing, total, mass))
            }
        }
        choice.ok_or("no-terminal")
    }
}
fn plan(g: &Game, s: State, x: &mut Tokens) -> Result5<String> {
    let mode = num(x);
    let width = num(x);
    let picks = num(x);
    let mut b = Search {
        g,
        mode,
        width,
        picks,
        shift: x.next().map_or(0, |v| v.parse().unwrap()),
        c: Counts::default(),
        seen: HashMap::default(),
        cut: 0,
        limit: 0,
        queue: Vec::new(),
        best: MAX,
    };
    reset_meter();
    let result = b.search(s);
    let c = b.c;
    let stats = format!(
        "{} {} {} {} {} {} {} {} {} {} {} {} {} {} {}",
        c.nodes,
        c.edges,
        c.fast,
        c.hits,
        c.barriers,
        c.rows,
        c.drawn,
        c.truncated,
        c.discarded,
        c.depth,
        c.turns,
        c.closed,
        c.open,
        c.peaks,
        c.guards
    );
    let stats = format!(
        "{} {} {} {} {} {} {} {} {stats}",
        c.generated, c.menus, c.expanded, c.support, c.options, c.reused, c.roots, c.sources
    );
    if let Ok((r, val, miss, total, support)) = result {
        let mut out = format!("{stats} {} {} {val} {miss} {total}", r.path, r.len);
        for (s, _) in support {
            out.push_str(&format!(" {}", write_state(s)))
        }
        Ok(out)
    } else {
        Ok(format!("{stats} open"))
    }
}
type Result5<T> = Result<T, &'static str>;
type Tokens<'a> = std::str::SplitWhitespace<'a>;
fn num<T: std::str::FromStr>(input: &mut Tokens) -> T {
    input.next().unwrap().parse().ok().unwrap()
}
fn read_state(input: &mut Tokens) -> State {
    let mut s = State {
        h: num(input),
        b: num(input),
        r: num(input),
        x: [0; KEYS],
    };
    for x in &mut s.x {
        *x = num(input)
    }
    s
}
fn write_state(s: State) -> String {
    let mut text = format!("{} {} {}", s.h, s.b, s.r);
    for x in s.x {
        text.push_str(&format!(" {x}"))
    }
    text
}
fn load_game(input: &mut Tokens) -> Game {
    let mut game = Game {
        enemy: num(input),
        n: num(input),
        strikes: num(input),
        ..Default::default()
    };
    if game.n > TYPES {
        game.razor = true;
        game.n -= TYPES
    }
    for j in 0..game.n {
        game.cards[j] = Card {
            kind: num(input),
            up: num(input),
            energy: num(input),
            hit: num(input),
            block: num(input),
            target: num(input),
        }
    }
    for j in 0..game.n {
        if (236..252).contains(&game.cards[j].kind) {
            let k = usize::from(game.cards[j].kind - 236);
            assert!(!game.razor && k < j && game.bins[k] == 0);
            game.cards[j].kind = game.cards[k].kind;
            assert_eq!(game.cards[j], game.cards[k]);
            game.bins[j] = 129 + k as u8;
        } else if (220..236).contains(&game.cards[j].kind) {
            let k = usize::from(game.cards[j].kind - 220);
            assert!(!game.razor && k < j && game.bins[k] == 0);
            game.cards[j].kind = game.cards[k].kind;
            assert_eq!(game.cards[j], game.cards[k]);
            game.bins[j] = 1 + k as u8;
        }
    }
    if game.razor {
        for j in 0..game.n {
            game.plus[j] = Card {
                kind: num(input),
                up: num(input),
                energy: num(input),
                hit: num(input),
                block: num(input),
                target: num(input),
            };
            game.bins[j] = num(input)
        }
    }
    game
}
fn query(data: &str) -> Result5<String> {
    let mut x = data.split_whitespace();
    let cmd = x.next().unwrap();
    let game = load_game(&mut x);
    let s = read_state(&mut x);
    game.check_table(SCHEMA).map_err(|_| "unsupported-table")?;
    if cmd == "identity" {
        return Ok(SCHEMA.to_string());
    }
    if cmd == "meters" {
        return Ok(event_counts()
            .into_iter()
            .map(|n| n.to_string())
            .collect::<Vec<_>>()
            .join(" "));
    }
    if cmd == "testqueue" {
        return Ok(u8::from(
            game.cards[..game.n]
                .iter()
                .all(|&c| matches!(c.kind, 40 | 99) || can_collect(c)),
        )
        .to_string());
    }
    if cmd == "testforce" {
        return Ok(u8::from(
            game.cards[..game.n]
                .iter()
                .all(|&c| c.hit == 0 || can_force(c)),
        )
        .to_string());
    }
    if cmd == "pool" || cmd == "power" {
        let table = if cmd == "power" {
            power_capacity(&game).map_err(|_| "capacity")?;
            &POWERS[..]
        } else {
            generation_capacity(&game).map_err(|_| "capacity")?;
            &ATTACKS[..]
        };
        return Ok(table
            .iter()
            .map(|c| {
                format!(
                    "{} {} {} {} {} {}",
                    c.kind, c.up, c.energy, c.hit, c.block, c.target
                )
            })
            .collect::<Vec<_>>()
            .join(" "));
    }
    if cmd == "bench" {
        let view = generation_view(&game, &s).map_err(|_| "binding")?;
        return bench(view.as_ref().unwrap_or(&game), s, &mut x);
    }
    if cmd == "uses" {
        return Ok(recipe_counts()
            .iter()
            .enumerate()
            .filter(|(_, n)| **n > 0)
            .map(|(i, n)| format!("{i} {n}"))
            .collect::<Vec<_>>()
            .join(" "));
    }
    if cmd == "tight" {
        return tight::run(&game, s, &mut x);
    }
    if cmd == "lower" {
        return lower::solve(&game, s, &mut x);
    }
    if cmd == "cert" {
        return cert::check(&game, s, &mut x);
    }
    if cmd == "greedy" {
        return roll::greedy(&game, s, &mut x);
    }
    if cmd == "sampled" {
        return roll::sampled(&game, s, &mut x);
    }
    if cmd == "dispatch" {
        return roll::dispatch(&game, s, &mut x);
    }
    if cmd == "plan" {
        return plan(&game, s, &mut x);
    }

    let game = generation_view(&game, &s)
        .map_err(|_| "binding")?
        .unwrap_or(game);
    let mut m1 = [0; 96];
    let mut m2 = [0; 96];
    let n = legal(&game, s, &mut m1);
    let q = auditor_menu(&game, s, &mut m2);
    m1[..n].sort();
    m2[..q].sort();
    assert_eq!(m1[..n], m2[..q]);
    if cmd == "menu" {
        return Ok(m1[..n]
            .iter()
            .map(|v| v.to_string())
            .collect::<Vec<_>>()
            .join(" "));
    }
    if cmd == "charge" {
        let a = num(&mut x);
        if !m1[..n].contains(&a) {
            return Err("illegal");
        }
        let m = play(&game, s, a);
        return Ok(format!("{} {}", m.cost, m.turn as u8));
    }
    if cmd == "route" {
        let a = num(&mut x);
        assert!(m1[..n].contains(&a));
        return Ok(u8::from(active(&game, &s, simple2(&game, &s), a)).to_string());
    }
    if cmd == "offer" {
        let a = num(&mut x);
        if !m1[..n].contains(&a) {
            return Err("illegal");
        }
        let m = play(&game, s, a);
        let den = generation_mass(&m).ok_or("wrong-source")?;
        if den != MENU_COUNT && den != POWER_MENU_COUNT {
            return Err("wrong-source");
        }
        let ids = [num(&mut x), num(&mut x), num(&mut x)];
        let ticket = if den == MENU_COUNT {
            offer_rank(ids)
        } else {
            power_rank(ids)
        }
        .map_err(|_| "bad-observation")?;
        let state = reveal_generation(&game, m, ticket).map_err(|_| "unable-to-resume")?;
        return Ok(format!("{} {} {}", ticket, den, write_state(state)));
    }
    if cmd == "rankcheck" {
        let (mut n_edges, mut n_tickets, mut n_rows, mut other, mut big) = (0u64, 0, 0, 0, 0);
        for &a in &m1[..n] {
            let m = play(&game, s, a);
            if let Some(law) = DealTickets::new(&game, m) {
                if law.total() > 100000 {
                    big += 1;
                    continue;
                }
                let (d, v) = branches(&game, m, true);
                assert_eq!(d, law.total());
                let mut freq = HashMap::<State, u64>::default();
                for (state, w) in v {
                    *freq.entry(state).or_default() += w
                }
                n_rows += freq.len();
                let mut left = freq.clone();
                for q in 0..d {
                    let (state, w) = law.resolve(&game, q);
                    assert!(freq[&state] >= w);
                    *left.get_mut(&state).unwrap() -= 1;
                }
                assert!(left.values().all(|v| *v == 0));
                n_edges += 1;
                n_tickets += d;
            } else if m.draw > 0 || m.state.x[FORK] != 0 {
                other += 1
            }
        }
        return Ok(format!("{n_edges} {n_tickets} {n_rows} {other} {big}"));
    }
    if cmd == "observed" {
        // Online only, after the observation arrived. Never remove probability
        // mass from the denominator. 'step' remains the independent full replay.
        let a = num(&mut x);
        if !m1[..n].contains(&a) {
            return Err("illegal");
        }
        let hand: u128 = num(&mut x);
        let bag: u128 = num(&mut x);
        let discard: u128 = num(&mut x);
        let m = play(&game, s, a);
        if generation_mass(&m).is_some() {
            return Ok("full".into());
        }
        let (d, opts) = branches(&game, m, false);
        if opts
            .iter()
            .any(|(z, _)| z.x[135] != 0 || z.x[STAMPEDE] == 2 || z.x[ROLL_PENDING] != 0)
        {
            return Ok("full".into());
        }
        let mut w0 = 0u64;
        let mut cnt = 0;
        let mut out = String::new();
        for (u, w) in opts {
            w0 = w0.checked_add(w).expect("mass");
            if u.h == hand && u.b == bag && u.r == discard {
                cnt += 1;
                out.push_str(&format!(" {w} {}", write_state(u)))
            }
        }
        assert_eq!(w0, d);
        return Ok(format!("{} {d} {cnt}{out}", m.cost));
    }
    if cmd == "step" {
        let a = num(&mut x);
        if !m1[..n].contains(&a) {
            return Err("illegal");
        }
        reset_meter();
        let m = play(&game, s, a);
        if matches!(m.state.x[FORK], OFFER_FORK | POWER_FORK) {
            return Err("supply-observed-menu");
        }
        let (d, mut opts) = branches(&game, m, false);
        let (d2, mut other) = branches(&game, m, true);
        opts.sort_by_key(|y| (y.0.x, y.0.h, y.0.r, y.0.b));
        other.sort_by_key(|y| (y.0.x, y.0.h, y.0.r, y.0.b));
        assert_eq!(d, d2);
        assert_eq!(opts, other);
        let mut v = format!(
            "{} {} {} {} {}",
            m.cost,
            m.draw,
            u8::from(m.turn),
            d,
            opts.len()
        );
        for (u, w) in opts {
            v.push_str(&format!(" {w} {}", write_state(u)))
        }
        return Ok(v);
    }
    Err("bad-command")
}
fn main() {
    for line in io::stdin().lock().lines() {
        match query(&line.unwrap()) {
            Ok(text) => println!("{text}"),
            Err(e) => println!("stop {e}"),
        }
        io::stdout().flush().unwrap()
    }
}

fn bench(g: &Game, s: State, x: &mut Tokens) -> Result5<String> {
    use std::hint::black_box;
    let a = num(x);
    let reps: usize = num(x);
    if !(1..=100_000).contains(&reps) {
        return Err("limit");
    }
    let mut buf = [0; 96];
    let count = legal(g, s, &mut buf);
    if !buf[..count].contains(&a) {
        return Err("illegal");
    }
    let mut map = HashMap::default();
    map.insert((s, 0u8), 1u32);
    let m = play(g, s, a);
    let many = |f: &mut dyn FnMut(), n: usize| {
        let t = Instant::now();
        for _ in 0..n {
            f()
        }
        t.elapsed().as_nanos() as f64 / n as f64
    };
    let copy = many(
        &mut || {
            black_box(*black_box(&s));
        },
        reps,
    );
    let menu = many(
        &mut || {
            black_box(legal(g, black_box(s), black_box(&mut buf)));
        },
        reps,
    );
    let step = many(
        &mut || {
            black_box(play(g, black_box(s), a));
        },
        reps,
    );
    let cache = many(
        &mut || {
            black_box(map.get(black_box(&(s, 0))));
        },
        reps,
    );
    let expand = many(
        &mut || {
            if let Some(d) = generation_mass(&m) {
                black_box(reveal_generation(g, black_box(m), d / 2).unwrap());
            } else {
                black_box(branches(g, black_box(m), false));
            }
        },
        (reps / 100).max(5),
    );
    Ok(format!("{copy} {menu} {step} {cache} {expand}"))
}
