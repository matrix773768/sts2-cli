// All observable follow-ups of a small two-decision menu. The reader
// computes rational values from the graph, without Monte Carlo tickets.
use std::fmt::Write as _;
fn boundary(g: &Game, s: State, f: Front) -> Front {
    if f.len <= 1 {
        return f;
    }
    let mut t = s;
    let mut spent = 0;
    let mut path = 0;
    for i in 0..f.len {
        let a = (f.path >> (8 * i)) as u8;
        let view = generation_view(g, &t).unwrap();
        let m = play(view.as_ref().unwrap_or(g), t, a);
        spent += m.cost as u32;
        path |= (a as u128) << (8 * i);
        t = m.state;
        if m.turn || m.draw > 0 || t.won() || t.x[FORK] > 0 || forced_only(&t) || t.x[CHOICE] > 0 {
            return Front {
                m,
                path,
                len: i + 1,
                spent,
                turns: m.turn as u8,
            };
        }
    }
    f
}
fn path9(f: Front) -> Vec<u8> {
    f.path.to_le_bytes()[..f.len as usize].to_vec()
}
fn inventory(p: &mut Propose, s: State, width: usize, cap: usize) -> Option<Vec<Front>> {
    p.style = 2;
    let mut out = vec![boundary(p.game, s, p.greedy(s, 180)?)];
    if width == 0 || forced_only(&s) || out[0].m.state.won() && out[0].spent == 0 {
        return Some(out);
    }
    p.style = 0;
    for o in p.alternatives(s, width + 1, cap) {
        let a = boundary(p.game, s, o.f);
        if !out.iter().any(|b| a.m == b.m && a.spent == b.spent) {
            out.push(a);
            if out.len() > width {
                break;
            }
        }
    }
    p.style = 2;
    Some(out)
}
fn validate9(g: &Game, s: State, f: Front) -> Option<(u64, Vec<(State, u64)>)> {
    let (m, c) = advance(g, s, &path9(f), true);
    assert!(m == f.m && c == f.spent as u64);
    if m.state.won() {
        return Some((1, vec![]));
    }
    let view = generation_view(g, &m.state).unwrap();
    let g = view.as_ref().unwrap_or(g);
    if generation_mass(&m).is_some_and(|n| n > 1000)
        || DealTickets::new(g, m).is_some_and(|q| q.total() > 30000)
    {
        return None;
    }
    let (d, a) = branches(g, m, false);
    if a.len() > 500 {
        return None;
    }
    let (e, b) = branches(g, m, true);
    assert_eq!(d, e);
    let mut mass = HashMap::<State, u64>::default();
    for (t, w) in a {
        *mass.entry(t).or_default() += w
    }
    assert!(mass.values().sum::<u64>() == d && d > 0);
    for (t, w) in &b {
        let v = mass.get_mut(t).unwrap();
        *v = v.checked_sub(*w).unwrap()
    }
    assert!(mass.values().all(|&w| w == 0));
    Some((d, b))
}
struct Forest<'a> {
    p: Propose<'a>,
    limit: usize,
    width: usize,
    base: HashMap<State, usize>,
    menus: HashMap<State, Vec<usize>>,
    calls: usize,
    atoms: usize,
    ids: usize,
    trace: String,
}
impl Forest<'_> {
    fn branch(&mut self, s: State, f: Front, depth: usize) -> Option<usize> {
        if depth >= 36 || self.calls >= self.limit || self.atoms > 20 * self.limit {
            return None;
        }
        self.calls += 1;
        let (den, rows) = validate9(self.p.game, s, f)?;
        self.atoms += rows.len();
        let mut edges = String::new();
        for (y, w) in rows {
            if y.won() {
                continue;
            }
            let child = self.base(y, depth + 1)?;
            write!(edges, " {child} {w}").unwrap();
        }
        self.ids += 1;
        writeln!(
            self.trace,
            "N {} {} {} {} {}{}",
            self.ids, f.path, f.len, f.spent, den, edges
        )
        .unwrap();
        Some(self.ids)
    }
    fn base(&mut self, s: State, depth: usize) -> Option<usize> {
        if let Some(&i) = self.base.get(&s) {
            return Some(i);
        }
        self.p.style = 2;
        let first = self.p.greedy(s, 180)?;
        let first = boundary(self.p.game, s, first);
        let j = self.branch(s, first, depth)?;
        self.base.insert(s, j);
        Some(j)
    }
    fn menu(&mut self, s: State) -> Option<Vec<usize>> {
        if let Some(k) = self.menus.get(&s) {
            return Some(k.clone());
        }
        let fs = inventory(&mut self.p, s, self.width, 720)?;
        let mut out = vec![self.base(s, 0)?];
        for &f in &fs[1..] {
            out.push(self.branch(s, f, 0)?)
        }
        self.menus.insert(s, out.clone());
        Some(out)
    }
    fn expand(&mut self, s: State) -> Option<usize> {
        let roots = inventory(&mut self.p, s, self.width, 720)?;
        for (i, &f) in roots.iter().enumerate() {
            let (d, rows) = validate9(self.p.game, s, f)?;
            let mut data = String::new();
            writeln!(data, "A {i} {} {} {} {d}", f.path, f.len, f.spent).unwrap();
            for (t, w) in rows {
                if t.won() {
                    continue;
                }
                let set = self.menu(t)?;
                write!(data, "B {i} {w}").unwrap();
                for u in set {
                    write!(data, " {u}").unwrap()
                }
                writeln!(data).unwrap();
            }
            self.trace.push_str(&data);
        }
        Some(roots.len())
    }
}
pub(super) fn exact9(g: &Game, s: State, x: &mut Tokens) {
    let n: usize = num(x);
    for _ in 0..n {
        let _: u8 = num(x);
    }
    assert_eq!(s.x[121], 0);
    let (width, limit) = (num(x), num(x));
    let start = Instant::now();
    let mut f = Forest {
        p: Propose::new(g, s),
        width,
        limit,
        base: HashMap::default(),
        menus: HashMap::default(),
        calls: 0,
        atoms: 0,
        ids: 0,
        trace: String::new(),
    };
    if let Some(k) = f.expand(s) {
        println!(
            "root {} {} {} {} {} {}",
            k,
            f.calls,
            f.atoms,
            f.p.w.nodes,
            f.p.w.edges,
            start.elapsed().as_nanos()
        );
        print!("{}", f.trace);
    } else {
        println!(
            "fail {} {} {} {}",
            f.calls,
            f.atoms,
            f.p.w.nodes,
            start.elapsed().as_nanos()
        )
    }
}
