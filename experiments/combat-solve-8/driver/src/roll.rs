//! Closed-loop terminal comparisons. Decisions get the current observation,
//! never the trial index, random stream, episode key or a competing policy.
use super::*;

const HP: [usize; 5] = [0, 1, 2, 57, EXTRA_HP];
const VUL: [usize; 5] = [6, 7, 8, 59, EXTRA_HP + 2];
const WEAK: [usize; 5] = [9, 10, 11, 60, EXTRA_HP + 3];
const CAP: u8 = 16;
#[derive(Default)]
struct Work {
    nodes: u64,
    edges: u64,
    hits: u64,
    fast: u64,
    discarded: u64,
    trunc: u64,
    barrier: u64,
    deal: u64,
    generated: u64,
    slow: u64,
    rows: u64,
    forced: u64,
    trials: u64,
    dead: u64,
    open: u64,
    closed: u64,
    turns: u64,
    steps: u64,
    peak: u64,
    laws: HashMap<Move, (u64, Vec<(State, u64)>)>,
    kept: usize,
    reused: u64,
    built: u64,
}
fn living(s: &State) -> i32 {
    HP.iter().map(|&k| s.x[k] as i32).sum()
}
fn items(s: &State) -> i32 {
    (s.x[26] > 0) as i32 + (s.x[SECOND_POTION] > 0) as i32
}
fn loss(s: &State) -> bool {
    s.x[121] > 0 && s.x[120] == 0
}
fn discard(a: u8) -> bool {
    matches!(a, 83 | 91)
}
#[derive(Clone, Copy)]
struct Offer {
    f: Front,
    base: i32,
    hp: i32,
    available: i32,
    uses: i32,
    attack: i32,
    shield: i32,
    setup: i32,
}
impl Offer {
    fn rank(&self, style: usize) -> (i32, i32, u8, u128) {
        let r = self.f;
        if r.m.state.won() {
            return (r.spent as i32 * 100 - 5000, self.uses, r.len, r.path);
        }
        let delta = match style {
            1 => self.hp * 28 - self.attack * 23 + self.shield * 18,
            2 => -self.hp * 14 + self.attack * 12 - self.shield * 20,
            3 => -self.available * 76,
            4 => -self.setup * 120,
            5 => self.uses * 400,
            _ => 0,
        };
        (self.base + delta, self.uses, r.len, r.path)
    }
}
// Proposal ordering only. Simulated payments are never replaced with this score.
fn offer(g: &Game, root: &State, f: Front, style: u8) -> Offer {
    let m = &f.m;
    let s = &m.state;
    let x = &s.x;
    let hp = living(s);
    let uses = items(root) - items(s);
    let mut setup = 0;
    let mut alive = 0;
    for j in 0..5 {
        if x[HP[j]] > 0 {
            alive += 1;
            let va = i32::from(x[VUL[j]].min(2));
            let we = i32::from(x[WEAK[j]].min(2));
            setup += (va * 3 + we * 4).min(x[HP[j]] as i32 / 2)
        }
    }
    let persistent = i32::from(x[17]) + i32::from(x[32]) + i32::from(x[145]) * 2;
    setup += persistent.min(12) * 4;
    setup = setup.min((hp + 4) / 2);
    let raw = m.draw as i32;
    let energy = x[18] as i32;
    let hand = s.h.to_le_bytes().into_iter().map(i32::from).sum::<i32>();
    let base = f.spent as i32 * 100 + hp * 38 + alive * 142 - setup * 55 + uses * 64;
    // Sum of completion times under equal unit damage, shortest health
    // first, is sum(h_i)+sum_{i<j}min(h_i,h_j). Vary separable pressure
    // and the incremental price of letting two opponents live together.
    let (single, overlap) = match style {
        2 | 6 | 7 => (0, 31),
        8 => (-14, 28),
        3 => (26, 42),
        4 => (54, 50),
        5 => (36, 0),
        _ => (0, 0),
    };
    let mut extra = 0;
    if overlap > 0 {
        for i in 0..5 {
            for j in 0..i {
                extra += i32::from(x[HP[i]].min(x[HP[j]]))
            }
        }
    }
    let px = single + ((alive - 1).max(0) * overlap).min(70) / 2;
    let base = base + hp * single + extra * overlap;
    let (attack, shield, available, base) = if m.turn {
        let a = energy - 3;
        (
            0,
            0,
            a,
            base - a * (208 + px * 5) - (raw - 5).clamp(-2, 3) * 53,
        )
    } else {
        let (threat, guard) = telegraph(g, s);
        let attack = (threat as i32 - x[168] as i32 - guard as i32).max(0);
        let available = energy.min(hand + raw).min(8);
        let may_block = (available * 3).min(attack);
        let bonus = (hand + raw - available).clamp(0, 5) * 24;
        let extra = if generation_mass(m).is_some() {
            340
        } else if x[FORK] != 0 {
            160
        } else {
            0
        };
        (
            attack,
            may_block,
            available,
            base + attack * 98
                - available * (234 + px * 5)
                - may_block * (40 - px).max(0)
                - bonus
                - extra,
        )
    };
    Offer {
        f,
        base,
        hp,
        available,
        uses,
        attack,
        shield,
        setup,
    }
}
// A relaxed one-hand packing score used in the *continuation* policy.
// Card effects outside printed direct damage are ignored only here. A
// proposal chosen using this surrogate is still played with exact rules.
fn capacity(g: &Game, s: State, j: usize) -> i32 {
    let energy = usize::from(s.x[18]).min(8);
    let mut dp = [0; 9];
    let mut h = s.h;
    while h != 0 {
        let k = h.trailing_zeros() as usize / 8;
        h -= one(k);
        let c = g.cards[k];
        let e = usize::from(c.energy);
        if c.hit == 0 || e > energy {
            continue;
        }
        let mut dmg = i32::from(c.hit) + i32::from(s.x[17]);
        if s.x[15] != 0 {
            dmg = dmg * 3 / 4
        }
        if s.x[VUL[j]] != 0 {
            dmg = dmg * 3 / 2
        }
        for a in (e..=energy).rev() {
            dp[a] = dp[a].max(dp[a - e] + dmg)
        }
    }
    dp[energy]
}
fn adjustment(g: &Game, o: &Offer, price: bool) -> i32 {
    let m = o.f.m;
    let Some(ticket) = DealTickets::new(g, m) else {
        return 0;
    };
    let Some(j) = (0..5).find(|&j| m.state.x[HP[j]] != 0) else {
        return 0;
    };
    let n = ticket.total().min(7);
    if n == 0 {
        return 0;
    }
    let mut delta = 0;
    for i in 0..n {
        let (s, _) = ticket.resolve(
            g,
            ((2 * i + 1) as u128 * ticket.total() as u128 / (2 * n) as u128) as u64,
        );
        let raw = capacity(g, s, j);
        let need = i32::from(s.x[HP[j]]) + i32::from(s.x[[3, 4, 5, 58, EXTRA_HP + 1][j]]);
        if raw >= need {
            delta -= if price {
                let (hit, guard) = telegraph(g, &s);
                45 * (hit.saturating_sub(guard) as i32).min(14)
            } else {
                290
            };
        }
    }
    delta / n as i32
}
fn pack(g: &Game, base: Offer, candidates: &[Offer], price: bool) -> Front {
    if !base.f.m.turn
        || base.hp > 40
        || base.f.m.state.won()
        || HP.iter().filter(|&&k| base.f.m.state.x[k] != 0).count() != 1
    {
        return base.f;
    }
    let mut best = base;
    let mut rank = base.rank(0);
    let origin = rank.0;
    rank.0 += adjustment(g, &base, price);
    for v in candidates {
        if v.f.path == base.f.path
            || !v.f.m.turn
            || v.hp > 40
            || HP.iter().filter(|&&k| v.f.m.state.x[k] != 0).count() != 1
        {
            continue;
        }
        let mut r = v.rank(0);
        if r.0 > origin + if price { 630 } else { 290 } {
            continue;
        }
        r.0 += adjustment(g, v, price);
        if r < rank {
            best = *v;
            rank = r
        }
    }
    best.f
}
struct Propose<'a> {
    game: &'a Game,
    root: State,
    w: Work,
    seen: HashMap<State, u32>,
    queue: Vec<Offer>,
    cap: usize,
    style: u8,
    win: Option<Offer>,
    audit: Option<HashMap<State, ()>>,
    include_disposals: bool,
}
impl<'a> Propose<'a> {
    fn new(game: &'a Game, s: State) -> Self {
        Self {
            game,
            root: s,
            w: Work::default(),
            seen: HashMap::default(),
            queue: vec![],
            cap: 0,
            style: 0,
            win: None,
            audit: None,
            include_disposals: false,
        }
    }
    fn visit(&mut self, s: State, path: u128, len: u8, paid: u32) {
        if self.win.as_ref().is_some_and(|v| paid > v.f.spent) {
            return;
        }
        if self.seen.len() >= self.cap || len == CAP {
            self.w.trunc += 1;
            return;
        }
        if self.seen.get(&s).is_some_and(|&v| v <= paid) {
            self.w.hits += 1;
            return;
        }
        self.seen.insert(s, paid);
        if let Some(t) = self.audit.as_mut() {
            t.insert(s, ());
        }
        self.w.nodes += 1;
        let mut a = [0; 96];
        let view = generation_view(self.game, &s).expect("view");
        let g = view.as_ref().unwrap_or(self.game);
        let n = legal(g, s, &mut a);
        let hot_path = simple2(g, &s);
        // Visit a complete legal default first even when proposal search is cut.
        if n > 1 && a[n - 1] == 0 {
            a[..n].rotate_right(1)
        }
        for &act in &a[..n] {
            self.w.edges += 1;
            let m = if active(g, &s, hot_path, act) {
                self.w.fast += 1;
                hot(g, s, act)
            } else {
                play(g, s, act)
            };
            let spent = paid + m.cost as u32;
            if self.win.as_ref().is_some_and(|v| spent > v.f.spent) {
                continue;
            }
            let word = path | ((act as u128) << (len * 8));
            let f = Front {
                m,
                path: word,
                len: len + 1,
                spent,
                turns: m.turn as u8,
            };
            if m.state.won() {
                let v = offer(g, &self.root, f, self.style);
                if self.win.as_ref().is_none_or(|p| v.rank(0) < p.rank(0)) {
                    self.win = Some(v)
                }
            } else if m.turn || m.draw != 0 || m.state.x[FORK] != 0 || forced_only(&m.state) {
                self.queue.push(offer(g, &self.root, f, self.style));
            } else if discard(act) && !self.include_disposals {
                // Research policy skips a pure disposal after accounting its edge.
                // The rule and exact search retain it. Use no dominance claim.
                self.w.discarded += 1;
            } else {
                self.visit(m.state, word, len + 1, spent)
            }
        }
    }
    fn at(&mut self, s: State, cap: usize) {
        self.root = s;
        self.seen.clear();
        self.win = None;
        self.queue.clear();
        self.cap = cap;
        self.visit(s, 0, 0, 0)
    }
    fn greedy(&mut self, s: State, cap: usize) -> Option<Front> {
        self.at(s, cap);
        if let Some(v) = self.win {
            if v.f.spent == 0 {
                return Some(v.f);
            }
        }
        let base = *self
            .queue
            .iter()
            .chain(self.win.iter())
            .min_by_key(|v| v.rank(0))?;
        if matches!(self.style, 6 | 7) {
            Some(pack(self.game, base, &self.queue, self.style == 7))
        } else {
            Some(base.f)
        }
    }
    fn alternatives(&mut self, s: State, n: usize, cap: usize) -> Vec<Offer> {
        self.at(s, cap);
        let mut out = vec![];
        if let Some(v) = self.win {
            out.push(v);
            if v.f.spent == 0 {
                return out;
            }
        }
        let mut distinct = HashMap::<Move, usize>::default();
        let mut pool: Vec<Offer> = Vec::new();
        for &v in &self.queue {
            if self.win.is_some_and(|u| v.f.spent >= u.f.spent) {
                continue;
            }
            if let Some(&i) = distinct.get(&v.f.m) {
                if v.rank(0) < pool[i].rank(0) {
                    pool[i] = v
                }
            } else {
                distinct.insert(v.f.m, pool.len());
                pool.push(v)
            }
        }
        while out.len() < n && !pool.is_empty() {
            let j = out.len();
            let mode = [0, 1, 2, 3, 4, 0, 5, 0][j % 8];
            if n == 56 && j >= 40 {
                // The original set of forty is a prefix. Give additional
                // space to disclosures reached by distinct low-cost paths.
                let end = |f: Front| ((f.path >> (8 * (f.len - 1))) & 255) as usize;
                let mut seen = [0u8; 256];
                for old in &out[40..] {
                    seen[end(old.f)] += 1
                }
                let i = pool
                    .iter()
                    .enumerate()
                    .min_by_key(|(_, v)| {
                        let f = v.f;
                        (f.m.turn, seen[end(f)], f.len, f.spent, v.rank(3))
                    })
                    .unwrap()
                    .0;
                out.push(pool.swap_remove(i));
                continue;
            }
            let i = pool
                .iter()
                .enumerate()
                .min_by_key(|(_, v)| {
                    let reserve = match j {
                        1 => v.f.m.turn,
                        2 => !v.f.m.turn,
                        4 => generation_mass(&v.f.m).is_none(),
                        _ => false,
                    };
                    (reserve, v.rank(mode))
                })
                .unwrap()
                .0;
            out.push(pool.swap_remove(i));
        }
        self.w.discarded += (self.queue.len() + usize::from(self.win.is_some()) - out.len()) as u64;
        out
    }
}

// One deterministic trial stream per replicate. Subsequence use can diverge
// after different choices. No shared combat RNG, CPU timing or instance data.
struct Stream(u64, u64, usize);
fn stream(i: u64, salt: u64, mode: u8) -> Stream {
    if matches!(
        mode,
        12 | 32
            | 36
            | 37
            | 72
            | 82
            | 92
            | 102
            | 112
            | 122
            | 132
            | 142
            | 152
            | 162
            | 172
            | 182
            | 192
            | 202
            | 212
    ) {
        Stream(salt.wrapping_mul(0xd1342543de82ef95), i + 1, 0)
    } else {
        Stream((i ^ salt).wrapping_mul(0xd1342543de82ef95), 0, 0)
    }
}
impl Stream {
    fn word(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let mut v = self.0;
        v = (v ^ (v >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        v = (v ^ (v >> 27)).wrapping_mul(0x94d049bb133111eb);
        v ^ (v >> 31)
    }
    fn below(&mut self, n: u64) -> u64 {
        if n == 1 {
            return 0;
        }
        if self.1 > 0 {
            // Digit-reversed prime bases with reproducible random shifts.
            // These are quadrature locations only. The rule weights stay integers.
            const BASES: [u64; 16] = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53];
            if let Some(&b) = BASES.get(self.2) {
                self.2 += 1;
                let (mut v, mut d, mut k) = (0u64, 1u64, self.1);
                while k > 0 {
                    v = v * b + k % b;
                    d *= b;
                    k /= b
                }
                let shift = self.word();
                let x = (((v as u128) << 64) / d as u128) as u64;
                return ((x.wrapping_add(shift) as u128 * n as u128) >> 64) as u64;
            }
            self.0 ^= self.1.wrapping_mul(0xd1342543de82ef95);
            self.1 = 0;
        }
        let cutoff = n.wrapping_neg() % n;
        loop {
            let v = self.word();
            if v >= cutoff {
                return v % n;
            }
        }
    }
}
fn draw(g: &Game, m: Move, w: &mut Work, stream: &mut Stream) -> State {
    if m.draw == 0 && m.state.x[FORK] == 0 {
        return m.state;
    }
    w.barrier += 1;
    if let Some(d) = generation_mass(&m) {
        w.generated += 1;
        return reveal_generation(g, m, stream.below(d)).expect("generation");
    }
    let view = generation_view(g, &m.state).expect("bound");
    let g = view.as_ref().unwrap_or(g);
    if let Some(s) = strike_path(g, m, |n| stream.below(n)) {
        w.deal += 1;
        return s;
    }
    if let Some(q) = DealTickets::new(g, m) {
        w.deal += 1;
        return q.resolve(g, stream.below(q.total())).0;
    }
    w.slow += 1;
    // The table is per quotation, for exactly one game. Look up the
    // complete move, including suspended work. Keep the original row order
    // and integer boundaries. A miss or cache saturation always expands.
    if let Some((den, law)) = w.laws.get(&m) {
        w.rows += law.len() as u64;
        w.reused += 1;
        let rank = stream.below(*den);
        return law[law.partition_point(|v| v.1 <= rank)].0;
    }
    let (d, mut mass) = branches(g, m, false);
    assert!(d > 0 && mass.iter().map(|v| v.1).sum::<u64>() == d);
    w.rows += mass.len() as u64;
    w.peak = w.peak.max(mass.len() as u64);
    w.built += mass.len() as u64;
    let mut k = stream.below(d);
    if mass.len() > 1 && w.kept + mass.len() <= 49000 && w.laws.len() < 4096 {
        let mut end = 0u64;
        for item in &mut mass {
            end = end.checked_add(item.1).expect("integer cumulative mass");
            item.1 = end
        }
        assert_eq!(end, d);
        let result = mass[mass.partition_point(|r| r.1 <= k)].0;
        w.kept += mass.len();
        w.laws.insert(m, (d, mass));
        return result;
    }
    for (s, b) in mass {
        if k < b {
            return s;
        }
        k -= b
    }
    unreachable!()
}
struct Trial<'a> {
    p: Propose<'a>,
    cache: HashMap<State, Front>,
    cap: usize,
    salt: u64,
    mode: u8,
    advanced: HashMap<State, Front>,
    inner: u64,
    inner_open: u64,
}
impl Trial<'_> {
    fn tail(&mut self, s: State) -> Option<Front> {
        if let Some(v) = self.cache.get(&s) {
            self.p.w.hits += 1;
            return Some(*v);
        }
        let u = self.p.greedy(s, self.cap)?;
        if self.cache.len() < 10000 {
            self.cache.insert(s, u);
        }
        Some(u)
    }
    fn improve(&mut self, s: State) -> Option<Front> {
        if let Some(f) = self.advanced.get(&s) {
            self.p.w.hits += 1;
            return Some(*f);
        }
        // Conditional decisions are made before seeing the next draw of
        // the outer stream. Separate fixed draws select the inner incumbent.
        let (width, count) = if matches!(self.mode, 62 | 172 | 182 | 192 | 202 | 212) {
            (8, 8)
        } else {
            (5, 4)
        };
        let options = self.p.alternatives(s, width, self.cap);
        if options.is_empty() {
            return None;
        }
        let mut best = 0;
        if options.len() > 1 {
            let mut low = u64::MAX;
            for (j, c) in options.iter().enumerate() {
                let mut sum = 0u64;
                for i in 0..count {
                    self.inner += 1;
                    let mut inner = stream(i, 0x5b12a7, 12);
                    let val = self.follow(c.f, &mut inner, false);
                    if val.is_none() {
                        self.inner_open += 1
                    }
                    sum += val.unwrap_or(10000) as u64;
                    if sum >= low {
                        break;
                    }
                }
                if sum < low {
                    best = j;
                    low = sum
                }
                if low == 0 {
                    break;
                }
            }
        }
        let f = options[best].f;
        if self.advanced.len() < 8000 {
            self.advanced.insert(s, f);
        }
        Some(f)
    }
    fn run(&mut self, f: Front, i: u64) -> Option<u32> {
        let mut rng = stream(i, self.salt, self.mode);
        let refine = matches!(self.mode, 42 | 62) || (self.mode == 52 && !f.m.turn);
        self.p.w.trials += 1;
        self.follow(f, &mut rng, refine)
    }
    fn follow(&mut self, mut f: Front, rng: &mut Stream, mut refine: bool) -> Option<u32> {
        let mut value = 0;
        for _ in 0..64 {
            value += f.spent;
            self.p.w.steps += f.len as u64;
            self.p.w.turns += f.turns as u64;
            let v = draw(self.p.game, f.m, &mut self.p.w, rng);
            if v.won() {
                self.p.w.closed += 1;
                self.p.w.dead += u64::from(loss(&v));
                return Some(value);
            }
            if forced_only(&v) {
                self.p.w.forced += 1;
                f = self.tail(v)?;
            } else if refine {
                refine = self.mode == 182;
                f = self.improve(v)?;
            } else {
                f = self.tail(v)?;
            }
        }
        None
    }
}
#[derive(Default)]
struct Record {
    n: u32,
    total: u64,
    sq: u64,
    failed: u32,
    costs: Vec<u32>,
}
impl Record {
    fn mean(&self) -> f64 {
        self.total as f64 / self.n as f64
    }
    fn push(&mut self, t: Option<u32>) {
        let v = t.unwrap_or(10000) as u64;
        self.costs.push(v as u32);
        self.n += 1;
        self.total += v;
        self.sq += v * v;
        self.failed += u32::from(t.is_none())
    }
}

fn leader(live: &[bool], r: &[Record], offers: &[Offer]) -> usize {
    (0..r.len())
        .filter(|&j| live[j])
        .min_by(|&a, &b| {
            r[a].mean()
                .total_cmp(&r[b].mean())
                .then_with(|| offers[a].rank(0).cmp(&offers[b].rank(0)))
        })
        .unwrap()
}
// A heuristic reservation only. Trial means have no role in strict bounds.
fn race(live: &mut [bool], r: &[Record], offers: &[Offer], i: u32) {
    let a = leader(live, r, offers);
    let n = i as f64;
    for j in 0..live.len() {
        if j == a || !live[j] {
            continue;
        }
        assert!(r[a].n == i && r[j].n == i);
        let diff = r[j].mean() - r[a].mean();
        let sum = r[j]
            .costs
            .iter()
            .zip(&r[a].costs)
            .map(|(&v, &w)| (v as f64 - w as f64 - diff).powi(2))
            .sum::<f64>();
        let se = (sum / (n * (n - 1.0))).sqrt();
        let margin = 1.8 * se + 6.0 / n;
        if diff > margin || (i >= 16 && margin < 0.55) {
            live[j] = false
        }
    }
}
fn first_mass(g: &Game, f: Front, n: u32, salt: u64, mode: u8) -> (u64, u64, u64) {
    // Post-hoc only. Aggregate coinciding states before measuring omitted mass.
    let m = f.m;
    let q = generation_mass(&m);
    let mut total = HashMap::<State, u64>::default();
    let d = if let Some(d) = q {
        d
    } else {
        let view = generation_view(g, &m.state).unwrap();
        let (d, all) = branches(view.as_ref().unwrap_or(g), m, false);
        for (s, w) in all {
            *total.entry(s).or_default() += w
        }
        assert_eq!(total.values().sum::<u64>(), d);
        d
    };
    let mut seen = HashMap::<State, ()>::default();
    let mut w = Work::default();
    for i in 0..n {
        let mut rng = stream(i as u64, salt, mode);
        seen.insert(draw(g, m, &mut w, &mut rng), ());
    }
    let touched = if q.is_some() {
        seen.len() as u64
    } else {
        seen.keys().map(|s| total[s]).sum::<u64>()
    };
    (d, touched, seen.len() as u64)
}
// A second pass over close competitors. Select a small collection of
// recurrent public observations *before* a disjoint evaluation stream.
// No decision cache contains an outcome ticket or trajectory identifier.
#[derive(Default)]
struct Replay {
    initial: usize,
    compare: usize,
    visits: u64,
    states: u64,
    share: u64,
    changed: u64,
    applied: u64,
    covered: u64,
}

// Higher-cost research arm. Re-open a low immediate bill even when the
// cheap continuation overrates its future losses. A repeated inner search
// is a function of the observed state, with a stream separate from the
// outer experiment. Outer reruns are booked separately from the pilot.
fn challenge(
    t: &mut Trial<'_>,
    offers: &[Offer],
    records: &[Record],
    initial: usize,
) -> (usize, Replay) {
    let mut log = Replay {
        initial,
        ..Replay::default()
    };
    if offers.len() <= 1 || records[initial].total == 0 {
        return (initial, log);
    }
    // Compare one additional layer at the same round boundary. In particular,
    // a mid-turn disclosure cannot benefit from a search of the next hand
    // when its single refinement is still needed to finish this hand.
    if t.mode == 212 && !offers[initial].f.m.turn {
        return (initial, log);
    }
    let mut finalists = vec![initial];
    if let Some(i) = (0..offers.len())
        .filter(|&j| offers[j].f.m.turn)
        .min_by_key(|&j| (offers[j].f.spent, offers[j].rank(0)))
    {
        if i != initial {
            finalists.push(i)
        }
    }
    let mut closest: Vec<_> = (0..offers.len())
        .filter(|k| !finalists.contains(k) && (t.mode != 212 || offers[*k].f.m.turn))
        .collect();
    closest.sort_by(|&a, &b| records[a].mean().total_cmp(&records[b].mean()));
    finalists.extend(closest.into_iter().take(3 - finalists.len()));
    if finalists.len() <= 1 {
        return (initial, log);
    }
    if matches!(t.mode, 192 | 202 | 212) {
        // Precharge an upper limit on distinct nonterminal decisions.
        // This uses simulation only. No actual reveal has arrived yet.
        let mut select = HashMap::default();
        for &j in &finalists {
            for i in 0..48 {
                let mut rng = stream(i, 0x38d137, 12);
                let z = draw(t.p.game, offers[j].f.m, &mut t.p.w, &mut rng);
                if z.won() {
                    continue;
                }
                select.insert(z, ());
                if select.len() > 32 || forced_only(&z) {
                    log.states = 33;
                    return (initial, log);
                }
            }
        }
    }
    log.compare = finalists.len();
    let mut win = initial;
    let mut best = u64::MAX;
    let mut top = 0;
    let mut full = 0;
    for &j in &finalists {
        let mut total = 0u64;
        for i in 0..48 {
            let mut rng = stream(i, 0x38d137, 12);
            t.inner += 1;
            let value = t.follow(offers[j].f, &mut rng, true);
            if value.is_none() {
                t.inner_open += 1
            }
            total += u64::from(value.unwrap_or(10000));
            log.visits += 1;
            if total >= best {
                break;
            }
            if i == 47 {
                full += 1
            }
        }
        if j == initial {
            top = total
        }
        if total < best {
            win = j;
            best = total
        }
        if best == 0 {
            break;
        }
    }
    if matches!(t.mode, 202 | 212) && top < best + 24 {
        win = initial
    }
    log.changed = u64::from(win != initial);
    log.states = t.advanced.len() as u64;
    log.share = top;
    log.applied = best;
    log.covered = full;
    (win, log)
}

fn polish(t: &mut Trial<'_>, s: State, audit: &mut Replay) {
    let Some(reference) = t.tail(s) else { return };
    if reference.m.state.won() && reference.spent == 0 {
        return;
    }
    let mut options = vec![reference];
    for c in t.p.alternatives(s, 6, t.cap) {
        if options.iter().all(|f| f.m != c.f.m || f.spent != c.f.spent) {
            options.push(c.f)
        }
    }
    if options.len() < 2 {
        return;
    }
    let mut incumbent = u64::MAX;
    let mut best = reference;
    for f in options {
        let mut cost = 0;
        for i in 0..16 {
            let mut stream = stream(i, 0x7f96381d, 12);
            t.inner += 1;
            let v = t.follow(f, &mut stream, false);
            if v.is_none() {
                t.inner_open += 1
            }
            cost += u64::from(v.unwrap_or(10000));
            if cost >= incumbent {
                break;
            }
        }
        if cost < incumbent {
            best = f;
            incumbent = cost
        }
        if cost == 0 {
            break;
        }
    }
    if best.path != reference.path || best.len != reference.len {
        audit.changed += 1
    }
    t.advanced.insert(s, best);
}
fn replay(
    t: &mut Trial<'_>,
    offers: &[Offer],
    records: &mut [Record],
    initial: usize,
) -> (usize, Replay) {
    let mut audit = Replay {
        initial,
        ..Replay::default()
    };
    if offers.len() < 2 || records[initial].total == 0 {
        return (initial, audit);
    }
    let bound = records[initial].mean() + 1.75;
    let mut close = vec![initial];
    let mut rivals: Vec<_> = (0..offers.len())
        .filter(|&j| j != initial && records[j].mean() <= bound)
        .collect();
    rivals.sort_by(|&a, &b| records[a].mean().total_cmp(&records[b].mean()));
    close.extend(rivals.into_iter().take(3));
    if close.len() == 1 {
        return (initial, audit);
    }
    audit.compare = close.len();
    if matches!(t.mode, 82 | 102) {
        // Reproduce exactly the leading 24 tickets in the race. Coalesce
        // equal states before assigning work. Priority is empirical suffix
        // payment mass, not a bound or a forecast about the actual battle.
        let mut refs = HashMap::<State, usize>::default();
        let mut list = vec![];
        for &j in &close {
            let f = offers[j].f;
            for (i, cost) in records[j].costs.iter().take(24).enumerate() {
                let mut rng = stream(i as u64, t.salt, 32);
                let s = draw(t.p.game, f.m, &mut t.p.w, &mut rng);
                if s.won() || forced_only(&s) {
                    continue;
                }
                let index = *refs.entry(s).or_insert_with(|| {
                    list.push((s, 0u64, 0u64));
                    list.len() - 1
                });
                list[index].1 += u64::from(cost.saturating_sub(f.spent));
                list[index].2 += 1;
                audit.visits += 1
            }
        }
        audit.states = list.len() as u64;
        list.sort_by_key(|&(_, loss, n)| std::cmp::Reverse((loss, n)));
        for (s, loss, n) in list.into_iter().filter(|x| x.2 >= 2 && x.1 != 0).take(10) {
            let _ = loss;
            audit.share += n;
            polish(t, s, &mut audit)
        }
    }
    // The decision is a function of each public state. Match only the
    // first boundary, since these entries were estimated at that horizon.
    let mut final_cost = f64::INFINITY;
    let mut best = initial;
    for &j in &close {
        let f = offers[j].f;
        let mut sum = 0;
        for i in 0..96 {
            let mut rng = stream(i, 0x5fd3ea, 12);
            let s = draw(t.p.game, f.m, &mut t.p.w, &mut rng);
            t.p.w.trials += 1;
            t.p.w.steps += u64::from(f.len);
            t.p.w.turns += u64::from(f.turns);
            let outcome = if s.won() {
                t.p.w.closed += 1;
                t.p.w.dead += u64::from(loss(&s));
                Some(f.spent)
            } else {
                t.p.w.forced += u64::from(forced_only(&s));
                let pick = if let Some(x) = t.advanced.get(&s).copied() {
                    audit.covered += 1;
                    if t.tail(s)
                        .is_some_and(|o| o.len != x.len || o.path != x.path)
                    {
                        audit.applied += 1
                    }
                    Some(x)
                } else {
                    t.tail(s)
                };
                pick.and_then(|p| t.follow(p, &mut rng, false))
                    .map(|v| v + f.spent)
            };
            if outcome.is_none() {
                t.p.w.open += 1
            }
            records[j].push(outcome);
            sum += u64::from(outcome.unwrap_or(10000));
        }
        let merged = if matches!(t.mode, 92 | 102) {
            records[j].mean()
        } else {
            sum as f64 / 96.0
        };
        if merged < final_cost {
            final_cost = merged;
            best = j
        }
    }
    (best, audit)
}

// Offline query for repricing the cheap continuation itself.
pub(super) fn greedy(g: &Game, s: State, x: &mut Tokens) -> Result5<String> {
    let cap: usize = num(x);
    let style: u8 = num(x);
    if cap > 2400 || style > 8 {
        return Err("tail budget");
    }
    let mut proposal = Propose::new(g, s);
    proposal.style = style;
    let f = proposal.greedy(s, cap).ok_or("no tail")?;
    Ok(format!("{} {}", f.path, f.len))
}
// Cold recovery witness. Compare an observed state after the fact
// against precisely the tickets used in the original quote.
pub(super) fn sampled(g: &Game, s: State, x: &mut Tokens) -> Result5<String> {
    let a: u8 = num(x);
    let n: u32 = num(x);
    let salt: u64 = num(x);
    let policy: u8 = num(x);
    let view = generation_view(g, &s).map_err(|_| "generation")?;
    let here = view.as_ref().unwrap_or(g);
    let mut acts = [0; 96];
    let len = legal(here, s, &mut acts);
    if !acts[..len].contains(&a) {
        return Err("physical move");
    }
    let m = play(here, s, a);
    let actual = read_state(x);
    let f = Front {
        m,
        path: u128::from(a),
        len: 1,
        spent: u32::from(m.cost),
        turns: u8::from(m.turn),
    };
    let (total, w, k) = first_mass(g, f, n, salt, policy);
    let mut work = Work::default();
    let mut hits = 0;
    for i in 0..n {
        let mut r = stream(i as u64, salt, policy);
        if draw(g, m, &mut work, &mut r) == actual {
            hits += 1
        }
    }
    Ok(format!("{total} {w} {k} {hits}"))
}
pub(super) fn dispatch(g: &Game, s: State, x: &mut Tokens) -> Result5<String> {
    let n: usize = num(x);
    let samples: u32 = num(x);
    let cap: usize = num(x);
    let salt: u64 = num(x);
    let policy: u8 = x.next().unwrap_or("0").parse().unwrap();
    let audit = x.next() == Some("1");
    let mut t = Trial {
        p: Propose::new(g, s),
        cache: HashMap::default(),
        cap,
        salt,
        mode: policy,
        advanced: HashMap::default(),
        inner: 0,
        inner_open: 0,
    };
    if audit {
        t.p.audit = Some(HashMap::default())
    }
    t.p.include_disposals = policy == 122;
    let mut offers = t.p.alternatives(
        s,
        n,
        if matches!(
            policy,
            112 | 132 | 142 | 152 | 162 | 172 | 182 | 192 | 202 | 212
        ) {
            7200
        } else {
            2400
        },
    );
    t.p.include_disposals = false;
    t.p.style = policy % 10;
    if offers.is_empty() {
        return Err("no-prefix");
    }
    // An arm commits to both a prefix and a single deterministic
    // continuation. Neither policy can inspect the competing outcome
    // on a given ticket. They coincide only by full information state.
    let normal = offers.len();
    let mut second_cache = HashMap::default();
    if normal > 1 && matches!(policy, 152 | 162) {
        offers.extend_from_within(..normal)
    }
    let k = offers.len();
    let mut stats: Vec<Record> = (0..k).map(|_| Record::default()).collect();
    let root_nodes = t.p.w.nodes;
    let root_edges = t.p.w.edges;
    let mut live = vec![true; k];
    if k > 1 {
        for i in 0..samples {
            for j in 0..k {
                if !live[j] {
                    continue;
                }
                if j >= normal {
                    std::mem::swap(&mut t.cache, &mut second_cache);
                    t.p.style = if policy == 152 { 3 } else { 8 };
                }
                let value = t.run(offers[j].f, i as u64);
                if j >= normal {
                    std::mem::swap(&mut t.cache, &mut second_cache);
                    t.p.style = 2;
                }
                if value.is_none() {
                    t.p.w.open += 1
                }
                stats[j].push(value)
            }
            if policy > 0
                && i + 1
                    >= if (20..40).contains(&policy)
                        || matches!(
                            policy,
                            72 | 82
                                | 92
                                | 102
                                | 112
                                | 122
                                | 132
                                | 142
                                | 152
                                | 162
                                | 172
                                | 182
                                | 192
                                | 202
                                | 212
                        )
                    {
                        24
                    } else {
                        8
                    }
                && (i + 1) % 8 == 0
                && i + 1 < samples
            {
                race(&mut live, &stats, &offers, i + 1);
                if live.iter().filter(|b| **b).count() <= 1 {
                    break;
                }
            }
        }
    }
    let best = leader(&live, &stats, &offers);
    let (best, second) = if matches!(policy, 72 | 82 | 92 | 102) {
        assert!(!audit);
        replay(&mut t, &offers, &mut stats, best)
    } else if matches!(policy, 172 | 182 | 192 | 202 | 212) {
        assert!(!audit);
        challenge(&mut t, &offers, &stats, best)
    } else {
        (best, Replay::default())
    };
    let w = t.p.w;
    let mut out = format!(
        "{} {} {k} {best} {root_nodes} {root_edges}",
        offers[best].f.path, offers[best].f.len
    );
    for v in [
        w.nodes,
        w.edges,
        w.hits,
        w.fast,
        w.discarded,
        w.trunc,
        w.barrier,
        w.deal,
        w.generated,
        w.slow,
        w.rows,
        w.forced,
        w.trials,
        w.dead,
        w.open,
        w.closed - (t.inner - t.inner_open),
        w.turns,
        w.steps,
        w.peak,
        (t.cache.len() + second_cache.len()) as u64,
    ] {
        out.push_str(&format!(" {v}"))
    }
    out.push_str(&format!(" {} {} {}", w.reused, w.built, w.kept));
    if policy >= 40 {
        out.push_str(&format!(
            " {} {} {}",
            t.inner,
            t.inner_open,
            t.advanced.len()
        ))
    }
    if matches!(policy, 72 | 82 | 92 | 102 | 172 | 182 | 192 | 202 | 212) {
        for v in [
            second.initial as u64,
            second.compare as u64,
            second.visits,
            second.states,
            second.share,
            second.changed,
            second.applied,
            second.covered,
        ] {
            out.push_str(&format!(" {v}"))
        }
    }
    if let Some(t) = t.p.audit.as_ref() {
        out.push_str(&format!(" {}", t.len()))
    }
    for (v, r) in offers.iter().zip(stats) {
        let f = v.f;
        out.push_str(&format!(
            " {} {} {} {} {} {} {} {} {}",
            f.path, f.len, f.spent, v.base, v.uses, r.n, r.total, r.sq, r.failed
        ));
        if audit {
            let (d, w, k) = first_mass(g, f, r.n, salt, policy);
            out.push_str(&format!(" {d} {w} {k}"));
            for c in r.costs {
                out.push_str(&format!(" {c}"))
            }
        }
    }
    Ok(out)
}
