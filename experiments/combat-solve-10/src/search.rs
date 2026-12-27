include!("menu.rs");
include!("exact10.rs");
#[derive(Clone, Copy)]
struct Params {
    model: usize,
    k: usize,
    add: usize,
    open: usize,
    cap: usize,
    ask: usize,
    n: usize,
    d: usize,
    width: usize,
    inner: usize,
    eval: usize,
    salt: u64,
}
impl Params {
    fn read(x: &mut Tokens) -> Self {
        let v = Self {
            model: num(x),
            k: num(x),
            add: num(x),
            open: num(x),
            cap: num(x),
            ask: num(x),
            n: num(x),
            d: num(x),
            width: num(x),
            inner: num(x),
            eval: num(x),
            salt: num(x),
        };
        assert!(v.n > 0 && v.k > 0 && v.inner > 0 && v.open > 0 && v.d <= 2 && v.cap >= v.open);
        v
    }
}
#[derive(Default)]
struct Stats {
    trials: usize,
    cuts: usize,
    decisions: usize,
    revised: usize,
    inner_add: usize,
    inner_won: usize,
    net_calls: usize,
    net_ns: u128,
    walks: usize,
    actions: usize,
    turns: usize,
    events: usize,
    forced: usize,
    searches: usize,
}
struct Data10<'g> {
    p: Propose<'g>,
    net: &'g Net,
    c: Params,
    cheap: HashMap<State, Front>,
    plan: HashMap<(State, usize), Front>,
    stats: Stats,
    changes: Vec<(usize, u64, u128, u8)>,
}
impl<'g> Data10<'g> {
    fn new(g: &'g Game, s: State, net: &'g Net, c: Params) -> Self {
        Self {
            p: Propose::new(g, s),
            net,
            c,
            cheap: HashMap::default(),
            plan: HashMap::default(),
            stats: Stats::default(),
            changes: Vec::new(),
        }
    }
    fn price(&mut self, f: Front) -> i64 {
        let t = f.spent as i64 * 1000;
        if f.m.state.won() {
            return t;
        }
        let at = Instant::now();
        let v = features(self.p.game, f.m);
        let y = self.net.estimate(&v);
        self.stats.net_calls += 1;
        self.stats.net_ns += at.elapsed().as_nanos();
        t + y
    }
    fn default(&mut self, s: State) -> Option<Front> {
        if let Some(&f) = self.cheap.get(&s) {
            return Some(f);
        }
        let f = cheap10(&mut self.p, s)?;
        if self.cheap.len() < 24000 {
            self.cheap.insert(s, f);
        }
        Some(f)
    }
    fn reveal(&mut self, f: Front, r: &mut Stream) -> State {
        self.stats.walks += 1;
        self.stats.actions += f.len as usize;
        self.stats.turns += usize::from(f.m.turn);
        self.stats.events += usize::from(f.m.draw > 0 || f.m.state.x[FORK] != 0);
        draw(self.p.game, f.m, &mut self.p.w, r)
    }
    fn proceed(
        &mut self,
        mut f: Front,
        mut d: usize,
        idx: u64,
        salt: u64,
        neural: bool,
    ) -> Option<i64> {
        let mut r = stream(idx, salt, 12);
        let mut fee = 0i64;
        for _ in 0..64 {
            if d == 0 && neural {
                return Some(fee + self.price(f));
            }
            fee += f.spent as i64 * 1000;
            let s = self.reveal(f, &mut r);
            if s.won() {
                return Some(fee);
            }
            if d > 0 && !forced_only(&s) {
                if self.c.eval == 3 {
                    let menu = inventory(&mut self.p, s, self.c.width.saturating_sub(1), 180)?;
                    f = menu[0];
                    d -= usize::from(menu.len() > 1);
                    continue;
                }
                let (a, free) = self.decision(s, d)?;
                f = a;
                if free {
                    d -= 1;
                }
            } else {
                self.stats.forced += usize::from(forced_only(&s));
                f = self.default(s)?;
            }
        }
        None
    }
    fn cost(&mut self, f: Front, d: usize, i: u64, salt: u64, neural: bool) -> i64 {
        self.stats.trials += 1;
        if let Some(z) = self.proceed(f, d, i, salt, neural) {
            z
        } else {
            self.stats.cuts += 1;
            10_000_000
        }
    }
    fn decision(&mut self, s: State, d: usize) -> Option<(Front, bool)> {
        if let Some(&v) = self.plan.get(&(s, d)) {
            return Some((v, true));
        }
        let a = self.default(s)?;
        let mut menu = inventory(&mut self.p, s, self.c.width.saturating_sub(1), 180)?;
        if menu.len() <= 1 {
            return Some((a, false));
        }
        self.stats.decisions += 1;
        assert!(!different(menu[0], a));
        let mut extra = false;
        if self.c.model >= 3 {
            let mut p = Pool10::new(self.p.game, s);
            p.extend(6, &[]);
            let mut q = Measure {
                initial: menu.len(),
                initial_ends: p.ends.len(),
                ..Default::default()
            };
            let sig = self.signals(&menu, 0, self.c.ask.min(3), 0x441339);
            let m = menu.len();
            expand10(
                &mut p,
                &mut menu,
                m + 1,
                60,
                if self.c.model == 3 { &sig } else { &[] },
                &mut q,
            );
            extra = q.added > 0;
            self.stats.inner_add += q.added;
        }
        let mut v = (i64::MAX, 0);
        let net = self.c.eval == 1 || self.c.eval == 2;
        for (j, &f) in menu.iter().enumerate() {
            let mut total = 0;
            let n = if net && d == 1 { 1 } else { self.c.inner };
            for i in 0..n {
                total += self.cost(f, d - 1, i as u64, 0x79acf + d as u64 * 0x8107, net);
                if total >= v.0 {
                    break;
                }
            }
            if total < v.0 {
                v = (total, j)
            }
            if v.0 == 0 {
                break;
            }
        }
        let f = menu[v.1];
        if v.1 != 0 {
            self.stats.revised += 1;
            self.stats.inner_won += usize::from(extra && v.1 + 1 == menu.len());
            self.changes.push((d, code10(s), f.path, f.len));
        }
        self.plan.insert((s, d), f);
        Some((f, true))
    }
    fn signals(&mut self, menu: &[Front], depth: usize, n: usize, salt: u64) -> Vec<Request> {
        let mut out = vec![];
        for (j, &f) in menu.iter().enumerate() {
            if f.m.state.won() {
                continue;
            }
            let before = hp10(f.m.state);
            for i in 0..n {
                let mut rng = stream(i as u64, salt, 12);
                let mut s = self.reveal(f, &mut rng);
                let mut first = None;
                let (mut fee, mut last, mut d) = (0, before, depth);
                let mut crossed = f.m.turn;
                for _ in 0..7 {
                    if s.won() {
                        last = [0; 5];
                        break;
                    }
                    let next = if d > 0 && !forced_only(&s) {
                        self.decision(s, d)
                    } else {
                        self.default(s).map(|v| (v, false))
                    };
                    let Some((t, free)) = next else { break };
                    if free {
                        d -= 1;
                    }
                    if first.is_none() {
                        first = Some((t, code10(s)))
                    }
                    s = self.reveal(t, &mut rng);
                    fee += t.spent as i32;
                    last = hp10(s);
                    if s.won() || t.m.turn && crossed || fee > 0 {
                        break;
                    }
                    crossed |= t.m.turn;
                }
                if let Some((next, observation)) = first {
                    out.push(Request {
                        source: j,
                        before,
                        damage: std::array::from_fn(|k| (before[k] - last[k]).max(0)),
                        cost: fee,
                        next,
                        observation,
                    })
                }
            }
        }
        out
    }
    fn propose(&mut self, s: State, explain: bool) -> (Vec<Front>, Measure, Vec<Request>) {
        let at = Instant::now();
        let mut pool = Pool10::new(self.p.game, s);
        pool.extend(self.c.open, &[]);
        if pool.ends.is_empty() {
            pool.extend(self.c.cap, &[])
        }
        let mut first = vec![];
        pool.batch(&mut first, self.c.k, &[]);
        if first.is_empty() {
            first.push(self.default(s).expect("public continuation"))
        }
        let mut z = Measure::default();
        measure(&mut z, &pool, at, &first);
        let expand = self.c.model != 0
            && self.c.add > 0
            && !first.iter().any(|f| f.m.state.won() && f.spent == 0);
        let sig = if expand && self.c.model >= 3 {
            // Same discovery model for both internal ablations. Never mix policy caches.
            let mut tracer = Data10::new(self.p.game, s, self.net, Params { model: 2, ..self.c });
            let data = tracer.signals(&first, self.c.d.min(1), self.c.ask, 0xdb5310);
            self.stats = tracer.stats;
            self.p.w.nodes += tracer.p.w.nodes;
            self.p.w.edges += tracer.p.w.edges;
            data
        } else if expand {
            self.signals(&first, self.c.d.min(1), self.c.ask, 0xdb5310)
        } else {
            vec![]
        };
        let total = if expand {
            self.c.k + self.c.add
        } else {
            first.len()
        };
        let guided = self.c.model >= 2;
        expand10(
            &mut pool,
            &mut first,
            total,
            self.c.cap,
            if guided { &sig } else { &[] },
            &mut z,
        );
        if explain {
            for (i, f) in first.iter().enumerate() {
                let j = pool.which.get(&f.m).copied().unwrap_or(usize::MAX);
                println!(
                    "P {i} {} {} {} {} {} {} {} {} {} {} {}",
                    f.path,
                    f.len,
                    f.spent,
                    u8::from(f.m.turn),
                    f.m.draw,
                    u8::from(j >= z.initial_ends),
                    living(&f.m.state),
                    self.price(*f),
                    code10(f.m.state),
                    u8::from(f.m.state.won()),
                    u8::from(f.m.state.x[CHOICE] > 0)
                );
            }
        }
        (first, z, sig)
    }
}
fn summary(t: &Data10, s: State, z: &Measure, winner: usize, fit: usize) {
    let a = &t.stats;
    println!("Q {winner} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {}",
   code10(s),z.initial,z.initial_nodes,z.initial_ends,z.first_ns,z.first_pool_ns,z.nodes,z.edges,z.ends,z.added,z.new_ends,z.extra_ns,z.left,fit,
   a.trials,a.cuts,a.decisions,a.revised,a.inner_add,a.inner_won,a.net_calls,a.net_ns,a.walks,a.actions,a.turns,a.events,a.forced,t.p.w.nodes,t.p.w.edges,t.plan.len());
}
fn readmenu(g: &Game, s: State, x: &mut Tokens) -> Vec<Front> {
    let n: usize = num(x);
    (0..n)
        .map(|_| {
            let path: u128 = num(x);
            let len: u8 = num(x);
            let (m, v) = advance(g, s, &path.to_le_bytes()[..len as usize], true);
            let f = Front {
                m,
                spent: v as u32,
                path,
                len,
                turns: m.turn as u8,
            };
            assert!(!different(f, boundary(g, s, f)));
            f
        })
        .collect()
}
pub(super) fn run(net: &Net, cmd: &str, g: &Game, s: State, x: &mut Tokens) {
    if cmd == "exact" {
        let cap = num(x);
        let width = num(x);
        let depth = num(x);
        let menu = readmenu(g, s, x);
        return exact10(net, g, s, &menu, cap, width, depth);
    }
    let cfg = Params::read(x);
    let mut t = Data10::new(g, s, net, cfg);
    let (front, z, sig) = if cmd == "price" {
        (readmenu(g, s, x), Measure::default(), vec![])
    } else {
        t.propose(s, true)
    };
    let mut best = (i64::MAX, 0);
    let mut base = 0;
    let decisions = t.stats.decisions;
    for (j, &f) in front.iter().enumerate() {
        let mut total = 0;
        let mut sq = 0i128;
        if front.len() > 1 || cmd == "price" {
            let n = if cfg.eval == 1 && cfg.d == 0 {
                1
            } else {
                cfg.n
            };
            for i in 0..n {
                let v = t.cost(f, cfg.d, i as u64, cfg.salt, cfg.eval == 1 || cfg.eval == 3);
                total += v;
                sq += v as i128 * v as i128;
            }
            if n == 1 {
                total *= cfg.n as i64;
                sq *= cfg.n as i128
            }
        }
        if j == 0 {
            base = total
        }
        if total < best.0 {
            best = (total, j)
        }
        println!("V {j} {total} {sq}");
    }
    if cmd == "online" {
        for h in sig.iter() {
            print!(
                "H {} {} {} {} {}",
                h.source, h.observation, h.next.path, h.next.len, h.cost
            );
            for x in h.before.into_iter().chain(h.damage) {
                print!(" {x}")
            }
            println!();
        }
        for &(d, key, word, len) in &t.changes {
            if d == cfg.d {
                println!("M {key} {word} {len}")
            }
        }
    }
    let change = if base - best.0 >= cfg.n as i64 * 100 {
        best.1
    } else {
        0
    };
    summary(&t, s, &z, change, decisions)
}
