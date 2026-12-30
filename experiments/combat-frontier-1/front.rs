// A public state is one exposed decision, not a future order.
// Adaptors wrap the frozen integer implementations for independent tail certificates.
use std::{
    collections::{BTreeMap, HashMap as StdMap},
    io::{self, BufRead},
    rc::Rc,
    time::Instant,
};
include!(concat!(env!("FRONT_BUILD"), "/adapters.rs"));
type Map<K, V> = StdMap<K, V, std::hash::BuildHasherDefault<Fold>>;
#[derive(Default)]
struct Fold(u64);
impl std::hash::Hasher for Fold {
    fn finish(&self) -> u64 {
        self.0
    }
    fn write(&mut self, b: &[u8]) {
        for z in b.chunks(8) {
            let mut a = [0; 8];
            a[..z.len()].copy_from_slice(z);
            self.0 =
                (self.0.rotate_left(11) ^ u64::from_le_bytes(a)).wrapping_mul(0x9e3779b97f4a7c15)
        }
    }
}
type Bag = [u8; 10];
const EMPTY: Bag = [0; 10];
const N: usize = 77;
type VecHP = [f64; N];
const LETTERS: &[u8] = b"SDBCHIPRFV";
fn show(h: Bag) -> String {
    h.iter()
        .enumerate()
        .flat_map(|(i, &n)| std::iter::repeat(LETTERS[i] as char).take(n as usize))
        .collect()
}
fn path(w: u32) -> String {
    format!("{w:x}")
        .chars()
        .map(|c| b"_s_b_deh_i_p_rfV"[c.to_digit(16).unwrap() as usize] as char)
        .collect()
}
fn delta(mut b: Bag, h: Bag) -> Bag {
    for j in 0..10 {
        b[j] -= h[j]
    }
    b
}
fn len(b: Bag) -> u8 {
    b.iter().sum()
}
fn rest(a: u8, f: u8, r: Bag) -> Bag {
    let mut b = op3::deck_(a);
    b[8] -= f / 3;
    b[3] = r[3];
    delta(b, r)
}
#[derive(Copy, Clone, Debug, Default, Hash, Eq, PartialEq, Ord, PartialOrd)]
struct E {
    i: u8,
    m: u8,
    s: u8,
    w: u8,
    q: u8,
    v: u8,
    f: u8,
}
impl E {
    fn hit(self) -> u8 {
        let Self { i, m, s, w, .. } = self;
        let j = m as usize;
        match i {
            0 => {
                if m == 1 {
                    0
                } else {
                    6 + s
                }
            }
            1 => [13 + s, 7 + s, 0][j],
            2 => [13 + s, 4 * (2 + s), 0][j],
            3 => [0, 8, 14][j],
            4 => [9, 12, 7][j] + s,
            5 => [0, 8 + s, 8 + s, 2 * (6 + s)][j],
            6 => {
                if w > 0 {
                    [14, 24, 0][j]
                } else {
                    [10, 16, 0][j]
                }
            }
            _ => unreachable!(),
        }
    }
    fn next(self) -> Self {
        let Self { i, m, s, w, .. } = self;
        let mut y = Self {
            q: 0,
            v: self.v.saturating_sub(1),
            m: (m + 1) % 3,
            ..self
        };
        match i {
            0 => {
                if m == 1 {
                    y.s += 7
                }
            }
            1 => {
                if m == 1 {
                    y.q = 6
                } else if m == 2 {
                    y.s += 3
                }
            }
            2 => {
                if m == 2 {
                    y.q = 8;
                    y.s += 2
                }
            }
            3 => y.m = if m == 1 { 2 } else { 1 },
            4 => {
                if m == 2 {
                    y.s += 3
                }
                y.w = (m == 0) as u8;
                y.m = m
            }
            5 => {
                y.m = 1 + m % 3;
                if m != 3 {
                    y.s += 2
                }
            }
            6 => {
                y.w = w.saturating_sub(1);
                if m == 2 {
                    y.w = 3;
                    y.s = 1
                }
                y.m = if s == 1 { 1 - m } else { m }
            }
            _ => unreachable!(),
        }
        y
    }
    // The input is just after payment, before the next intent is shown.
    fn branch(self) -> (Self, Option<Self>) {
        if self.i == 4 || self.i == 6 && (self.s == 0 || self.m == 2) {
            (
                Self {
                    m: (self.m + 1) % 3,
                    ..self
                },
                Some(Self {
                    m: (self.m + 2) % 3,
                    ..self
                }),
            )
        } else {
            (self, None)
        }
    }
    fn idx(self) -> u8 {
        match self.i {
            5 => 0,
            6 => 4,
            i => i,
        }
    }
}
#[derive(Copy, Clone, Debug, Default, Hash, Eq, PartialEq, Ord, PartialOrd)]
struct State {
    g: E,
    hp: u8,
    h: Bag,
    b: Bag,
    e: u8,
    d: u8,
}
#[derive(Copy, Clone, Debug, Default, Eq, PartialEq)]
struct Act {
    w: u32,
    x: u8,
    block: u8,
    pay: u8,
    post: E,
    extra: bool,
    rem: u8,
    used: Bag,
}
fn primitive(k: usize) -> (u8, u8, u8, u32) {
    match k {
        0 => (1, 6, 0, 1),
        1 => (1, 0, 5, 5),
        2 => (2, 8, 0, 3),
        4 => (3, 32, 0, 7),
        5 => (1, 5, 5, 9),
        6 => (1, 9, 0, 11),
        7 => (1, 0, 8, 13),
        8 => (1, 0, 0, 14),
        _ => unreachable!(),
    }
}
fn play(mut g: E, k: usize) -> (u8, u8, u8, u32, E) {
    let (c, x, b, l) = primitive(k);
    if k == 8 {
        g.f += 3
    }
    let mul = if g.i == 3 && g.m != 0 {
        70
    } else if g.i == 4 && g.w > 0 {
        75
    } else {
        100
    };
    let dmg = if x == 0 {
        0
    } else {
        ((x + 2 * (g.f / 3)) as u16 * mul * if g.v > 0 { 3 } else { 2 } / 200) as u8
    };
    if k == 2 {
        if g.i == 5 && g.w > 0 {
            g.w = 0
        } else {
            g.v += 2
        }
    }
    let net = dmg.saturating_sub(g.q);
    g.q = g.q.saturating_sub(dmg);
    (c, net, b, l, g)
}
// Use every legal sequence, including early End and order-sensitive plays.
fn expand(s: State, a: Act, out: &mut Vec<Act>, future: bool) {
    let g = a.post;
    out.push(Act {
        pay: g.hit().saturating_sub(a.block),
        post: g.next(),
        w: a.w * 16 + 6,
        ..a
    });
    if a.rem == 0 {
        return;
    }
    for k in [0, 1, 2, 4, 5, 6, 7, 8] {
        if a.used[k] == s.h[k] {
            continue;
        }
        let (c, x, b, l, post) = play(g, k);
        if c > a.rem {
            continue;
        }
        let mut y = Act {
            w: a.w * 16 + l,
            x: a.x + x,
            block: a.block + b,
            post,
            rem: a.rem - c,
            ..a
        };
        y.used[k] += 1;
        if y.x >= s.hp {
            out.push(y)
        } else if !future && (k == 6 || k == 7) {
            y.extra = true;
            out.push(y)
        } else {
            expand(s, y, out, future)
        }
    }
}
fn all(s: State, future: bool) -> Vec<Act> {
    let mut v = Vec::new();
    expand(
        s,
        Act {
            post: s.g,
            rem: s.e,
            block: s.d,
            ..Act::default()
        },
        &mut v,
        future,
    );
    v.sort_unstable_by_key(|a| {
        (
            std::cmp::Reverse(a.x),
            std::cmp::Reverse(a.post.v),
            a.pay,
            a.w,
        )
    });
    v
}
fn reduced(raw: &[Act], hp: u8) -> Vec<Act> {
    let mut keep = Vec::new();
    for &a in raw {
        if a.x >= hp {
            return vec![a];
        }
        // For a fixed post status & bag, more damage, no more cost weakly dominates.
        if !a.extra
            && keep
                .iter()
                .any(|b: &Act| !b.extra && b.post == a.post && b.x >= a.x && b.pay <= a.pay)
        {
            continue;
        }
        if a.extra
            && keep.iter().any(|b| {
                b.extra
                    && b.post == a.post
                    && b.x == a.x
                    && b.block == a.block
                    && b.used == a.used
                    && b.w % 16 == a.w % 16
            })
        {
            continue;
        }
        keep.push(a)
    }
    keep
}
type Deals = Rc<Vec<(Bag, Bag, f64)>>;
#[derive(Default)]
struct Rules {
    a: u8,
    draw: Map<(u8, Bag), Deals>,
    menus: Map<State, Rc<Vec<Act>>>,
    raw: usize,
    kept: usize,
    hits: usize,
}
impl Rules {
    fn new(a: u8) -> Self {
        Self {
            a,
            ..Self::default()
        }
    }
    fn menu(&mut self, s: State) -> Rc<Vec<Act>> {
        // Canonicalise HP only above the largest one-turn damage. The bag is irrelevant until a reveal.
        let t = State {
            hp: s.hp.min(53),
            b: EMPTY,
            ..s
        };
        if let Some(m) = self.menus.get(&t) {
            self.hits += 1;
            return m.clone();
        }
        let v = all(t, false);
        let a = Rc::new(reduced(&v, t.hp));
        self.raw += v.len();
        self.kept += a.len();
        self.menus.insert(t, a.clone());
        a
    }
    fn deal(&mut self, f: u8, b: Bag) -> Deals {
        self.draw
            .entry((f, b))
            .or_insert_with(|| {
                let (n, v) = op3::hands_(self.a, f, b);
                Rc::new(
                    v.into_iter()
                        .map(|(h, r, w)| (h, r, w as f64 / n as f64))
                        .collect(),
                )
            })
            .clone()
    }
}
fn extra(a: u8, s: State, y: Act, mut fun: impl FnMut(State, f64)) {
    assert!(y.extra && s.hp > y.x);
    let h = delta(s.h, y.used);
    let mut b = s.b;
    if b == EMPTY {
        b = rest(a, y.post.f, h);
        b[if y.w % 16 == 13 { 7 } else { 6 }] -= 1
    }
    let n = len(b);
    assert!(n > 0);
    for k in 0..10 {
        if b[k] > 0 {
            let mut z = State {
                g: y.post,
                hp: s.hp - y.x,
                h,
                b,
                d: y.block,
                e: y.rem,
            };
            z.h[k] += 1;
            z.b[k] -= 1;
            fun(z, b[k] as f64 / n as f64)
        }
    }
}
fn eachpost(g: E, mut fun: impl FnMut(E, f64)) {
    let (a, b) = g.branch();
    if let Some(b) = b {
        fun(a, 0.5);
        fun(b, 0.5)
    } else {
        fun(a, 1.)
    }
}
#[derive(Default)]
struct Reference {
    r: Rules,
    tab: Map<(u8, E, u8, Bag), f64>,
    calls: usize,
}
impl Reference {
    fn new(a: u8) -> Self {
        Self {
            r: Rules::new(a),
            ..Self::default()
        }
    }
    fn pre(&mut self, t: u8, g: E, hp: u8, b: Bag) -> f64 {
        if t == 0 {
            return 0.;
        }
        let key = (t, g, hp, b);
        if let Some(&v) = self.tab.get(&key) {
            return v;
        }
        let mut v = 0.;
        for &(h, b, p) in self.r.deal(g.f, b).iter() {
            v += p * self
                .best(
                    t,
                    State {
                        g,
                        hp,
                        h,
                        b,
                        e: 3,
                        d: 0,
                    },
                )
                .0
        }
        self.tab.insert(key, v);
        v
    }
    fn q(&mut self, t: u8, s: State, y: Act) -> f64 {
        self.calls += 1;
        if y.x >= s.hp {
            return 0.;
        }
        let mut v = y.pay as f64;
        if y.extra {
            extra(self.r.a, s, y, |z, p| v += p * self.best(t, z).0)
        } else if t > 1 {
            eachpost(y.post, |g, p| v += p * self.pre(t - 1, g, s.hp - y.x, s.b))
        }
        v
    }
    fn best(&mut self, t: u8, s: State) -> (f64, Act) {
        let mut v = 1e5;
        let mut act = Act::default();
        for &y in self.r.menu(s).iter() {
            if y.pay as f64 >= v {
                continue;
            }
            let q = self.q(t, s, y);
            if q < v - 1e-11 {
                v = q;
                act = y
            }
        }
        (v, act)
    }
}

// A forecast conditions on revealed counts only. Conditional second fronts
// are averaged before taking the minimum for the first observation.
type Dist = Vec<(Bag, f64)>;
#[derive(Default)]
struct Marg {
    h: Dist,
    after: Dist,
}
#[derive(Default)]
struct Pair {
    rows: Vec<(Bag, f64, Dist)>,
    work: usize,
    tv: f64,
}
#[derive(Default)]
struct Supply {
    r: Rules,
    m: Map<(Bag, u8, u8), Rc<Marg>>,
    pair: Map<(Bag, u8, u8, i8), Rc<Pair>>,
    pool: Map<(Bag, u8, u8), Bag>,
}
impl Supply {
    fn marg(&mut self, b: Bag, f: u8, l: u8) -> Rc<Marg> {
        if let Some(v) = self.m.get(&(b, f, l)) {
            return v.clone();
        }
        let mut hs = BTreeMap::new();
        let mut rs = BTreeMap::new();
        for (r, p) in self.prev(b, f, l) {
            for &(h, z, w) in self.r.deal(f, r).iter() {
                *hs.entry(h).or_insert(0.) += p * w;
                *rs.entry(z).or_insert(0.) += p * w
            }
        }
        assert!((hs.values().sum::<f64>() - 1.).abs() < 1e-9);
        let o = Rc::new(Marg {
            h: hs.into_iter().collect(),
            after: rs.into_iter().collect(),
        });
        self.m.insert((b, f, l), o.clone());
        o
    }
    fn prev(&mut self, b: Bag, f: u8, l: u8) -> Dist {
        if l == 1 {
            vec![(b, 1.)]
        } else {
            self.marg(b, f, l - 1).after.clone()
        }
    }
    fn joint(&mut self, b: Bag, f: u8, l: u8, key: i8) -> Rc<Pair> {
        if let Some(v) = self.pair.get(&(b, f, l, key)) {
            return v.clone();
        }
        let mut mat = BTreeMap::new();
        let mut p2 = BTreeMap::new();
        let group = |h: Bag| {
            if key < 0 {
                h
            } else {
                let mut g = EMPTY;
                g[key as usize] = h[key as usize];
                g
            }
        };
        for (r, p) in self.prev(b, f, l) {
            for &(h, z, w) in self.r.deal(f, r).iter() {
                let row = mat.entry(group(h)).or_insert_with(BTreeMap::new);
                for &(k, _, u) in self.r.deal(f, z).iter() {
                    *row.entry(k).or_insert(0.) += p * w * u;
                    *p2.entry(k).or_insert(0.) += p * w * u
                }
            }
        }
        let mut o = Pair::default();
        for &(h, p) in &self.marg(b, f, l).h {
            let row = &mat[&group(h)];
            let m = row.values().sum::<f64>();
            let cond: Dist = row.iter().map(|(&k, &v)| (k, v / m)).collect();
            assert!((cond.iter().map(|x| x.1).sum::<f64>() - 1.).abs() < 1e-9);
            o.work += cond.len();
            o.tv += p
                * p2.iter()
                    .map(|(k, &v)| (row.get(k).copied().unwrap_or_default() / m - v).abs())
                    .sum::<f64>()
                * 0.5;
            o.rows.push((h, p, cond))
        }
        let o = Rc::new(o);
        self.pair.insert((b, f, l, key), o.clone());
        o
    }
    // B: integer quotas for a 5-slot period, largest remainders with stock
    // removed immediately. The remainder of a short period is held out on shuffle.
    fn quota(&mut self, b: Bag, f: u8, l: u8) -> Bag {
        let mut r = b;
        let mut h = EMPTY;
        for t in 1..=l {
            h = EMPTY;
            if len(r) < 5 {
                h = r;
                r = rest(self.r.a, f, h)
            }
            let n = len(r);
            let k = 5 - len(h);
            let mut give = EMPTY;
            let mut priority = [0usize; 10];
            for i in 0..10 {
                priority[i] = i;
                give[i] = r[i] * k / n
            }
            priority.sort_by_key(|&i| std::cmp::Reverse((r[i] * k % n, r[i], 9 - i)));
            for &i in &priority[..(k - len(give)) as usize] {
                give[i] += 1
            }
            r = delta(r, give);
            for j in 0..10 {
                h[j] += give[j]
            }
            assert_eq!(len(h), 5);
            self.pool.insert((b, f, t), h);
        }
        h
    }
}
#[derive(Default, Clone, Copy, Eq, PartialEq, Hash, Debug)]
enum Model {
    #[default]
    A1,
    Iid,
    A2,
    Ctrl,
    Time,
    Pool,
    Track(u8),
    Blind,
}
#[derive(Clone, Copy, Eq, PartialEq, Hash, Debug)]
struct Horizon {
    b: Bag,
    f: u8,
    l: u8,
    end: u8,
    pair: u8,
    blur: u32,
    target: u8,
    key: i8,
    pool: bool,
}
#[derive(Clone, Copy)]
struct Table {
    cost: VecHP,
    miss: VecHP,
}
impl Table {
    fn zero() -> Self {
        Self {
            cost: [0.; N],
            miss: [0.; N],
        }
    }
    fn tail() -> Self {
        let mut v = Self::zero();
        for h in 1..N {
            v.cost[h] = 3. + h as f64 * 0.32
        }
        v
    }
    fn add(&mut self, p: f64, v: &Self) {
        for i in 1..N {
            self.cost[i] += p * v.cost[i];
            self.miss[i] += p * v.miss[i]
        }
    }
}
const LAMBDA: f64 = 10.;
type Tab = Rc<Table>;
#[derive(Default)]
struct Forecast {
    sup: Supply,
    pre: Map<(Horizon, E), Tab>,
    opts: Map<(E, Bag, bool), Rc<Vec<Act>>>,
    windows: Map<(Model, Bag, E, u8), (u8, u32)>,
    hits: usize,
    arms: usize,
    blocks: usize,
}
fn attacks(post: E, n: u8) -> Vec<f64> {
    let mut states = BTreeMap::from([(post, 1.)]);
    let mut out = vec![];
    for _ in 0..n {
        let mut a = 0.;
        let mut future = BTreeMap::new();
        for (s, w) in states {
            eachpost(s, |g, p| {
                a += w * p * g.hit() as f64;
                *future.entry(g.next()).or_insert(0.) += p * w
            })
        }
        states = future;
        out.push(a)
    }
    out
}

impl Forecast {
    fn new(a: u8) -> Self {
        let mut o = Self::default();
        o.sup.r.a = a;
        o
    }
    fn horizon(&mut self, mode: Model, b: Bag, post: E, end: u8, target: u8) -> Horizon {
        let f = post.f;
        let mut u = Horizon {
            b,
            f,
            l: 1,
            end,
            pair: 0,
            blur: 0,
            target,
            key: -1,
            pool: false,
        };
        match mode {
            Model::Iid => {
                u.b = rest(self.sup.r.a, f, EMPTY);
                u.key = -2
            }
            Model::Pool => u.pool = true,
            Model::Track(k) => {
                u.pair = if end > 1 { 1 } else { 0 };
                u.key = k as i8
            }
            Model::Time | Model::A2 | Model::Ctrl => {
                let key = (mode, b, E { v: 0, ..post }, end);
                if let Some(&(j, avg)) = self.windows.get(&key) {
                    u.pair = j;
                    u.blur = avg;
                    return u;
                }
                let v = attacks(post, end);
                if mode == Model::Time {
                    u.blur = 1 + (v.iter().sum::<f64>() * 1000000. / end as f64).round() as u32
                } else {
                    let mut cand = vec![];
                    for j in 1..end.min(5) {
                        let p = self.sup.joint(b, f, j, -1);
                        if p.tv > 1e-9 {
                            let a = v[j as usize - 1];
                            let c = v[j as usize];
                            let risk =
                                (a.min(15.) * c.min(15.) + 0.01 * (a + c)) / (j as f64).sqrt();
                            cand.push((j, risk, p.work, p.tv));
                        }
                    }
                    cand.sort_by(|a, b| b.1.total_cmp(&a.1));
                    if let Some(&(j, _, w, tv)) = cand.first() {
                        u.pair = j;
                        if mode == Model::Ctrl {
                            u.pair = cand
                                .iter()
                                .skip(1)
                                .min_by_key(|z| {
                                    ((z.2.abs_diff(w) as f64 / w as f64 + (tv - z.3).abs())
                                        * 10000.) as usize
                                })
                                .map_or(0, |z| z.0)
                        }
                    }
                }
                self.windows.insert(key, (u.pair, u.blur));
            }
            _ => (),
        }
        u
    }
    fn before(&mut self, u: Horizon, post: E) -> Tab {
        let (a, b) = post.branch();
        let x = self.value(u, a);
        if let Some(g) = b {
            let mut r = Table::zero();
            r.add(0.5, &x);
            r.add(0.5, &self.value(u, g));
            Rc::new(r)
        } else {
            x
        }
    }
    fn options(&mut self, g: E, h: Bag, pool: bool) -> Rc<Vec<Act>> {
        self.opts
            .entry((g, h, pool))
            .or_insert_with(|| {
                if pool {
                    return Rc::new(quota_curve(g, h));
                }
                let mut h = h;
                if g.f > 0 {
                    h[8] = 0
                }
                let s = State {
                    g,
                    h,
                    e: 3,
                    hp: 100,
                    ..State::default()
                };
                let v = all(s, true);
                // Preserve actual block for timing counterfactuals.
                let mut a = Vec::new();
                for y in v {
                    if !a
                        .iter()
                        .any(|z: &Act| z.post == y.post && z.x >= y.x && z.block >= y.block)
                    {
                        a.push(y)
                    }
                }
                Rc::new(a)
            })
            .clone()
    }
    fn value(&mut self, mut u: Horizon, mut g: E) -> Tab {
        if u.l > u.end {
            return Rc::new(Table::tail());
        }
        if u.target < u.l {
            u.target = 0
        }
        if u.pair < u.l {
            u.pair = 0;
            if u.key >= 0 {
                u.key = -1
            }
        }
        g.v = g.v.min(u.end + 1 - u.l);
        if let Some(v) = self.pre.get(&(u, g)) {
            self.hits += 1;
            return v.clone();
        }
        let mut out = Table::zero();
        let mut later = Map::default();
        if u.pair == u.l {
            self.blocks += 1;
            let p = self.sup.joint(u.b, u.f, u.l, u.key);
            let mut subs = Map::default();
            let mut last = Map::default();
            for (h, w, cond) in &p.rows {
                let mut blend = Map::default();
                let y = if u.l == 1 && u.key >= 6 && h[u.key as usize] > 0 {
                    assert_eq!(u.target, 0);
                    self.active(u, g, *h, cond, &mut subs, &mut last)
                } else {
                    self.hand(u, g, *h, &mut blend, Some((cond, &mut subs, &mut last)))
                };
                out.add(*w, &y)
            }
        } else {
            let m = if u.pool {
                let h = self.sup.quota(u.b, u.f, u.l);
                Rc::new(Marg {
                    h: vec![(h, 1.)],
                    after: vec![],
                })
            } else {
                self.sup.marg(u.b, u.f, if u.key == -2 { 1 } else { u.l })
            };
            for &(h, p) in &m.h {
                let y = self.hand(u, g, h, &mut later, None);
                out.add(p, &y)
            }
        }
        let z = Rc::new(out);
        self.pre.insert((u, g), z.clone());
        z
    }
    fn hand(
        &mut self,
        u: Horizon,
        g: E,
        h: Bag,
        later: &mut Map<E, Tab>,
        mut pair: Option<(&Dist, &mut Map<(E, Bag), Tab>, &mut Map<E, Tab>)>,
    ) -> Table {
        let mut best = Table {
            cost: [1e6; N],
            miss: [0.; N],
        };
        best.cost[0] = 0.;
        let inc = if u.blur > 0 {
            (u.blur - 1) as f64 / 1000000.
        } else {
            g.hit() as f64
        };
        let next = Horizon { l: u.l + 1, ..u };
        for a in self.options(g, h, u.pool).iter() {
            let y = later.entry(a.post).or_insert_with(|| {
                if let Some((dist, sub, last)) = pair.as_mut() {
                    let mut avg = Table::zero();
                    eachpost(a.post, |post, p| {
                        for &(h2, w) in dist.iter() {
                            let v = sub
                                .entry((post, h2))
                                .or_insert_with(|| Rc::new(self.hand(next, post, h2, last, None)));
                            avg.add(w * p, v)
                        }
                    });
                    Rc::new(avg)
                } else {
                    self.before(next, a.post)
                }
            });
            self.arms += 1;
            let x = a.x as usize;
            let pay = (inc - a.block as f64).max(0.);
            for i in 1..=x {
                best.cost[i] = 0.;
                best.miss[i] = 0.
            }
            for i in x + 1..N {
                let c = pay + y.cost[i - x];
                let m = if u.target == u.l { 1. } else { y.miss[i - x] };
                if c + LAMBDA * m < best.cost[i] + LAMBDA * best.miss[i] - 1e-10 {
                    best.cost[i] = c;
                    best.miss[i] = m
                }
            }
        }
        best
    }
}
// B has no per-hand action tree. For each output, integer inventory
// constrains paid strikes and the best remaining defense.
fn quota_curve(g: E, b: Bag) -> Vec<Act> {
    let mut v = vec![];
    for bash in 0..=b[2] {
        let mut z = g;
        let mut x = 0;
        if bash > 0 {
            let (_, y, _, _, p) = play(z, 2);
            z = p;
            x = y
        }
        for s in 0..=b[0].min(3 - 2 * bash) {
            if s > 0 {
                let (_, y, _, _, p) = play(z, 0);
                z = p;
                x += y
            }
            v.push(Act {
                x,
                block: 5 * b[1].min(3 - 2 * bash - s),
                post: z.next(),
                ..Act::default()
            })
        }
    }
    if b[4] > 0 {
        let (_, x, _, _, p) = play(g, 4);
        v.push(Act {
            x,
            post: p.next(),
            ..Act::default()
        })
    }
    v
}

#[derive(Clone, Copy, Default, Debug)]
struct Bid {
    a: Act,
    q: f64,
    miss: f64,
    src: u8,
}
impl Bid {
    fn score(&self) -> f64 {
        self.q + LAMBDA * self.miss
    }
}
fn cheap(s: State, y: Act) -> i32 {
    if y.x >= s.hp {
        -100000
    } else {
        y.pay as i32 * 10
            - y.x as i32 * 4
            - 12 * y.post.v as i32
            - 16 * y.post.f as i32
            - 10 * y.extra as i32
    }
}
fn best(b: &[Bid]) -> Bid {
    *b.iter()
        .min_by_key(|y| {
            (
                (y.score() * 1e9).round() as i64,
                std::cmp::Reverse(y.a.x),
                std::cmp::Reverse(y.a.post.v),
                y.a.pay,
                y.a.w,
            )
        })
        .unwrap()
}
struct Actor {
    r: Rules,
    f: Forecast,
    model: Model,
    end: u8,
    mode: String,
    proof: Option<op3::Tail>,
    trials: usize,
    closed: usize,
    remaining: u8,
    offered: usize,
    chosen: usize,
    decisions: usize,
    quotes: usize,
    cache: Map<State, Bid>,
    exact: Reference,
    cert_ns: u128,
    denied: i8,
}
impl Actor {
    fn new(a: u8, name: &str, end: u8) -> Self {
        let model = match name {
            "iid" => Model::Iid,
            "A1" | "soft2" | "soft3" | "soft4" | "near" => Model::A1,
            "time" => Model::Time,
            "pool" => Model::Pool,
            "ctrl" => Model::Ctrl,
            _ if name.starts_with("due") => Model::A1,
            "greedy" => Model::Blind,
            _ if name.starts_with('K') => Model::Track(name[1..].parse().unwrap()),
            _ => Model::A2,
        };
        Self {
            r: Rules::new(a),
            f: Forecast::new(a),
            model,
            end,
            mode: name.into(),
            proof: None,
            trials: 0,
            closed: 0,
            remaining: 0,
            offered: 0,
            chosen: 0,
            decisions: 0,
            quotes: 0,
            cache: Map::default(),
            exact: Reference::new(a),
            cert_ns: 0,
            denied: -1,
        }
    }
    fn price(&mut self, s: State, y: Act, m: Model, target: u8) -> Bid {
        self.quotes += 1;
        let mut z = Bid {
            a: y,
            ..Bid::default()
        };
        if y.x >= s.hp {
            return z;
        }
        if m == Model::Blind {
            z.q = cheap(s, y) as f64 / 10.;
            return z;
        }
        if y.extra {
            extra(self.r.a, s, y, |t, p| {
                let q = self.pick(t);
                z.q += p * q.q;
                z.miss += p * q.miss
            });
            return z;
        }
        let k = (s.hp - y.x) as usize;
        let mut h = self.f.horizon(m, s.b, y.post, self.end, target);
        if matches!(
            self.mode.as_str(),
            "clock" | "plan" | "plan0" | "demand" | "wideC" | "equal"
        ) && m == Model::A2
            && s.hp <= 36
            && self.end > 1
            && self.f.sup.joint(s.b, s.g.f, 1, -1).tv > 1e-9
        {
            h.pair = 1
        }
        let v = self.f.before(h, y.post);
        z.q = y.pay as f64 + v.cost[k];
        z.miss = v.miss[k];
        z
    }
    fn shortlist(&mut self, s: State, menu: &[Act]) -> Vec<Bid> {
        let mut moves = menu.to_vec();
        moves.sort_by_key(|&a| cheap(s, a));
        // Width 1, one ordinary extra slot, or the same slot filled by the best
        // legal cost among competing soft deadline plans. Reprice with A2.
        if matches!(self.mode.as_str(), "plan" | "plan0" | "demand") {
            let mut nominated = Vec::<Bid>::new();
            let mut offer = |a: Act, src: u8| {
                if !nominated.iter().any(|z| z.a == a) && nominated.len() < 4 {
                    nominated.push(Bid {
                        a,
                        src,
                        ..Bid::default()
                    })
                }
            };
            // The defensive plan pays the minimum possible now. The others
            // optimise the revealed demand under alternative time constraints.
            let hold = *moves
                .iter()
                .min_by_key(|v| (v.pay, std::cmp::Reverse(v.x)))
                .unwrap();
            offer(hold, 0);
            let mut ts = vec![0u8];
            if self.mode != "plan0" {
                let forecast = attacks(s.g.next(), 4);
                let mut candidates = [1u8, 2, 3, 4];
                candidates.sort_by(|a, b| {
                    forecast[*b as usize - 1].total_cmp(&forecast[*a as usize - 1])
                });
                ts.extend(candidates)
            }
            for t in ts {
                let mut all = vec![];
                for &a in &moves {
                    all.push(self.price(s, a, Model::A1, t))
                }
                offer(best(&all).a, t + 1)
            }
            if self.mode == "demand" {
                let c = moves[0];
                let alt = nominated
                    .into_iter()
                    .filter(|x| x.a != c)
                    .map(|mut x| {
                        x.q = self.price(s, x.a, Model::A1, 0).q;
                        x
                    })
                    .min_by(|a, b| a.q.total_cmp(&b.q));
                nominated = vec![Bid {
                    a: c,
                    ..Bid::default()
                }];
                if let Some(mut x) = alt {
                    x.src = 1;
                    nominated.push(x)
                }
            }
            return nominated
                .iter()
                .map(|b| {
                    let mut q = self.price(s, b.a, self.model, 0);
                    q.src = b.src;
                    q
                })
                .collect();
        }
        let n = match self.mode.as_str() {
            "base" | "ask" | "ask0" => 1,
            "wide" | "wideC" => 2,
            "w4" | "equal" => 4,
            _ => moves.len(),
        };
        let mut bids = vec![];
        let mut target = if self.mode.starts_with("soft") {
            self.mode[4..].parse().unwrap()
        } else {
            0
        };
        if self.mode.starts_with("due") {
            target = self.remaining
        }
        if self.mode == "near" {
            target = 1
        }
        for &a in moves.iter().take(n) {
            bids.push(self.price(s, a, self.model, target))
        }
        if matches!(self.mode.as_str(), "ask" | "ask0") && moves.len() > 1 {
            let mut winner = None;
            for &t in if self.mode == "ask" {
                &[1, 2, 3, 4][..]
            } else {
                &[0][..]
            } {
                let mut options = Vec::new();
                for &a in &moves {
                    options.push(self.price(s, a, Model::A1, t))
                }
                let mut v = best(&options);
                v.src = t + 1;
                // Compare plans at full cost, removing the nomination bonus.
                if v.a != bids[0].a && winner.map_or(true, |w: Bid| v.q < w.q - 1e-9) {
                    winner = Some(v)
                }
            }
            if let Some(v) = winner {
                let mut b = self.price(s, v.a, self.model, 0);
                b.src = v.src;
                self.offered += 1;
                bids.push(b)
            }
        }
        bids
    }
    fn decide(&mut self, s: State) -> (Bid, Vec<Bid>) {
        self.decisions += 1;
        let menu = self.r.menu(s);
        let mut bids = if self.denied < 0 {
            self.shortlist(s, &menu)
        } else {
            let v: Vec<_> = all(s, false)
                .into_iter()
                .filter(|a| a.used[self.denied as usize] == 0)
                .collect();
            self.shortlist(s, &reduced(&v, s.hp))
        };
        let mut z = best(&bids);
        if self.mode == "tail" && s.hp <= 18 && z.a.x < s.hp && s.e == 3 {
            let now = Instant::now();
            self.trials += 1;
            let proof = self.proof.get_or_insert_with(|| op3::Tail::new(self.r.a));
            if let Some(w) = proof.certify(s) {
                self.closed += 1;
                let y = all(s, false)
                    .into_iter()
                    .find(|a| a.w == w)
                    .expect("tail action must bind");
                let mut b = self.price(s, y, self.model, 0);
                b.src = 9;
                if !bids.iter().any(|x| x.a == y) {
                    bids.push(b)
                }
                z = b;
            }
            self.cert_ns += now.elapsed().as_nanos()
        }
        if z.src > 0 && z.src < 9 {
            self.chosen += 1
        }
        (z, bids)
    }
    fn pick(&mut self, s: State) -> Bid {
        if let Some(v) = self.cache.get(&s) {
            return *v;
        }
        let v = if self.mode == "ref" {
            let (q, a) = self.exact.best(self.end, s);
            Bid {
                a,
                q,
                ..Bid::default()
            }
        } else {
            self.decide(s).0
        };
        self.cache.insert(s, v);
        v
    }
}

fn observation(i: u8, l: &str) -> (State, u32) {
    let a: Vec<u32> = l.split_whitespace().map(|x| x.parse().unwrap()).collect();
    assert_eq!(a.len(), 30);
    let x: Vec<u8> = a[..29].iter().map(|v| *v as u8).collect();
    let g = E {
        i,
        m: x[1],
        s: x[2],
        w: x[3],
        q: x[4],
        v: x[5],
        f: x[6],
    };
    (
        State {
            g,
            hp: x[0],
            h: x[7..17].try_into().unwrap(),
            b: x[17..27].try_into().unwrap(),
            e: x[27],
            d: x[28],
        },
        a[29],
    )
}
fn query(i: u8, a: u8, depth: u8, end: u8, level: u8, names: &[&str]) {
    let mut rf = Reference::new(a);
    let mut actors = names
        .iter()
        .map(|n| Actor::new(a, n, end))
        .collect::<Vec<_>>();
    for (j, line) in io::stdin().lock().lines().enumerate() {
        let (s, actual) = observation(i, &line.unwrap());
        let (v, opt) = rf.best(depth, s);
        let allmoves = all(s, false);
        let raw = allmoves
            .iter()
            .map(|&y| rf.q(depth, s, y))
            .fold(1e6, f64::min);
        assert!((raw - v).abs() < 1e-7);
        if actual > 0 {
            let &y = allmoves
                .iter()
                .find(|z| z.w == actual)
                .expect("historical commitment");
            println!(
                "H,{j},{},{},{},{},{:.12},{:.12}",
                path(y.w),
                path(opt.w),
                y.pay,
                y.x,
                rf.q(depth, s, y),
                v
            );
        }
        for model in &mut actors {
            let (bid, bids) = model.decide(s);
            let floor = bids.iter().map(|z| rf.q(depth, s, z.a)).fold(1e6, f64::min);
            println!(
                "Q,{j},{},{},{},{:.12},{:.12},{:.12},{:.12},{},{}",
                model.mode,
                path(bid.a.w),
                bid.src,
                rf.q(depth, s, bid.a),
                v,
                floor,
                bid.q,
                bid.a.pay,
                bid.a.x
            )
        }
        if level > 0 {
            let mut p = Actor::new(a, "A1", end);
            for t in 0..=4 {
                let menu = p.r.menu(s);
                let bids: Vec<_> = menu.iter().map(|&y| p.price(s, y, Model::A1, t)).collect();
                let z = best(&bids);
                for y in bids {
                    println!(
                        "PRICE,{j},{t},{},{},{},{},{:.10},{:.10},{:.10},{:.10},{:.10}",
                        path(y.a.w),
                        (y.a == z.a) as u8,
                        y.a.pay,
                        y.a.x,
                        y.q,
                        y.miss,
                        y.score(),
                        rf.q(depth, s, y.a),
                        v
                    )
                }
            }
        }
        if level > 1 {
            for &y in &allmoves {
                println!(
                    "RAW,{j},{},{},{},{},{:.12}",
                    path(y.w),
                    y.pay,
                    y.x,
                    y.block,
                    rf.q(depth, s, y)
                )
            }
        }
    }
}

// Only the evaluator owns this stream. Keyed by public step for paired trajectories.
// Fixed synthetic uniforms for measurements, never reused as the truth distribution.
fn uniform(seed: u64, t: u8, k: u8) -> f64 {
    let mut x = (seed * 257 + t as u64 * 8 + k as u64).wrapping_mul(0x9E3779B97F4A7C15);
    x = (x ^ (x >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    x = (x ^ (x >> 27)).wrapping_mul(0x94d049bb133111eb);
    ((x ^ (x >> 31)) >> 11) as f64 / 9007199254740992.
}
#[derive(Default)]
struct Run {
    loss: u32,
    count: [u8; 10],
    turns: u8,
    steps: u8,
    first: u32,
    initial: u128,
    spent: u128,
    drawn: [u8; 10],
}
fn roll(
    actor: &mut Actor,
    r: &mut Rules,
    i: u8,
    mut hp: u8,
    seed: u64,
    ban: i8,
    window: u8,
) -> Run {
    let mut g = initial(i);
    let mut bag = op3::deck_(r.a);
    let mut run = Run::default();
    for t in 1..=24 {
        let mut u = uniform(seed, t, 0);
        let &(h, b, _) = r
            .deal(g.f, bag)
            .iter()
            .find(|x| {
                u -= x.2;
                u < 0.
            })
            .unwrap();
        let mut s = State {
            g,
            hp,
            h,
            b,
            e: 3,
            d: 0,
        };
        run.turns = t;
        if t <= window {
            for j in 0..10 {
                run.drawn[j] += h[j]
            }
        }
        let mut j = 0;
        loop {
            let tick = Instant::now();
            actor.denied = if t <= window { ban } else { -1 };
            if actor.denied >= 0 {
                actor.cache.clear()
            }
            let z = if ban < 0 {
                actor.pick(s)
            } else {
                actor.decide(s).0
            };
            let elapsed = tick.elapsed().as_nanos();
            let y = z.a;
            run.spent += elapsed;
            run.steps += 1;
            if run.steps == 1 {
                run.initial = elapsed;
                run.first = y.w
            }
            if t <= window {
                for k in 0..10 {
                    run.count[k] += y.used[k]
                }
            }
            run.loss += y.pay as u32;
            if s.hp <= y.x {
                return run;
            }
            if y.extra {
                j += 1;
                let mut v = uniform(seed, t, j);
                let mut draw = None;
                extra(r.a, s, y, |u, p| {
                    v -= p;
                    if v < 0. && draw.is_none() {
                        draw = Some(u)
                    }
                });
                let next = draw.unwrap();
                if t <= window {
                    for k in 0..10 {
                        run.drawn[k] += next.h[k] - (s.h[k] - y.used[k])
                    }
                }
                s = next;
            } else {
                let (a, b) = y.post.branch();
                g = if uniform(seed, t, 6) < 0.5 {
                    a
                } else {
                    b.unwrap_or(a)
                };
                hp = s.hp - y.x;
                bag = s.b;
                break;
            }
        }
    }
    panic!("uncompleted replay")
}
fn nominate(i: u8, a: u8, hp: u8, n: u8, emit: bool) -> u8 {
    let mut r = Rules::new(a);
    let ks = [0, 1, 2, 3 + a];
    let mut costs = [0i32; 4];
    let mut policy = Actor::new(a, "A1", 2);
    let now = Instant::now();
    let mut paid = 0u64;
    for row in 0..n {
        let seed = 210000 + row as u64;
        policy.cache.clear();
        let base = roll(&mut policy, &mut r, i, hp, seed, -1, 3);
        for (j, &k) in ks.iter().enumerate() {
            policy.cache.clear();
            let denied = roll(&mut policy, &mut r, i, hp, seed, k as i8, 3);
            assert_eq!(denied.count[k as usize], 0);
            let x = base.loss as i32;
            let y = denied.loss as i32;
            costs[j] += y - x;
            paid += denied.steps as u64;
            if emit {
                println!(
                    "ABLATE,{hp},{row},{k},{x},{y},{},{},{},{},{}",
                    base.drawn[k as usize],
                    base.count[k as usize],
                    base.turns,
                    denied.turns,
                    denied.steps
                )
            }
        }
    }
    let k = ks[(0..4).max_by_key(|&j| (costs[j], 4 - j)).unwrap()];
    if emit {
        println!("NOM,{hp},{k},{n},{paid},{}", now.elapsed().as_micros())
    }
    k
}
#[cfg(windows)]
fn cpu() -> u64 {
    #[link(name = "kernel32")]
    extern "system" {
        fn GetCurrentProcess() -> isize;
        fn GetProcessTimes(h: isize, c: *mut u64, e: *mut u64, k: *mut u64, u: *mut u64) -> i32;
    }
    unsafe {
        let (mut c, mut e, mut k, mut u) = (0, 0, 0, 0);
        assert_ne!(
            GetProcessTimes(GetCurrentProcess(), &mut c, &mut e, &mut k, &mut u),
            0
        );
        100 * (k + u)
    }
}
#[cfg(not(windows))]
fn cpu() -> u64 {
    0
}
fn bench(i: u8, a: u8, hp: u8, depth: u8, end: u8, n: u8, names: &[&str]) {
    let mut r = Rules::new(a);
    for j in 0..n {
        let mut order = names.to_owned();
        if j % 2 == 1 {
            order.reverse()
        }
        for name in order {
            let seed = 73000 + (j / 2) as u64;
            let c = cpu();
            let now = Instant::now();
            let model = if name == "sim" {
                format!("K{}", nominate(i, a, hp, 12, false))
            } else {
                name.into()
            };
            let mut actor = Actor::new(a, &model, if name == "ref" { depth } else { end });
            let setup = now.elapsed().as_nanos();
            let play = roll(&mut actor, &mut r, i, hp, seed, -1, 3);
            let full = play.spent + setup;
            let detail = measure(&actor);
            let exact = actor.exact.tab.len();
            let edges = actor.exact.calls;
            let wall = now.elapsed().as_nanos();
            let cpu = cpu() - c;
            println!(
                "BENCH,{hp},{j},{name},{},{},{},{},{full},{wall},{cpu},{exact},{edges},{detail}",
                path(play.first),
                play.loss,
                play.steps,
                play.initial + setup
            );
        }
    }
}

// Restore an actual first future play of P/R/F when it is the tracked
// resource. Rebuild the forecast from its *changed* bag after resolution.
// If P kills before revealing, the corresponding vector entries are zero.
impl Forecast {
    fn active(
        &mut self,
        u: Horizon,
        g: E,
        h: Bag,
        cond: &Dist,
        sub: &mut Map<(E, Bag), Tab>,
        last: &mut Map<E, Tab>,
    ) -> Table {
        let k = u.key as usize;
        let (_, b, _) = *self.sup.r.deal(g.f, u.b).iter().find(|z| z.0 == h).unwrap();
        let s = State {
            g,
            hp: 100,
            h,
            b,
            e: 3,
            d: 0,
        };
        let mut best = Table {
            cost: [1e6; N],
            miss: [0.; N],
        };
        best.cost[0] = 0.;
        for &y in self.sup.r.menu(s).iter() {
            let mut v = Table::zero();
            if y.extra {
                extra(self.sup.r.a, s, y, |p, w| {
                    let mut z = Table {
                        cost: [1e6; N],
                        miss: [0.; N],
                    };
                    z.cost[0] = 0.;
                    for &a in self.sup.r.menu(p).iter() {
                        assert!(!a.extra);
                        let q = self.before(
                            Horizon {
                                l: 1,
                                end: u.end - 1,
                                b: p.b,
                                f: a.post.f,
                                pair: 0,
                                key: -1,
                                ..u
                            },
                            a.post,
                        );
                        for i in 1..N {
                            let c = if i <= a.x as usize {
                                0.
                            } else {
                                a.pay as f64 + q.cost[i - a.x as usize]
                            };
                            z.cost[i] = z.cost[i].min(c)
                        }
                    }
                    for i in y.x as usize + 1..N {
                        v.cost[i] += w * z.cost[i - y.x as usize]
                    }
                })
            } else {
                let mut tail = Table::zero();
                if k == 8 && y.used[k] > 0 {
                    tail.add(
                        1.,
                        &self.before(
                            Horizon {
                                l: 1,
                                end: u.end - 1,
                                b,
                                f: y.post.f,
                                pair: 0,
                                key: -1,
                                ..u
                            },
                            y.post,
                        ),
                    )
                } else {
                    eachpost(y.post, |post, p| {
                        for &(h2, w) in cond {
                            let q = sub.entry((post, h2)).or_insert_with(|| {
                                Rc::new(self.hand(Horizon { l: 2, ..u }, post, h2, last, None))
                            });
                            tail.add(p * w, q)
                        }
                    })
                }
                for i in y.x as usize + 1..N {
                    v.cost[i] = y.pay as f64 + tail.cost[i - y.x as usize]
                }
            }
            for i in 1..N {
                best.cost[i] = best.cost[i].min(v.cost[i])
            }
        }
        best
    }
}

#[derive(Default)]
struct Total {
    loss: f64,
    miss: f64,
    rank: f64,
    reach: f64,
    wrong: f64,
    n: usize,
    mass: f64,
    td: f64,
    sd: f64,
    mean: f64,
    propose: f64,
    accept: f64,
    unc: f64,
    low: f64,
    cdf: [f64; 8],
}
fn initial(i: u8) -> E {
    E {
        i,
        w: (i == 5) as u8,
        ..E::default()
    }
}
fn freeze(x: &mut BTreeMap<State, f64>, s: State, p: f64) {
    *x.entry(s).or_default() += p
}
fn fmt(s: State) -> String {
    format!(
        "{},{},{},{},{},{},{},{},{},{},{},{}",
        s.g.i,
        s.hp,
        s.g.m,
        s.g.s,
        s.g.w,
        s.g.q,
        s.g.v,
        s.g.f,
        show(s.h),
        show(s.b),
        s.e,
        s.d
    )
}
fn describe(s: State, t: u8, p: f64, chosen: Bid, q: f64, v: f64, m: f64, best: Act) -> String {
    format!(
        "{},{},{:.13e},{},{},{},{},{:.10},{:.10},{:.10},{:.10}",
        fmt(s),
        t,
        p,
        path(chosen.a.w),
        path(best.w),
        chosen.a.pay,
        chosen.a.x,
        chosen.q,
        q,
        v,
        m
    )
}
fn sweep(actor: &mut Actor, rf: &mut Reference, i: u8, hp: u8, depth: u8, level: u8) -> Total {
    let a = actor.r.a;
    let b = op3::deck_(a);
    let start = initial(i);
    let mut t = Total::default();
    t.low = rf.pre(depth, start, hp, b);
    let mut worst = (0., String::new());
    let mut weighted = worst.clone();
    let mut todo = BTreeMap::new();
    let mut scorer = Rules::new(a);
    for &(h, b, p) in scorer.deal(0, b).iter() {
        freeze(
            &mut todo,
            State {
                g: start,
                hp,
                h,
                b,
                e: 3,
                d: 0,
            },
            p,
        )
    }
    for j in 1..=depth {
        if todo.is_empty() {
            break;
        }
        if actor.mode.starts_with("due") {
            actor.remaining = actor.mode[3..].parse::<u8>().unwrap().saturating_sub(j);
            actor.cache.clear()
        }
        let mut aft = BTreeMap::new();
        for energy in (0..=3).rev() {
            let mut reveal = BTreeMap::new();
            for (s, p) in todo {
                assert!(s.e <= energy);
                if s.e < energy {
                    freeze(&mut reveal, s, p);
                    continue;
                }
                let (z, menu) = actor.decide(s);
                let y = z.a;
                let (v, opt) = rf.best(depth - j + 1, s);
                let q = rf.q(depth - j + 1, s, y);
                let floor = if matches!(
                    actor.mode.as_str(),
                    "base"
                        | "wide"
                        | "w4"
                        | "ask"
                        | "ask0"
                        | "demand"
                        | "plan"
                        | "plan0"
                        | "wideC"
                        | "equal"
                ) {
                    menu.iter()
                        .map(|k| rf.q(depth - j + 1, s, k.a))
                        .fold(1e6, f64::min)
                } else {
                    v
                };
                assert!(floor >= v - 1e-7 && q >= floor - 1e-7);
                t.n += 1;
                t.reach += p;
                t.loss += p * y.pay as f64;
                t.miss += p * (floor - v);
                t.rank += p * (q - floor);
                if menu.iter().any(|z| z.src > 0 && z.src < 9) {
                    t.propose += p
                }
                if z.src > 0 && z.src < 9 {
                    t.accept += p
                }
                if z.src == 9 {
                    t.sd += p;
                    if best(&menu).a != z.a {
                        t.td += p
                    }
                }
                if q > v + 1e-8 {
                    t.wrong += p
                }
                if j == 1 && s.e == 3 && level > 0 {
                    println!(
                        "OPEN,{},{}",
                        describe(s, j, p, z, q, v, floor, opt),
                        actor.mode
                    )
                }
                if level > 1 && q > v + 1e-7 {
                    println!(
                        "ERROR,{},{}",
                        describe(s, j, p, z, q, v, floor, opt),
                        actor.mode
                    )
                }
                if q - v > worst.0 {
                    worst = (q - v, describe(s, j, p, z, q, v, floor, opt))
                }
                if p * (q - v) > weighted.0 {
                    weighted = (p * (q - v), describe(s, j, p, z, q, v, floor, opt))
                }
                if y.x >= s.hp {
                    t.mean += j as f64 * p;
                    for c in j as usize..=8 {
                        t.cdf[c - 1] += p
                    }
                    continue;
                }
                if y.extra {
                    extra(a, s, y, |state, r| freeze(&mut reveal, state, p * r))
                } else {
                    eachpost(y.post, |g, r| {
                        *aft.entry((g, s.hp - y.x, s.b)).or_insert(0.) += p * r
                    })
                }
            }
            todo = reveal;
        }
        assert!(todo.is_empty());
        for ((g, hp, b), p) in aft {
            if j == depth {
                t.mass += p;
                t.unc += p * hp as f64;
                continue;
            }
            for &(h, b, w) in scorer.deal(g.f, b).iter() {
                freeze(
                    &mut todo,
                    State {
                        g,
                        hp,
                        h,
                        b,
                        e: 3,
                        d: 0,
                    },
                    p * w,
                )
            }
        }
    }
    assert!(
        (t.loss - t.low - t.miss - t.rank).abs() < 0.000001,
        "telescoping sum"
    );
    if worst.0 > 1e-8 {
        println!("WORST,{},{}", worst.1, actor.mode);
        println!("WEIGHT,{},{}", weighted.1, actor.mode)
    }
    t
}
fn measure(actor: &Actor) -> String {
    let f = &actor.f;
    format!(
        "{},{},{},{},{},{},{},{},{},{},{},{},{},{},{}",
        actor.decisions,
        actor.quotes,
        f.sup.r.draw.len(),
        f.sup.m.len(),
        f.sup.pair.len(),
        f.pre.len(),
        f.opts.len(),
        f.arms,
        f.blocks,
        f.hits,
        actor.r.raw,
        actor.r.kept,
        actor.trials,
        actor.closed,
        actor.cert_ns
    )
}
fn calc(i: u8, a: u8, hps: &[u8], depth: u8, end: u8, level: u8, modes: &[&str]) {
    let mut rf = Reference::new(a);
    for &hp in hps {
        let time = Instant::now();
        let val = rf.pre(depth, initial(i), hp, op3::deck_(a));
        println!(
            "ORACLE,{hp},{depth},{val:.13},{},{},{},{}",
            time.elapsed().as_micros(),
            rf.tab.len(),
            rf.calls,
            rf.r.raw
        );
    }
    for m in modes {
        let mut actor = Actor::new(a, m, end);
        for &hp in hps {
            let time = Instant::now();
            let t = sweep(&mut actor, &mut rf, i, hp, depth, level);
            let us = time.elapsed().as_micros();
            println!(
                "CDF,{hp},{m},{}",
                t.cdf.map(|v| format!("{v:.10}")).join(",")
            );
            println!("VALUE,{hp},{depth},{end},{m},{:.13},{:.13},{:.13},{:.13},{:.13e},{:.10},{:.10},{:.10},{:.10},{:.10},{:.10},{:.10},{},{},{}",t.low,t.loss,t.miss,t.rank,t.mass,t.reach,t.wrong,t.mean,t.propose,t.accept,t.sd,t.td,t.n,us,measure(&actor))
        }
    }
}
fn main() {
    let args = std::env::args().skip(1).collect::<Vec<_>>();
    let i = args[1].parse().unwrap();
    let a = args[2].parse().unwrap();
    let hps: Vec<u8> = args[3].split(',').map(|v| v.parse().unwrap()).collect();
    let d = args[4].parse().unwrap();
    let end = args[5].parse().unwrap();
    let level = args[6].parse().unwrap();
    let names: Vec<_> = args[7].split(',').collect();
    match args[0].as_str() {
        "bench" => bench(i, a, hps[0], d, end, level, &names),
        "nom" => {
            for hp in hps {
                nominate(i, a, hp, level, true);
            }
        }
        "query" => query(i, a, d, end, level, &names),
        "eval" => calc(i, a, &hps, d, end, level, &names),
        _ => unreachable!(),
    }
}
