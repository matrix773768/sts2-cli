use combat_math_engine::*;
use std::{
    collections::HashMap as Map,
    io::{self, BufRead, Write},
    time::Instant,
};

pub fn input(line: &str) -> (Game, State, Vec<u8>, usize, usize, usize, u8, u8) {
    let mut x = line.split_whitespace();
    let g = load_game(&mut x);
    let s = read_state(&mut x);
    g.check_table(SCHEMA).unwrap();
    assert_eq!(s.x[121], 0);
    let n: usize = num(&mut x);
    let path = (0..n).map(|_| num(&mut x)).collect();
    let out = (
        g,
        s,
        path,
        num(&mut x),
        num(&mut x),
        num(&mut x),
        num(&mut x),
        num(&mut x),
    );
    assert!(x.next().is_none());
    out
}
include!(concat!(env!("OUT_DIR"), "/wire.rs"));
#[allow(dead_code)]
mod proposals {
    include!(concat!(env!("OUT_DIR"), "/offer.rs"));
    pub fn cheap(g: &Game, s: State, style: u8) -> Option<Vec<u8>> {
        let mut p = Propose::new(g, s);
        p.style = style;
        let f = p.greedy(s, 180)?;
        Some(f.path.to_le_bytes()[..f.len as usize].to_vec())
    }
    pub fn strong(g: &Game, s: State) -> Option<Vec<u8>> {
        let r = dispatch(g, s, &mut "56 256 180 107 212".split_whitespace()).ok()?;
        let mut x = r.split_whitespace();
        let bits: u128 = num(&mut x);
        let n: usize = num(&mut x);
        Some(bits.to_le_bytes()[..n].to_vec())
    }
}
mod cover;
mod funds;
mod symbol;
mod verify;
use cover::{partition, Split};
const HP: u64 = 1_000_000_000;
const TOL: u64 = 2 * HP;
const INF: u64 = u64::MAX;

fn advance(g: &Game, mut s: State, p: &[u8], cold: bool) -> (Move, u64) {
    let mut paid = 0;
    for (i, &a) in p.iter().enumerate() {
        let view = generation_view(g, &s).unwrap();
        let here = view.as_ref().unwrap_or(g);
        let mut b = [0; 96];
        let n = if cold {
            auditor_menu(here, s, &mut b)
        } else {
            legal(here, s, &mut b)
        };
        assert!(b[..n].contains(&a));
        let m = play(here, s, a);
        paid += u64::from(m.cost);
        if i + 1 == p.len() {
            return (m, paid);
        }
        assert!(!m.turn && m.draw == 0 && m.state.x[FORK] == 0 && !m.state.won());
        s = m.state
    }
    panic!("empty action")
}

#[derive(Clone)]
struct Node {
    s: State,
    path: Vec<u8>,
    paid: u64,
    den: u64,
    edges: Vec<(usize, u64)>,
    rules: std::rc::Rc<Vec<cover::Rule>>,
    upper: u64,
    raw: u64,
    bank: u64,
}
impl Node {
    fn sum(&self, arena: &[Node], tight: bool) -> u64 {
        let mut total = 0u128;
        for &(j, w) in &self.edges {
            total += u128::from(w) * u128::from(if tight { arena[j].upper } else { arena[j].raw });
        }
        for r in self.rules.iter() {
            let base = u64::from(r.base) * r.count;
            let cost = if tight {
                base.checked_sub(r.refunds).unwrap()
            } else {
                base
            };
            total += u128::from(cost) * u128::from(HP);
        }
        self.paid * HP + u64::try_from(total.div_ceil(u128::from(self.den))).unwrap()
    }
}
struct Plan<'a> {
    g: &'a Game,
    limit: usize,
    level: u8,
    style: u8,
    memo: HashMap<(State, u64), usize>,
    active: HashMap<State, ()>,
    arena: Vec<Node>,
    work: usize,
    rows: usize,
    rules: usize,
    cycles: usize,
    cut: usize,
}
impl<'a> Plan<'a> {
    fn new(g: &'a Game, limit: usize, level: u8, style: u8) -> Self {
        Self {
            g,
            limit,
            level,
            style,
            memo: HashMap::default(),
            active: HashMap::default(),
            arena: vec![],
            work: 0,
            rows: 0,
            rules: 0,
            cycles: 0,
            cut: 0,
        }
    }
    fn insert(&mut self, mut v: Node) -> usize {
        let n = self.arena.len();
        v.raw = v.sum(&self.arena, false);
        v.upper = v.sum(&self.arena, true);
        assert!(v.upper <= v.raw);
        self.arena.push(v);
        n
    }
    fn quote(&mut self, s: State, depth: u8, bank: u64) -> Option<usize> {
        if let Some(&j) = self.memo.get(&(s, bank)) {
            return Some(j);
        }
        if self.active.contains_key(&s) {
            self.cycles += 1;
            return None;
        }
        if depth >= 52 || self.work >= self.limit || self.rows > self.limit * 32 {
            self.cut += 1;
            return None;
        }
        self.active.insert(s, ());
        let Some(path) = proposals::cheap(self.g, s, self.style) else {
            self.active.remove(&s);
            return None;
        };
        let v = self.extend(s, path, self.level, depth, bank);
        self.active.remove(&s);
        if let Some(j) = v {
            self.memo.insert((s, bank), j);
        }
        v
    }
    fn extend(
        &mut self,
        s: State,
        path: Vec<u8>,
        level: u8,
        depth: u8,
        bank: u64,
    ) -> Option<usize> {
        self.work += 1;
        let (m, paid) = advance(self.g, s, &path, false);
        let split = if m.state.won() {
            Split {
                den: 1,
                rows: vec![],
                rules: vec![],
            }
        } else {
            if generation_mass(&m).is_some_and(|z| z > 4096) {
                self.cut += 1;
                return None;
            }
            let view = generation_view(self.g, &m.state).unwrap();
            let g = view.as_ref().unwrap_or(self.g);
            if DealTickets::new(g, m).is_some_and(|t| t.total() > 180000) {
                self.cut += 1;
                return None;
            }
            partition(g, m, level, bank)
        };
        self.rows += split.rows.len();
        self.rules += split.rules.len();
        if split.rows.len() > 4096 || self.rows > self.limit * 32 {
            self.cut += 1;
            return None;
        }
        let next = if self.level >= 3 {
            funds::remaining(&split, bank)
        } else {
            0
        };
        let mut edges = vec![];
        for (y, w) in split.rows {
            if !y.won() {
                let id = self.quote(y, depth + 1, next)?;
                edges.push((id, w))
            }
        }
        Some(self.insert(Node {
            s,
            path,
            paid,
            den: split.den,
            edges,
            rules: std::rc::Rc::new(split.rules),
            upper: 0,
            raw: 0,
            bank,
        }))
    }
}
fn solve(line: &str) {
    let (g, s, path, cap, budget, improve, level, style) = input(line);
    assert!((1..=75000).contains(&cap) && budget <= 190000 && improve <= 256 && level <= 3);
    let at = Instant::now();
    let mut p = Plan::new(&g, cap, level, style);
    let first = p.extend(s, path, level, 0, if level == 3 { HP / 2 } else { 0 });
    let elapsed = at.elapsed().as_nanos();
    println!(
        "plan {} {} {} {} {} {} {} {}",
        p.work,
        p.rows,
        p.rules,
        p.cycles,
        p.cut,
        elapsed,
        first.map_or(INF, |j| p.arena[j].raw),
        first.map_or(INF, |j| p.arena[j].upper)
    );
    if let Some(j) = first {
        let report = funds::allocate(&mut p, j, budget, improve);
        verify::check(
            &p,
            j,
            &report,
            std::env::args().nth(1).as_deref() == Some("--compact"),
        )
    }
    println!("end");
    io::stdout().flush().unwrap()
}
fn main() {
    for line in io::stdin().lock().lines() {
        solve(&line.unwrap())
    }
}

#[cfg(test)]
mod tests;
