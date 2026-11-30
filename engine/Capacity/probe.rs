mod collect;
mod fixtures;
mod witness;
use serde_json::{json, Value};
use spire_engine::{
    capacity::{graph_cache::GraphCache, model::Net},
    cross_zone::{
        graph::{Graph, Rules},
        model::{Cross, Scratch},
    },
    entity_input::{Assets, Driver, Encoder, Kind, Sample, Zone},
    entity_network::{
        model::{reuse::Reuse, Hidden, Model, Prediction},
        prepare::{prepare, prepare_into, Features, Packed},
    },
};
use std::{
    alloc::{GlobalAlloc, Layout, System},
    fs,
    path::Path,
    sync::atomic::{AtomicUsize, Ordering::Relaxed},
    time::Instant,
};
struct Meter;
static CALLS: AtomicUsize = AtomicUsize::new(0);
static BYTES: AtomicUsize = AtomicUsize::new(0);
static LIVE: AtomicUsize = AtomicUsize::new(0);
static PEAK: AtomicUsize = AtomicUsize::new(0);
unsafe impl GlobalAlloc for Meter {
    unsafe fn alloc(&self, l: Layout) -> *mut u8 {
        CALLS.fetch_add(1, Relaxed);
        BYTES.fetch_add(l.size(), Relaxed);
        PEAK.fetch_max(LIVE.fetch_add(l.size(), Relaxed) + l.size(), Relaxed);
        System.alloc(l)
    }
    unsafe fn dealloc(&self, p: *mut u8, l: Layout) {
        LIVE.fetch_sub(l.size(), Relaxed);
        System.dealloc(p, l)
    }
}
#[global_allocator]
static METER: Meter = Meter;
fn read_json(p: &Path) -> Value {
    serde_json::from_slice(&fs::read(p).unwrap()).unwrap()
}
fn save(p: &Path, v: &Value) {
    fs::write(p, serde_json::to_vec_pretty(v).unwrap()).unwrap()
}
fn stats(mut a: Vec<u64>) -> Value {
    if a.is_empty() {
        return Value::Null;
    }
    a.sort_unstable();
    json!([a[(a.len() - 1) / 2], a[(95 * a.len()).div_ceil(100) - 1]])
}
use spire_engine::capacity::model::Session;
use std::cell::RefCell;
struct Policy<'a>(&'a Net, RefCell<Session<'a>>);
impl<'a> Policy<'a> {
    fn new(net: &'a Net) -> Self {
        Self(net, RefCell::new(Session::new(net)))
    }
    fn graph(&self, s: &Sample, p: &Packed, r: &Rules) -> Graph {
        if self.0.mode == "C+2" {
            Graph::build(s, p, r)
        } else {
            Graph::default()
        }
    }
    fn forward(&self, p: &Packed, _: &Features, g: &Graph) -> Prediction {
        self.1.borrow_mut().profile(p, g).0
    }
}
fn error(a: &[f32], b: &[f32]) -> f32 {
    assert_eq!(a.len(), b.len());
    a.iter()
        .zip(b)
        .map(|(&x, &y)| {
            assert!(x.is_finite() && y.is_finite());
            (x - y).abs()
        })
        .fold(0., f32::max)
}
fn best(a: &[f32]) -> Option<usize> {
    (0..a.len()).reduce(|i, j| if a[j] > a[i] { j } else { i })
}
include!("audit.inc");
include!("replay.inc");
fn timings(net: &Policy, cases: &[&fixtures::Case], a: &Assets, f: &Features, r: &Rules) -> Value {
    let mut times: [Vec<u64>; 10] = Default::default();
    let mut alloc = vec![];
    let mut bytes = vec![];
    let loops = if cases.len() == 1 { 24 } else { 4 };
    let mut pack = Packed::default();
    for rep in 0..loops {
        for c in cases {
            let start = Instant::now();
            let calls = CALLS.load(Relaxed);
            let b = BYTES.load(Relaxed);
            prepare_into(&mut pack, &c.sample, a, f);
            let prepared = start.elapsed().as_nanos() as u64;
            let t = Instant::now();
            let g = net.graph(&c.sample, &pack, r);
            let graph = t.elapsed().as_nanos() as u64;
            let t = Instant::now();
            let (out, x, ns) = net.0.profile(&pack, &g);
            std::hint::black_box((out, x));
            let forward = t.elapsed().as_nanos() as u64;
            if rep > 0 {
                let total = start.elapsed().as_nanos() as u64;
                let nc = CALLS.load(Relaxed) - calls;
                let nb = BYTES.load(Relaxed) - b;
                for (i, v) in [
                    prepared, graph, ns[0], ns[1], ns[2], ns[3], ns[4], ns[5], forward, total,
                ]
                .into_iter()
                .enumerate()
                {
                    times[i].push(v)
                }
                alloc.push(nc as u64);
                bytes.push(nb as u64);
            }
        }
    }
    json!({"p50_p95_ns":times.map(stats),"allocations":stats(alloc),"allocated_bytes":stats(bytes),
           "states_per_s":1e9/(times_mean(net,cases,a,f,r))})
}
fn times_mean(net: &Policy, cases: &[&fixtures::Case], a: &Assets, f: &Features, r: &Rules) -> f64 {
    let t = Instant::now();
    let mut pack = Packed::default();
    for _ in 0..3 {
        for c in cases {
            prepare_into(&mut pack, &c.sample, a, f);
            let g = net.graph(&c.sample, &pack, r);
            std::hint::black_box(net.0.forward(&pack, &g));
        }
    }
    t.elapsed().as_nanos() as f64 / (3 * cases.len()) as f64
}
fn live(net: &Policy, a: &Assets, f: &Features, r: &Rules) -> Value {
    let mut d = Driver::new(94430123);
    let mut e = Encoder::default();
    let mut p = Packed::default();
    let (mut enc, mut latency) = (vec![], vec![]);
    let start = Instant::now();
    let mut frame = d.observe();
    for _ in 0..190 {
        let t = Instant::now();
        let t1 = Instant::now();
        let s = e.encode(frame.view(), a);
        let ns1 = t1.elapsed().as_nanos() as u64;
        prepare_into(&mut p, s, a, f);
        let g = net.graph(s, &p, r);
        let out = net.forward(&p, f, &g);
        let Some(i) = best(&out.logits) else { break };
        assert_eq!(frame.native_index(i), Some(p.actions[i][2] as usize));
        latency.push(t.elapsed().as_nanos() as u64);
        enc.push(ns1);
        match d.step(&frame, i) {
            Ok(next) => frame = next,
            Err(_) => break,
        }
        if d.navigation_loop() || d.environment().outcome().is_some() {
            break;
        }
    }
    json!({"steps":latency.len(),"entity_encode":stats(enc),"from_frame":stats(latency.clone()),"decisions_with_step_per_s":latency.len()as f64/start.elapsed().as_secs_f64()})
}
fn main() {
    let args: Vec<_> = std::env::args().collect();
    let exp = Path::new(&args[2]);
    let work = Path::new(&args[3]);
    if args[1] == "kernels" {
        save(
            &work.join("kernels.json"),
            &spire_engine::capacity::model::kernels(),
        );
        return;
    }
    let a = Assets::load();
    let f = Features::frozen(&a);
    let r = Rules::load();
    if args[1] == "worker" {
        use std::io::{BufRead, Write};
        let stdin = std::io::stdin();
        let mut lines = stdin.lock().lines();
        loop {
            let net = Net::load(work, &f, &r);
            let policy = Policy::new(&net);
            loop {
                match lines.next().transpose().unwrap().as_deref() {
                    Some("run") => {
                        collect::run(
                            &a,
                            &f,
                            &r,
                            &policy,
                            work,
                            &read_json(&work.join("jobs.json")),
                        );
                        println!("done");
                        std::io::stdout().flush().unwrap();
                    }
                    Some("reload") => break,
                    None => return,
                    other => panic!("invalid worker request {other:?}"),
                }
            }
        }
    }
    if args[1] == "collect" {
        let net = Net::load(work, &f, &r);
        let policy = Policy::new(&net);
        collect::run(
            &a,
            &f,
            &r,
            &policy,
            work,
            &read_json(&work.join("jobs.json")),
        );
        return;
    }
    let mut cases = fixtures::cases(exp, &a);
    cases.extend(witness::directed(&a));
    if args[1] == "cache-bench" {
        let mut report = json!({});
        for mode in ["B2", "C+2"] {
            let net = Net::load(&work.join(mode), &f, &r);
            let policy = Policy::new(&net);
            let mut seq = Session::new(&net);
            let mut samples = [vec![], vec![], vec![], vec![]];
            for case in &cases {
                let p = prepare(&case.sample, &a, &f);
                let g = policy.graph(&case.sample, &p, &r);
                let mut cold = Session::new(&net);
                for (i, session) in [&mut cold, &mut seq].into_iter().enumerate() {
                    let (_, _, ns) = session.profile(&p, &g);
                    samples[2 * i].push(ns[1]);
                    let (_, _, ns) = session.profile(&p, &g);
                    samples[2 * i + 1].push(ns[1]);
                }
            }
            report[mode] = json!(samples.map(stats));
        }
        save(&exp.join("cache-bench.json"), &report);
        return;
    }
    let panel: Vec<_> = cases.iter().filter(|c| c.group == "frozen").collect();
    let stress: Vec<_> = cases.iter().filter(|c| c.name == "stress").collect();
    let mut report = json!({});
    let mut modes = vec!["A2", "B2", "C+2", "C+2-one"];
    if args[1] == "post" {
        modes = vec!["updated"];
    }
    for mode in modes {
        let dir = work.join(mode);
        let t = Instant::now();
        let net = Net::load(&dir, &f, &r);
        let policy = Policy::new(&net);
        let load = t.elapsed().as_nanos() as u64;
        let blob = fs::read(dir.join("reference.f32")).unwrap();
        let mut floats = blob
            .chunks_exact(4)
            .map(|v| f32::from_le_bytes(v.try_into().unwrap()));
        let mut err = [0f32; 4];
        let mut diff = 0;
        for c in &cases {
            let p = prepare(&c.sample, &a, &f);
            let g = policy.graph(&c.sample, &p, &r);
            let (o, x, _) = policy.0.profile(&p, &g);
            let (z, cached, _) = policy.1.borrow_mut().profile(&p, &g);
            assert_eq!(cached, x);
            assert_eq!(z.logits, o.logits);
            assert_eq!(z.prob, o.prob);
            assert_eq!(z.values, o.values);
            let rows = x.as_flattened();
            for (j, v) in [rows, &o.logits, &o.prob, &o.values]
                .into_iter()
                .enumerate()
            {
                let y: Vec<_> = floats.by_ref().take(v.len()).collect();
                err[j] = err[j].max(error(v, &y));
                if j == 1 && best(v) != best(&y) {
                    diff += 1
                }
            }
        }
        assert!(
            floats.next().is_none() && err.iter().all(|&v| v < 4e-5),
            "{mode} {err:?}"
        );
        report[mode] = json!({"max_error_hidden_logits_prob_values":err,"greedy_differences":diff,"load_ns":load,"static_build_ns":policy.0.static_ns});
        if args[1] != "post" {
            report[mode]["frozen"] = timings(&policy, &panel, &a, &f, &r);
            report[mode]["stress"] = timings(&policy, &stress, &a, &f, &r);
            report[mode]["natural"] = live(&policy, &a, &f, &r);
            for use_cache in [false, true] {
                let key = if use_cache { "paired_on" } else { "paired_off" };
                let mut session = Session::new(&net);
                let mut packed = Packed::default();
                report[mode][key] = replay(exp, &a, |s| {
                    prepare_into(&mut packed, s, &a, &f);
                    let g = policy.graph(s, &packed, &r);
                    let y = if use_cache {
                        session.profile(&packed, &g).0
                    } else {
                        net.forward(&packed, &g)
                    };
                    best(&y.logits).map(|i| (i, packed.actions[i][2])).unwrap()
                });
            }
        }
    }
    if args[1] != "post" {
        report["legacy"] = audit(&cases, &a, &f, &r, work, exp);
    }
    report["peak_live_rust_heap_bytes"] = json!(PEAK.load(Relaxed));
    save(
        &exp.join("m1-rep-3c").join(if args[1] == "post" {
            "updated.json"
        } else {
            "native.json"
        }),
        &report,
    );
}
