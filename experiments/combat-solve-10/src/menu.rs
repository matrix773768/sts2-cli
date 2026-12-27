use std::{cmp::Reverse, collections::BinaryHeap};
type HpList = [i32; 5];
fn hp10(s: State) -> HpList {
    HP.map(|j| s.x[j] as i32)
}
fn code10(s: State) -> u64 {
    use std::hash::{Hash, Hasher};
    let mut h = Fold::default();
    s.hash(&mut h);
    h.finish()
}
fn different(x: Front, y: Front) -> bool {
    x.m != y.m || x.spent != y.spent
}
#[derive(Clone, Copy)]
struct Request {
    source: usize,
    before: HpList,
    damage: HpList,
    cost: i32,
    next: Front,
    observation: u64,
}
fn guided(o: &Offer, signals: &[Request]) -> i32 {
    if signals.is_empty() || o.f.m.state.won() {
        return o.rank(0).0;
    }
    let h = hp10(o.f.m.state);
    let mut pressure = 0i64;
    for q in signals {
        let mut risk = 0;
        for j in 0..5 {
            let left = (h[j] - q.damage[j]).max(0);
            if left > 0 {
                risk += left * 27 + 135 + q.cost.min(20) * 56;
                if q.before[j] == 0 {
                    risk += 95
                }
            }
        }
        pressure += i64::from(risk);
    }
    (pressure / signals.len() as i64) as i32 + o.f.spent as i32 * 94 - o.setup * 31 + o.uses * 32
        - o.available * 97
        + o.attack * 41
}
// Open nodes, dominance table and complete moves remain resident between waves.
struct Pool10<'a> {
    g: &'a Game,
    s: State,
    pending: Vec<Offer>,
    heap: BinaryHeap<Reverse<(i32, usize)>>,
    seen: HashMap<State, u32>,
    ends: Vec<Offer>,
    which: HashMap<Move, usize>,
    nodes: usize,
    edges: usize,
    first_ns: u128,
    clock: Instant,
}
impl<'a> Pool10<'a> {
    fn new(g: &'a Game, s: State) -> Self {
        Self {
            g,
            s,
            pending: vec![],
            heap: BinaryHeap::new(),
            seen: HashMap::default(),
            ends: vec![],
            which: HashMap::default(),
            nodes: 0,
            edges: 0,
            first_ns: 0,
            clock: Instant::now(),
        }
    }
    fn extend(&mut self, target: usize, signals: &[Request]) {
        if !signals.is_empty() {
            let prior = std::mem::take(&mut self.heap);
            self.heap = prior
                .into_iter()
                .map(|Reverse((_, i))| Reverse((guided(&self.pending[i], signals), i)))
                .collect()
        }
        while self.nodes < target {
            let (s, path, len, spent) = if self.nodes == 0 {
                (self.s, 0u128, 0u8, 0u32)
            } else {
                let Some(Reverse((_, i))) = self.heap.pop() else {
                    break;
                };
                let f = self.pending[i].f;
                (f.m.state, f.path, f.len, f.spent)
            };
            if self.seen.get(&s).is_some_and(|&k| k <= spent) {
                continue;
            }
            self.seen.insert(s, spent);
            self.nodes += 1;
            let view = generation_view(self.g, &s).expect("view");
            let g = view.as_ref().unwrap_or(self.g);
            let mut moves = [0u8; 96];
            let n = legal(g, s, &mut moves);
            if n > 1 && moves[n - 1] == 0 {
                moves[..n].rotate_right(1)
            }
            for &a in &moves[..n] {
                self.edges += 1;
                let m = play(g, s, a);
                let f = Front {
                    m,
                    path: path | ((a as u128) << (len * 8)),
                    len: len + 1,
                    spent: spent + m.cost as u32,
                    turns: m.turn as u8,
                };
                let o = offer(g, &self.s, f, 2);
                if m.state.won()
                    || m.turn
                    || m.draw > 0
                    || m.state.x[FORK] != 0
                    || forced_only(&m.state)
                    || m.state.x[CHOICE] != 0
                {
                    if self.ends.is_empty() {
                        self.first_ns = self.clock.elapsed().as_nanos()
                    }
                    if let Some(&j) = self.which.get(&m) {
                        if o.rank(0) < self.ends[j].rank(0) {
                            self.ends[j] = o
                        }
                    } else {
                        self.which.insert(m, self.ends.len());
                        self.ends.push(o)
                    }
                } else if f.len < CAP && !self.seen.get(&m.state).is_some_and(|&v| v <= f.spent) {
                    self.heap
                        .push(Reverse((guided(&o, signals), self.pending.len())));
                    self.pending.push(o);
                }
            }
        }
    }
    fn next(&self, chosen: &[Front], signals: &[Request], offset: usize) -> Option<Front> {
        let k = chosen.len();
        let style = [0, 1, 2, 3, 4, 0, 5, 0][k % 8];
        self.ends
            .iter()
            .filter(|o| chosen.iter().all(|v| v.m != o.f.m))
            .min_by_key(|o| {
                let guard = if o.f.m.state.won() {
                    if o.f.spent == 0 {
                        0
                    } else {
                        1
                    }
                } else {
                    2
                };
                let reserve = match k {
                    1 => o.f.m.turn,
                    2 => !o.f.m.turn,
                    _ => false,
                };
                if signals.is_empty() || offset % 3 == 2 {
                    (guard, reserve, o.rank(style).0, o.rank(0))
                } else {
                    let r = if offset % 3 == 0 {
                        guided(o, signals)
                    } else {
                        let m = signals.iter().max_by_key(|q| q.cost).unwrap();
                        guided(o, std::slice::from_ref(m))
                    };
                    (guard, false, r, o.rank(0))
                }
            })
            .map(|o| o.f)
    }
    fn batch(&self, out: &mut Vec<Front>, count: usize, signals: &[Request]) {
        for k in 0..count {
            if out.iter().any(|a| a.spent == 0 && a.m.state.won()) {
                break;
            }
            let Some(f) = self.next(out, signals, k) else {
                break;
            };
            out.push(f);
        }
    }
}
#[derive(Default, Clone, Copy)]
struct Measure {
    initial: usize,
    initial_nodes: usize,
    initial_ends: usize,
    first_ns: u128,
    first_pool_ns: u128,
    nodes: usize,
    edges: usize,
    ends: usize,
    added: usize,
    new_ends: usize,
    extra_ns: u128,
    left: usize,
}
fn measure(z: &mut Measure, p: &Pool10, start: Instant, front: &[Front]) {
    z.initial = front.len();
    z.initial_nodes = p.nodes;
    z.initial_ends = p.ends.len();
    z.first_ns = p.first_ns;
    z.first_pool_ns = start.elapsed().as_nanos()
}
fn expand10(
    p: &mut Pool10,
    front: &mut Vec<Front>,
    total: usize,
    cap: usize,
    feedback: &[Request],
    z: &mut Measure,
) {
    let now = Instant::now();
    if !front.iter().any(|f| f.m.state.won() && f.spent == 0) && front.len() < total {
        p.extend(cap, feedback);
        p.batch(front, total - front.len(), feedback)
    }
    z.nodes = p.nodes;
    z.ends = p.ends.len();
    z.edges = p.edges;
    z.added = front.len() - z.initial;
    z.left = p.heap.len();
    z.new_ends = front[z.initial..]
        .iter()
        .filter(|f| p.which.get(&f.m).is_some_and(|&j| j >= z.initial_ends))
        .count();
    z.extra_ns = now.elapsed().as_nanos()
}
