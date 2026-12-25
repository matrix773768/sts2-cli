//! Only used in isolated replays. Neither the private tape nor its counters feed the search.
use super::*;
use spire_engine::entity_input::{Frame, SHARE};
type Move = std::thread::Result<Result<Frame, Outcome>>;
type State = sts2_core::CombatState;
struct Edge {
    d: Driver,
    f: Frame,
    i: usize,
    path: Vec<usize>,
    class: usize,
    kind: usize,
}
#[derive(Default)]
pub(super) struct Tape {
    edges: Vec<Edge>,
    n: usize,
    k: u64,
    checks: usize,
}
fn set(x: bool) {
    SHARE.with(|v| v.set(x))
}
fn kind(m: &Move) -> (usize, i32) {
    match m {
        Ok(Ok(_)) => (0, 0),
        Ok(Err(_)) => (1, 0),
        Err(e) => {
            if let Some(a) = e.downcast_ref::<sts2_core::OpenSettled>() {
                (5, a.0)
            } else {
                match e.downcast_ref::<&str>() {
                    Some(&"rep12-c") => (2, 0),
                    Some(&"rep12-draw") => (3, 0),
                    Some(&"rep12-chance") => (4, 0),
                    _ => panic!("unexpected panic during shadow"),
                }
            }
        }
    }
}
fn advance(d: &mut Driver, b: &Frame, i: usize) -> (Move, usize, Option<State>) {
    sts2_core::combat_loop::REP9B_PRE_DRAW.with(|v| v.set(Some(planning_boundary)));
    sts2_core::REP12_OPEN.with(|v| v.set(true));
    sts2_core::REP12_SPECULATIVE.with(|v| v.set(true));
    let m = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| d.step(b, i)));
    sts2_core::REP12_SPECULATIVE.with(|v| v.set(false));
    sts2_core::REP12_OPEN.with(|v| v.set(false));
    sts2_core::combat_loop::REP9B_PRE_DRAW.with(|v| v.set(None));
    (
        m,
        sts2_core::REP12_KNOWN.with(|v| v.replace(0)),
        PLAN_C.with(|v| v.borrow_mut().take()),
    )
}
fn same(a: &Frame, b: &Frame) -> bool {
    let (x, y) = (a.view(), b.view());
    x.run == y.run
        && x.combat == y.combat
        && x.menu == y.menu
        && x.targets == y.targets
        && x.history == y.history
        && x.offers == y.offers
        && x.map == y.map
        && x.masked == y.masked
}
fn time<F: FnMut()>(mut f: F) -> [u64; 5] {
    let a = crate::allocs();
    let t = front::ticks();
    let w = Instant::now();
    f();
    let dt = w.elapsed().as_nanos() as u64;
    let z = front::ticks();
    let c = crate::allocs();
    [dt, z.0 - t.0, z.1 - t.1, c[0] - a[0], c[1] - a[1]]
}
impl Tape {
    pub(super) fn new(n: usize, k: u64) -> Self {
        Self {
            n,
            k,
            ..Default::default()
        }
    }
    pub(super) fn capture(&mut self, d: &Driver, b: &Frame, i: usize, p: &[usize]) {
        let v = b.view();
        let a = v.menu[b.native_index(i).unwrap()];
        let class = if v.combat.unwrap().choice.is_some() {
            3
        } else if matches!(a, EndTurn) {
            2
        } else if matches!(a, PlayCard { .. }) && simple(v.combat.unwrap(), a) {
            0
        } else {
            1
        };
        self.edges.push(Edge {
            d: d.clone(),
            f: b.clone(),
            i,
            path: p.to_vec(),
            class,
            kind: 0,
        });
    }
    pub(super) fn witness(&mut self, d: &Driver, m: &Move, n: usize) {
        let e = self.edges.last_mut().unwrap();
        let saved = PLAN_C.with(|v| v.borrow_mut().take());
        set(false);
        let mut reference = e.d.clone();
        let mut fresh = reference.observe();
        assert!(same(&fresh, &e.f), "parent {:?}", e.path);
        let (a, z, c) = advance(&mut reference, &fresh, e.i);
        set(self.k & 1 != 0);
        assert!(
            kind(m) == kind(&a) && n == z && c == saved,
            "boundary {:?}",
            e.path
        );
        PLAN_C.with(|v| *v.borrow_mut() = saved);
        assert!(
            d.environment().cd_native().combat == reference.environment().cd_native().combat,
            "state {:?}",
            e.path
        );
        assert!(d.environment().outcome() == reference.environment().outcome());
        match (m, &a) {
            (Ok(Ok(x)), Ok(Ok(y))) => assert!(same(x, y), "view {:?}", e.path),
            (Ok(Err(x)), Ok(Err(y))) => assert!(x == y),
            (Err(_), Err(_)) => (),
            _ => unreachable!(),
        }
        e.kind = kind(m).0;
        self.checks += 1;
        if self.n == 1 {
            self.edges.pop();
        }
    }
    pub(super) fn finish(self, out: &OpenMenu) -> Value {
        assert_eq!(self.checks, out.transitions);
        if self.n == 1 {
            return json!({"checks":self.checks});
        }
        let edges = &self.edges;
        let mut counts = [[0usize; 6]; 4];
        let mut segments = vec![];
        for (i, e) in edges.iter().enumerate() {
            counts[e.class][e.kind] += 1;
            if i == 0 || edges[i - 1].kind != 0 || e.path[..e.path.len() - 1] != edges[i - 1].path {
                segments.push(i)
            }
        }
        let reset = segments.len();
        segments.push(edges.len());
        let mut rounds = Vec::new();
        for r in 0..3 {
            let mut times = Vec::new();
            for &flag in if r == 1 {
                &[true, false, false, true]
            } else {
                &[false, true, true, false]
            } {
                set(flag);
                let mut totals = [[0u64; 5]; 10];
                let mut add = |i: usize, v: [u64; 5]| {
                    for j in 0..5 {
                        totals[i][j] += v[j]
                    }
                };
                for _ in 0..self.n {
                    add(
                        0,
                        time(|| {
                            for e in edges {
                                std::hint::black_box(&e.d);
                            }
                        }),
                    );
                    add(
                        1,
                        time(|| {
                            for e in edges {
                                std::hint::black_box(e.d.clone());
                            }
                        }),
                    );
                    add(
                        2,
                        time(|| {
                            for e in edges {
                                let mut d = e.d.clone();
                                let _ = std::hint::black_box(advance(&mut d, &e.f, e.i));
                            }
                        }),
                    );
                    for kind in 0..6 {
                        let mut prepared = edges
                            .iter()
                            .filter(|e| e.kind == kind)
                            .map(|e| (e, e.d.clone()))
                            .collect::<Vec<_>>();
                        add(
                            3 + kind,
                            time(|| {
                                for (e, d) in &mut prepared {
                                    let _ = std::hint::black_box(advance(d, &e.f, e.i));
                                }
                            }),
                        );
                    }
                    let mut starts = segments
                        .windows(2)
                        .map(|p| (p[0], p[1], edges[p[0]].d.clone()))
                        .collect::<Vec<_>>();
                    add(
                        9,
                        time(|| {
                            for (i, j, d) in &mut starts {
                                let mut prior = None;
                                for e in &edges[*i..*j] {
                                    let (res, _, _) = std::hint::black_box(advance(
                                        d,
                                        prior.as_ref().unwrap_or(&e.f),
                                        e.i,
                                    ));
                                    prior = res.ok().and_then(Result::ok);
                                }
                            }
                        }),
                    );
                }
                times.push(json!([flag, totals]));
            }
            rounds.push(times);
        }
        set(false);
        json!({"checks":self.checks,"counts":counts,"segments":reset,"repeats":self.n,"size":std::mem::size_of::<Driver>(),"rounds":rounds})
    }
}
