//! Finite-work envelopes for the unbounded-life objective. Every chance sum
//! uses the rule denominator. Cuts carry [0,infinity], never a zero policy.
//! The upper action is a complete contingent witness when it is finite.
use super::*;
const UNIT: u64 = 1_000_000_000;
const INF: u64 = u64::MAX;
type Node = (State, u8, u8);
#[derive(Clone, Copy)]
struct Band {
    lo: u64,
    hi: u64,
    act: u8,
}
const ZERO: Band = Band {
    lo: 0,
    hi: 0,
    act: 0,
};
const CUT: Band = Band {
    lo: 0,
    hi: INF,
    act: 0,
};

struct Solver<'a> {
    g: &'a Game,
    cache: HashMap<Node, Band>,
    budget: u64,
    atoms: usize,
    nodes: u64,
    edges: u64,
    hits: u64,
    omitted: u64,
    stops: u64,
    rows: u64,
    skipped: u64,
    terminals: u64,
    limit: u64,
    spent: u64,
}
impl Solver<'_> {
    fn outcomes(&self, m: Move) -> Option<(u64, Mass)> {
        if m.draw == 0 && m.state.x[FORK] == 0 {
            return Some((1, vec![(m.state, 1)]));
        }
        if generation_mass(&m).is_some_and(|n| n > self.atoms as u64) {
            return None;
        }
        let view = generation_view(self.g, &m.state).ok()?;
        let g = view.as_ref().unwrap_or(self.g);
        if DealTickets::new(g, m).is_some_and(|d| d.total() > 500000) {
            return None;
        }
        let (d, v) = branches(g, m, false);
        assert!(d > 0 && v.iter().map(|p| p.1).sum::<u64>() == d && v.iter().all(|p| p.1 > 0));
        if v.len() > self.atoms {
            return None;
        }
        Some((d, v))
    }
    fn menu(&self, s: State) -> Vec<(u8, Move)> {
        let mut a = [0; 96];
        let view = generation_view(self.g, &s).expect("binding");
        let g = view.as_ref().unwrap_or(self.g);
        let n = legal(g, s, &mut a);
        let mut list = a[..n]
            .iter()
            .map(|&i| (i, play(g, s, i)))
            .collect::<Vec<_>>();
        list.sort_by_key(|&(i, m)| {
            (
                !m.state.won(),
                m.cost,
                m.turn,
                m.draw != 0,
                m.state.x[FORK] != 0,
                [0, 1, 2, 57, EXTRA_HP]
                    .iter()
                    .map(|&j| m.state.x[j] as u32)
                    .sum::<u32>(),
                i,
            )
        });
        list
    }
    fn solve(&mut self, node: Node) -> Band {
        let (s, steps, turns) = node;
        assert_eq!(s.x[121], 0);
        if s.won() {
            self.terminals += 1;
            return ZERO;
        }
        if steps == 0 {
            self.stops += 1;
            return CUT;
        }
        if let Some(q) = self.cache.get(&node) {
            self.hits += 1;
            return *q;
        }
        if self.nodes >= self.budget || self.spent >= self.limit {
            self.stops += 1;
            return CUT;
        }
        self.nodes += 1;
        let list = self.menu(s);
        assert!(!list.is_empty());
        let mut z = Band {
            lo: INF,
            hi: INF,
            act: 0,
        };
        for (i, m) in list {
            self.edges += 1;
            let pay = m.cost as u64 * UNIT;
            // The untried continuation has nonnegative payment, even on a cycle.
            if pay >= z.hi {
                self.skipped += 1;
                continue;
            }
            let mut lower = pay;
            let mut upper = INF;
            if m.state.won() {
                self.terminals += 1;
                upper = pay
            } else if m.turn && turns == 0 || steps <= 1 || self.spent >= self.limit {
                self.stops += 1
            } else if let Some((d, v)) = self.outcomes(m) {
                let mut l = 0u128;
                let mut h = 0u128;
                let mut open = false;
                self.rows += v.len() as u64;
                self.spent += v.len() as u64;
                for (s, w) in v {
                    let q = self.solve((s, steps - 1, turns - u8::from(m.turn)));
                    l += w as u128 * q.lo as u128;
                    if q.hi == INF {
                        open = true
                    } else {
                        h += w as u128 * q.hi as u128
                    }
                    // Unvisited outcomes remain in the denominator. A partial
                    // lower expectation can already rule out this upper action.
                    if z.hi < INF && l >= (z.hi - pay) as u128 * d as u128 {
                        open = true;
                        self.skipped += 1;
                        break;
                    }
                }
                lower += (l / d as u128) as u64;
                if !open {
                    upper = pay + h.div_ceil(d as u128) as u64
                }
            } else {
                self.omitted += 1
            }
            z.lo = z.lo.min(lower);
            if upper < z.hi {
                z.hi = upper;
                z.act = i
            }
            if z.hi == 0 {
                z.lo = 0;
                break;
            }
        }
        assert!(z.lo <= z.hi && z.lo != INF);
        self.cache.insert(node, z);
        z
    }
    fn emit(&self, node: Node, seen: &mut HashMap<Node, ()>, out: &mut String) {
        let (s, steps, turns) = node;
        if s.won() || seen.insert(node, ()).is_some() {
            return;
        }
        let q = self.cache[&node];
        assert!(q.hi < INF);
        let m = self.menu(s).into_iter().find(|v| v.0 == q.act).unwrap().1;
        let elems = s.x.iter().filter(|x| **x != 0).count();
        out.push_str(&format!(
            " {steps} {turns} {} {} {} {} {} {} {elems}",
            q.act, q.lo, q.hi, s.h, s.b, s.r
        ));
        for (j, &x) in s.x.iter().enumerate() {
            if x != 0 {
                out.push_str(&format!(" {j} {x}"))
            }
        }
        if m.state.won() {
            assert_eq!(q.hi, m.cost as u64 * UNIT);
            return;
        }
        let (d, v) = self.outcomes(m).unwrap();
        let mut sum = 0;
        for (s, w) in v {
            let child = (s, steps - 1, turns - u8::from(m.turn));
            if !s.won() {
                sum += w as u128 * self.cache[&child].hi as u128;
                self.emit(child, seen, out)
            }
        }
        assert_eq!(q.hi, m.cost as u64 * UNIT + sum.div_ceil(d as u128) as u64)
    }
}
pub(super) fn check(g: &Game, s: State, x: &mut Tokens) -> Result5<String> {
    if s.x[121] != 0 {
        return Err("bounded-life");
    }
    let steps: u8 = num(x);
    let turns: u8 = num(x);
    let budget: u64 = num(x);
    let atoms: usize = num(x);
    let witness: u8 = num(x);
    if steps > 40 || turns > 6 || budget > 160000 || atoms > 8192 {
        return Err("budget");
    }
    let mut dp = Solver {
        g,
        cache: HashMap::default(),
        budget,
        atoms,
        nodes: 0,
        edges: 0,
        hits: 0,
        omitted: 0,
        stops: 0,
        rows: 0,
        skipped: 0,
        terminals: 0,
        limit: budget * 22,
        spent: 0,
    };
    let root = (s, steps, turns);
    let z = dp.solve(root);
    let mut visited = HashMap::default();
    let mut graph = String::new();
    if z.hi < INF && witness != 0 {
        dp.emit(root, &mut visited, &mut graph);
    }
    let mut out = String::new();
    for v in [
        UNIT,
        z.lo,
        z.hi,
        z.act as u64,
        dp.nodes,
        dp.edges,
        dp.hits,
        dp.rows,
        dp.terminals,
        dp.stops,
        dp.omitted,
        dp.skipped,
        visited.len() as u64,
    ] {
        out.push_str(&format!("{v} "))
    }
    out.push_str(&graph);
    Ok(out)
}
