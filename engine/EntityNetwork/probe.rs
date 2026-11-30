mod fixtures;
use model::Model;
use prepare::{prepare, Features, Packed};
use serde_json::{json, Value};
use spire_engine::entity_input::{Assets, Driver, Encoder, Sample};
use spire_engine::entity_network::{model, prepare};
use std::{fs, hint::black_box, path::Path, time::Instant};
fn read_json(path: &Path) -> Value {
    serde_json::from_slice(&fs::read(path).unwrap()).unwrap()
}
fn save(path: &Path, d: &Value) {
    fs::write(path, serde_json::to_vec_pretty(d).unwrap()).unwrap()
}
fn time<T>(f: impl FnOnce() -> T) -> (u64, T) {
    let t = Instant::now();
    let x = black_box(f());
    (t.elapsed().as_nanos() as u64, x)
}
fn stats(mut x: Vec<u64>) -> Value {
    x.sort_unstable();
    let n = x.len();
    json!({"n":n,"p50_ns":x[(n-1)/2],"p95_ns":x[(95*n).div_ceil(100)-1],"mean_ns":x.iter().sum::<u64>()as f64/n as f64})
}
#[cfg(windows)]
fn peak() -> usize {
    #[link(name = "kernel32")]
    extern "system" {
        fn GetCurrentProcess() -> isize;
        fn K32GetProcessMemoryInfo(h: isize, p: *mut std::ffi::c_void, n: u32) -> i32;
    }
    #[repr(C)]
    struct Info {
        cb: u32,
        faults: u32,
        peak: usize,
        rest: [usize; 7],
    }
    let size = std::mem::size_of::<Info>() as u32;
    let mut i = Info {
        cb: size,
        faults: 0,
        peak: 0,
        rest: [0; 7],
    };
    unsafe {
        assert_ne!(
            K32GetProcessMemoryInfo(GetCurrentProcess(), (&mut i as *mut Info).cast(), size),
            0
        )
    };
    i.peak
}
#[cfg(not(windows))]
fn peak() -> usize {
    0
}
fn performance(m: &Model, inputs: &[Packed], f: &Features) -> Value {
    let mut encode = vec![];
    let mut score = vec![];
    let mut full = vec![];
    for rep in 0..7 {
        for p in inputs {
            let (t, h) = time(|| m.encode(p, f));
            let (s, _) = time(|| m.score(p, &h));
            let (all, _) = time(|| m.forward(p, f));
            if rep > 0 {
                encode.push(t);
                score.push(s);
                full.push(all)
            }
        }
    }
    let mut rate = json!({});
    for bs in [1, 8, 32] {
        let mut rounds = vec![];
        for _ in 0..7 {
            let (t, _) = time(|| {
                for batch in inputs.chunks(bs) {
                    let v: Vec<_> = batch.iter().map(|p| m.forward(p, f)).collect();
                    black_box(v);
                }
            });
            rounds.push(t)
        }
        let st = stats(rounds);
        rate[bs.to_string()] =
            json!(1e9 * inputs.len() as f64 / st["p50_ns"].as_u64().unwrap() as f64);
    }
    json!({"entity_context":stats(encode),"actor_critic_softmax":stats(score),"full_forward":stats(full),"serial_chunk_states_per_s":rate})
}
fn pipeline(m: &Model, a: &Assets, f: &Features, doc: &Value, decide: bool) -> Value {
    let mut d = Driver::new(doc["seed"].as_u64().unwrap() as u32);
    let mut e = Encoder::default();
    let (mut proj, mut encode, mut prep, mut full, mut wall) =
        (vec![], vec![], vec![], vec![], vec![]);
    let mut stop = "prefix";
    let mut taken = vec![];
    for i in 0..if decide {
        64
    } else {
        doc["observations"].as_array().unwrap().len()
    } {
        let start = Instant::now();
        let (t, frame) = time(|| d.observe());
        let view = frame.view();
        let (t1, s) = time(|| e.encode(view, a));
        let (t2, p) = time(|| prepare(s, a, f));
        let (t3, pred) = time(|| m.forward(&p, f));
        proj.push(t);
        encode.push(t1);
        prep.push(t2);
        if pred.prob.is_empty() {
            full.push(start.elapsed().as_nanos() as u64);
            stop = "empty";
            break;
        }
        let pick = if decide {
            pred.logits
                .iter()
                .enumerate()
                .max_by(|x, y| x.1.total_cmp(y.1))
                .unwrap()
                .0
        } else if let Some(j) = doc["prefix"].get(i) {
            j.as_u64().unwrap() as usize
        } else {
            full.push(start.elapsed().as_nanos() as u64);
            break;
        };
        assert_eq!(
            frame.native_index(pick),
            Some(s.actions[pick].native_menu_index as usize)
        );
        full.push(start.elapsed().as_nanos() as u64);
        black_box(t3);
        match d.step(&frame, pick) {
            Ok(_) => {}
            Err(_) => {
                stop = "environment_stop";
                break;
            }
        }
        taken.push(pick);
        wall.push(start.elapsed().as_nanos() as u64);
        if d.navigation_loop() {
            stop = "navigation_loop";
            break;
        }
        if d.environment().outcome().is_some() {
            stop = "terminal";
            break;
        }
    }
    json!({"project":stats(proj),"entities":stats(encode),"tensor_prep":stats(prep),"end_to_end_decision":stats(full),"with_step_and_next_frame":stats(wall),"actual_actions":taken,"stop":stop})
}
fn main() {
    let args: Vec<_> = std::env::args().collect();
    let exp = Path::new(&args[2]);
    let work = Path::new(&args[3]);
    let out = exp.join("m1-rep-3a");
    let assets = Assets::load();
    assert_eq!(Features::ASSET_KEY, args[4]);
    let (cache_ns, features) = time(|| Features::frozen(&assets));
    let cases = fixtures::cases(exp, &assets);
    let data: Vec<_> = cases
        .iter()
        .map(|c| prepare(&c.sample, &assets, &features))
        .collect();
    let named = |name: &str| &data[cases.iter().position(|c| c.name == name).unwrap()];
    assert!(named("visible") == named("hidden_draw"));
    assert!(named("visible") == named("future_rng"));
    if args[1] == "export" {
        let records:Vec<_>=cases.iter().zip(&data).map(|(c,p)|json!({"name":c.name,"group":c.group,"eval":c.eval,"labels":c.labels,"p":p})).collect();
        fs::write(
            work.join("dataset.json"),
            serde_json::to_vec(&json!({"records":records,"rows":features.rows,"key":args[4]}))
                .unwrap(),
        )
        .unwrap();
        println!("exported {} public cases", cases.len());
        return;
    }
    let reference = read_json(&work.join("reference.json"));
    let doc = read_json(&exp.join("m1-rep-0/panel.json"));
    let n = cases.iter().take_while(|c| c.group == "frozen").count();
    assert_eq!(n, 137);
    let mut report = json!({"frozen":n,"all_cases":cases.len(),"mechanism_cache_parse_ns":cache_ns,
        "rep2_bytes":cases[..n].iter().map(|c|c.sample.bytes()).sum::<usize>()/n,
        "packed_bytes":data[..n].iter().map(Packed::bytes).sum::<usize>()/n});
    for (mi, name) in ["A", "B", "C"].iter().enumerate() {
        let key = *name;
        let (t, mut m) = time(|| Model::load(&work.join(format!("{name}.bin")), &features));
        let rebuild = stats((0..12).map(|_| time(|| m.rebuild(&features)).0).collect());
        let mut err = [0f32; 4];
        let mut rows = 0;
        for ((c, p), expected) in cases
            .iter()
            .zip(&data)
            .zip(reference[key].as_array().unwrap())
        {
            assert_eq!(expected["name"], c.name);
            let pred = m.forward(p, &features);
            for (j, (field, values)) in [
                ("logits", pred.logits),
                ("prob", pred.prob),
                ("values", pred.values.to_vec()),
                ("aux", pred.aux.into_iter().flatten().collect()),
            ]
            .into_iter()
            .enumerate()
            {
                let y = expected[field].as_array().unwrap();
                assert_eq!(values.len(), y.len());
                if j == 1 && !values.is_empty() {
                    assert!((values.iter().sum::<f32>() - 1.).abs() < 1e-5);
                    rows += values.len();
                }
                for (a, b) in values.iter().zip(y) {
                    assert!(a.is_finite() && b.as_f64().unwrap().is_finite());
                    err[j] = err[j].max((a - b.as_f64().unwrap() as f32).abs())
                }
            }
        }
        assert_eq!(reference[key].as_array().unwrap().len(), cases.len());
        assert!(err.iter().all(|v| *v < 0.0001), "{name}: {err:?}");
        let mut macs = 0usize;
        for p in &data[..n] {
            macs += 1024 * (p.groups.len() + p.actions.len()) + 96 * p.actions.len() + 64;
            if mi == 2 {
                macs += 64 * p.focus.len() * p.focus.len();
            }
        }
        report[key] = json!({"native":performance(&m,&data[..n],&features),"load_weights_and_static_ns":t,"rebuild_static":rebuild,
            "macs_mean_dense_and_attention":macs/n,"max_abs_error_logits_prob_value_aux":err,"legal_rows_compared":rows,
            "frozen_pipeline":pipeline(&m,&assets,&features,&doc,false),"live_smoke":pipeline(&m,&assets,&features,&doc,true)});
    }
    report["process_peak_working_set_bytes"] = json!(peak());
    save(&out.join("native.json"), &report);
}
