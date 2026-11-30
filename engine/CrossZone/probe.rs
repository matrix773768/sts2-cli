mod collect;
mod fixtures;
mod witness;
use serde_json::{json, Value};
use spire_engine::{
    cross_zone::{
        graph::{Graph, Rules},
        model::Cross,
    },
    entity_input::{atom_text, Assets, Driver, Encoder, Sample},
    entity_network::{
        model::{Model, Prediction},
        prepare::{prepare, Features, Packed},
    },
};
use std::{
    alloc::{GlobalAlloc, Layout, System},
    fs,
    hint::black_box,
    path::Path,
    sync::atomic::{AtomicUsize, Ordering::Relaxed},
    time::Instant,
};
struct Counter;
static ALLOC: AtomicUsize = AtomicUsize::new(0);
static BYTES: AtomicUsize = AtomicUsize::new(0);
unsafe impl GlobalAlloc for Counter {
    unsafe fn alloc(&self, l: Layout) -> *mut u8 {
        ALLOC.fetch_add(1, Relaxed);
        BYTES.fetch_add(l.size(), Relaxed);
        System.alloc(l)
    }
    unsafe fn dealloc(&self, p: *mut u8, l: Layout) {
        System.dealloc(p, l)
    }
}
#[global_allocator]
static COUNT: Counter = Counter;
fn read_json(p: &Path) -> Value {
    serde_json::from_slice(&fs::read(p).unwrap()).unwrap()
}
fn save(p: &Path, v: &Value) {
    fs::write(p, serde_json::to_vec(v).unwrap()).unwrap()
}
enum Policy {
    Base(Model),
    Plus(Cross, usize),
}
impl Policy {
    fn load(dir: &Path, name: &str, f: &Features, r: &Rules) -> Self {
        let base = dir.join("weights.bin");
        if name.starts_with("P") {
            Self::Plus(
                Cross::load(&base, &dir.join("extra.bin"), f, r),
                if name == "P1" { 1 } else { 2 },
            )
        } else {
            Self::Base(Model::load(&base, f))
        }
    }
    fn graph(&self, s: &Sample, p: &Packed, r: &Rules) -> Graph {
        match self {
            Self::Plus(..) => Graph::build(s, p, r),
            _ => Graph::default(),
        }
    }
    fn forward(&self, p: &Packed, f: &Features, g: &Graph) -> Prediction {
        match self {
            Self::Base(m) => m.forward(p, f),
            Self::Plus(m, n) => m.forward(p, f, g, *n),
        }
    }
}
fn stats(mut v: Vec<u64>) -> Value {
    v.sort_unstable();
    let n = v.len();
    json!([v[(n - 1) / 2], v[(n * 95).div_ceil(100) - 1]])
}
fn bench(net: &Policy, cases: &[&fixtures::Case], a: &Assets, f: &Features, r: &Rules) -> Value {
    let (mut gen, mut pass, mut round, mut wall, mut size, mut alloc, mut bytes) =
        (vec![], vec![], vec![], vec![], vec![], vec![], vec![]);
    for rep in 0..5 {
        for case in cases {
            let start = Instant::now();
            let na = ALLOC.load(Relaxed);
            let nb = BYTES.load(Relaxed);
            let p = prepare(&case.sample, a, f);
            let t = Instant::now();
            let g = net.graph(&case.sample, &p, r);
            let tm = t.elapsed().as_nanos() as u64;
            let t = Instant::now();
            black_box(net.forward(&p, f, &g));
            let fw = t.elapsed().as_nanos() as u64;
            let total = start.elapsed().as_nanos() as u64;
            let calls = ALLOC.load(Relaxed) - na;
            let b = BYTES.load(Relaxed) - nb;
            let active: std::collections::BTreeSet<_> = g
                .send
                .iter()
                .map(|i| i[0])
                .chain(g.recv.iter().map(|i| i[0]))
                .chain(
                    p.focus
                        .iter()
                        .copied()
                        .filter(|_| matches!(net, Policy::Plus(..))),
                )
                .collect();
            if rep > 0 {
                gen.push(tm);
                pass.push(fw);
                wall.push(total);
                alloc.push(calls as u64);
                bytes.push(b as u64);
                size.push([
                    active.len(),
                    g.kinds.len(),
                    g.send.len() + g.recv.len(),
                    p.groups.len(),
                    p.focus.len(),
                ]);
                if let Policy::Plus(m, n) = net {
                    let mut rows = vec![[0.5; 32]; p.groups.len()];
                    let t = Instant::now();
                    for _ in 0..*n {
                        m.propagate(&mut rows, &g)
                    }
                    black_box(rows);
                    round.push(t.elapsed().as_nanos() as u64)
                }
            }
        }
    }
    json!({"graph_ns":stats(gen),"forward_ns":stats(pass),"rounds_ns":if round.is_empty(){Value::Null}else{stats(round)},"pack_graph_forward_ns":stats(wall),"alloc_calls":stats(alloc),"allocated_bytes":stats(bytes),"mean_participants_hubs_incidence_entities_focus":(0..5).map(|i|size.iter().map(|s|s[i]).sum::<usize>()as f64/size.len()as f64).collect::<Vec<_>>()})
}
fn pipeline(net: &Policy, exp: &Path, a: &Assets, f: &Features, r: &Rules) -> Value {
    let doc = read_json(&exp.join("m1-rep-0/panel.json"));
    let mut d = Driver::new(doc["seed"].as_u64().unwrap() as u32);
    let mut e = Encoder::default();
    let mut lat = vec![];
    for step in doc["prefix"].as_array().unwrap() {
        let t = Instant::now();
        let frame = d.observe();
        let s = e.encode(frame.view(), a);
        let p = prepare(s, a, f);
        let g = net.graph(s, &p, r);
        let pred = net.forward(&p, f, &g);
        let idx = step.as_u64().unwrap() as usize;
        assert!(pred.prob[idx].is_finite());
        assert_eq!(frame.native_index(idx), Some(p.actions[idx][2] as usize));
        lat.push(t.elapsed().as_nanos() as u64);
        d.step(&frame, idx).unwrap();
    }
    stats(lat)
}
fn main() {
    let args: Vec<_> = std::env::args().collect();
    let exp = Path::new(&args[2]);
    let work = Path::new(&args[3]);
    let a = Assets::load();
    let f = Features::frozen(&a);
    let r = Rules::load();
    if args[1] == "collect" {
        let net = Policy::load(work, &args[4], &f, &r);
        collect::run(&a, &f, &r, &net, work, &read_json(&work.join("jobs.json")));
        return;
    }
    let mut cases = fixtures::cases(exp, &a);
    cases.extend(witness::directed(&a));
    if args[1] == "export" {
        let records:Vec<_>=cases.iter().map(|c|{let p=prepare(&c.sample,&a,&f);let g=Graph::build(&c.sample,&p,&r);
            let labels:Vec<_>=c.sample.entities.iter().map(|e|json!([e.zone,atom_text(e.identity,&a,&c.sample.text),e.parent])).collect();
            json!({"name":c.name,"group":c.group,"eval":c.eval,"labels":[],"p":p,"graph":g,"entities":labels})
        }).collect();
        let named = |name: &str| records.iter().find(|x| x["name"] == name).unwrap();
        for k in ["graph", "p"] {
            assert_eq!(named("visible")[k], named("hidden_draw")[k]);
            assert_eq!(named("visible")[k], named("future_rng")[k]);
        }
        save(
            &work.join("dataset.json"),
            &json!({"records":records,"rows":f.rows,"key":Features::ASSET_KEY,"graph_key":Rules::KEY,"kinds":r.names}),
        );
        return;
    }
    let refs = read_json(&work.join("reference.json"));
    let mut report = json!({});
    for name in ["A", "B", "C", "P1", "P2"] {
        let net = Policy::load(&work.join(name), name, &f, &r);
        let mut err = [0f32; 3];
        for (c, y) in cases.iter().zip(refs[name].as_array().unwrap()) {
            let p = prepare(&c.sample, &a, &f);
            let g = net.graph(&c.sample, &p, &r);
            let pred = net.forward(&p, &f, &g);
            for (j, v) in [pred.logits, pred.prob, pred.values.to_vec()]
                .iter()
                .enumerate()
            {
                let expected = y[j].as_array().unwrap();
                assert_eq!(expected.len(), v.len());
                for (&u, w) in v.iter().zip(expected) {
                    assert!(u.is_finite());
                    err[j] = err[j].max((u - w.as_f64().unwrap() as f32).abs())
                }
            }
        }
        assert_eq!(cases.len(), refs[name].as_array().unwrap().len());
        assert!(err.iter().all(|x| *x < 4e-5), "{name}: {err:?}");
        let panel = cases
            .iter()
            .filter(|c| c.group == "frozen")
            .collect::<Vec<_>>();
        let stress = cases
            .iter()
            .filter(|c| c.name == "stress")
            .collect::<Vec<_>>();
        report[name] = json!({"parity":err,"frozen":bench(&net,&panel,&a,&f,&r),"stress":bench(&net,&stress,&a,&f,&r),"decision_ns":pipeline(&net,exp,&a,&f,&r)});
    }
    save(&exp.join("m1-rep-3b/native.json"), &report);
}
