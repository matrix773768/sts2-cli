use std::fmt::Write as _;
struct Proof<'g> {
    p: Propose<'g>,
    net: &'g Net,
    seen: HashMap<(State, usize), usize>,
    trace: String,
    limit: usize,
    width: usize,
    calls: usize,
    atoms: usize,
    ids: usize,
    reason: usize,
}
impl Proof<'_> {
    fn branch(&mut self, s: State, f: Front, d: usize, t: usize) -> Option<usize> {
        if t >= 42 || self.calls >= self.limit || self.atoms > 24 * self.limit {
            self.reason = if t >= 42 {
                1
            } else if self.calls >= self.limit {
                2
            } else {
                3
            };
            return None;
        }
        self.calls += 1;
        self.reason = 4;
        let (den, rows) = validate9(self.p.game, s, f)?;
        self.atoms += rows.len();
        let mut links = String::new();
        for (y, w) in rows {
            if y.won() {
                continue;
            }
            let v = self.state(y, d, t + 1)?;
            write!(links, " {v} {w}").unwrap();
        }
        self.ids += 1;
        let net = if f.m.state.won() {
            0
        } else {
            self.net.estimate(&features(self.p.game, f.m))
        };
        writeln!(
            self.trace,
            "A {} {} {} {} {net} {den} {} {}{links}",
            self.ids, f.path, f.len, f.spent, f.m.turn as u8, f.m.draw
        )
        .unwrap();
        Some(self.ids)
    }
    fn state(&mut self, s: State, d: usize, t: usize) -> Option<usize> {
        if let Some(&id) = self.seen.get(&(s, d)) {
            return Some(id);
        }
        self.reason = 5;
        let menu = inventory(&mut self.p, s, if d > 0 { self.width - 1 } else { 0 }, 180)?;
        let h = d - usize::from(menu.len() > 1);
        let mut links = String::new();
        for a in menu {
            let i = self.branch(s, a, h, t)?;
            write!(links, " {i}").unwrap();
        }
        self.ids += 1;
        writeln!(self.trace, "S {} {} {d}{links}", self.ids, code10(s)).unwrap();
        self.seen.insert((s, d), self.ids);
        Some(self.ids)
    }
}
fn exact10(net: &Net, g: &Game, s: State, menu: &[Front], cap: usize, width: usize, depth: usize) {
    let t = Instant::now();
    let mut p = Proof {
        p: Propose::new(g, s),
        net,
        limit: cap,
        width,
        seen: HashMap::default(),
        trace: String::new(),
        calls: 0,
        atoms: 0,
        ids: 0,
        reason: 0,
    };
    let mut roots = String::new();
    for &a in menu {
        let Some(i) = p.branch(s, a, depth, 0) else {
            println!(
                "X {} {} {} {} {}",
                p.reason,
                p.calls,
                p.atoms,
                p.p.w.nodes,
                t.elapsed().as_nanos()
            );
            return;
        };
        write!(roots, " {i}").unwrap();
    }
    print!("{}", p.trace);
    println!("R{roots}");
    println!(
        "N {} {} {} {} {}",
        depth,
        p.calls,
        p.atoms,
        p.p.w.nodes,
        t.elapsed().as_nanos()
    );
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn boundaries_and_mass() {
        let mut rng = stream(17, 39827, 0);
        let mut validated = 0;
        for _ in 0..28 {
            let (g, s) = template(&mut rng);
            let mut a = Pool10::new(&g, s);
            a.extend(6, &[]);
            let mut f = vec![];
            a.batch(&mut f, 3, &[]);
            let at = a.nodes;
            let mut z = Measure::default();
            measure(&mut z, &a, Instant::now(), &f);
            expand10(&mut a, &mut f, 8, 400, &[], &mut z);
            assert!(a.nodes >= at && a.seen.len() <= a.nodes);
            for x in f {
                assert!(!different(x, boundary(&g, s, x)));
                if validate9(&g, s, x).is_some() {
                    validated += 1;
                }
            }
        }
        assert!(validated > 30);
    }
    #[test]
    fn conditional_decision_independent_of_root_tickets() {
        let mut rng = stream(51, 43333, 0);
        let net = Net {
            w: vec![0.; (NX + 2) * NH + 1],
        };
        for _ in 0..8 {
            let (g, s) = template(&mut rng);
            let c = Params {
                model: 2,
                k: 3,
                add: 5,
                open: 6,
                cap: 400,
                ask: 4,
                n: 5,
                d: 1,
                width: 3,
                inner: 4,
                eval: 0,
                salt: 55,
            };
            let mut a = Data10::new(&g, s, &net, c);
            let mut b = Data10::new(
                &g,
                s,
                &net,
                Params {
                    salt: 56675,
                    n: 16,
                    ..c
                },
            );
            let u = a.decision(s, 1).unwrap();
            let v = b.decision(s, 1).unwrap();
            assert_eq!((u.0.path, u.0.len, u.1), (v.0.path, v.0.len, v.1));
            let mut cost = Data10::new(&g, s, &net, c);
            assert_eq!(cost.price(u.0), u.0.spent as i64 * 1000);
        }
    }
}
