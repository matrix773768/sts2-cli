mod encode;
mod network;
use encode::Input;
use rand::{rngs::StdRng, seq::SliceRandom, Rng, SeedableRng};
use serde_json::{json, Value};
use spire_engine::{
    battle::CombatEnvironment,
    environment::{Environment, Outcome},
    inference::{Lightweight, Model},
};
use std::{
    collections::BTreeMap,
    fs::File,
    io::{BufWriter, Write},
    panic::{catch_unwind, AssertUnwindSafe},
    time::Instant,
};
struct Root {
    seed: u32,
    env: CombatEnvironment,
    room: String,
}
fn donors(first: u32, n: u32) -> (Vec<Root>, Vec<Value>) {
    let mut roots = vec![];
    let mut runs = vec![];
    for seed in first..first + n {
        let mut count = 0;
        let status = catch_unwind(AssertUnwindSafe(|| {
            let mut e = Environment::new(seed);
            let mut inside = false;
            for _ in 0..2500 {
                if let Some(end) = e.outcome() {
                    return format!("{end:?}");
                }
                let o = e.observe();
                if !inside && o.combat.is_some() {
                    let room = o
                        .run
                        .route
                        .last()
                        .and_then(|coord| o.run.map.iter().find(|p| &p.0 == coord))
                        .map_or("unknown", |p| p.1.as_str())
                        .to_string();
                    roots.push(Root {
                        seed,
                        env: e.combat_checkpoint().unwrap(),
                        room,
                    });
                    count += 1;
                }
                inside = o.combat.is_some();
                let Some(ix) = Lightweight.batch(&[&o])[0].best() else {
                    return "Empty".into();
                };
                if let Err(s) = e.step(&o, ix) {
                    return format!("{s:?}");
                }
            }
            "Truncated".into()
        }))
        .unwrap_or_else(|_| "engine panic".into());
        runs.push(json!([seed, count, status]));
    }
    (roots, runs)
}
fn put(w: &mut Vec<u8>, n: usize) {
    w.extend_from_slice(&(n as u32).to_le_bytes());
}
fn floats(w: &mut Vec<u8>, v: &[f32]) {
    for x in v {
        w.extend_from_slice(&x.to_le_bytes());
    }
}
fn pack(w: &mut Vec<u8>, i: &Input, index: usize, lp: f32, v: f32) {
    for n in [i.rows.len(), i.state_len, i.actions.len(), index] {
        put(w, n);
    }
    floats(w, &[lp, v]);
    for r in &i.rows {
        floats(w, r);
    }
    for a in &i.actions {
        for &j in a {
            put(w, j);
        }
    }
}
fn main() {
    let a: Vec<_> = std::env::args().collect();
    assert_eq!(
        a.len(),
        9,
        "mode weights prefix first_seed donors budget policy_rng trace"
    );
    let mode = &a[1];
    let train = mode == "train";
    let light = mode == "light";
    assert!(matches!(mode.as_str(), "train" | "light" | "greedy"));
    let load_start = Instant::now();
    let net = network::Net::load(&a[2]);
    let load_s = load_start.elapsed().as_secs_f64();
    let prefix = &a[3];
    let mut rng = StdRng::seed_from_u64(a[7].parse().unwrap());
    let budget: usize = a[6].parse().unwrap();
    let mut batch = BufWriter::new(File::create(format!("{prefix}.bin")).unwrap());
    let mut log = BufWriter::new(File::create(format!("{prefix}.jsonl")).unwrap());
    let mut trace = BufWriter::new(File::create(format!("{prefix}.trace")).unwrap());
    let start = Instant::now();
    let (roots, runs) = donors(a[4].parse().unwrap(), a[5].parse().unwrap());
    let donor_s = start.elapsed().as_secs_f64();
    assert!(!roots.is_empty());
    let mut order: Vec<_> = (0..roots.len()).collect();
    order.shuffle(&mut rng);
    let mut strata = BTreeMap::new();
    for (i, r) in roots.iter().enumerate() {
        strata
            .entry((r.env.resources().act, r.room.clone()))
            .or_insert_with(Vec::new)
            .push(i);
    }
    let groups: Vec<_> = strata.values().collect();
    let mut valid = 0;
    let mut times = [0.; 4];
    let mut attempts = 0;
    loop {
        if train && valid >= budget || !train && attempts >= budget.min(order.len()) {
            break;
        }
        let strat = train && rng.gen_bool(0.3);
        let ix = if strat {
            *groups.choose(&mut rng).unwrap().choose(&mut rng).unwrap()
        } else {
            order[attempts % order.len()]
        };
        let root = &roots[ix];
        let mut env = root.env.clone();
        let opening = env.observe();
        let mut steps = 0;
        let mut buf = vec![];
        let mut drinks = 0;
        let mut full = vec![];
        let mut play = || loop {
            if let Some(s) = env.outcome() {
                return s;
            }
            if steps >= 512 {
                return Outcome::Truncated;
            }
            let now = Instant::now();
            let board = env.observe();
            let legal = env.legal();
            if legal.is_empty() {
                return Outcome::Unresolved("empty".into());
            }
            let input = if light {
                None
            } else {
                Some(encode::encode(&board, env.resources(), &legal))
            };
            let obs = light.then(|| env.model_input());
            times[0] += now.elapsed().as_secs_f64();
            let now = Instant::now();
            let (logits, v) = if let Some(i) = &input {
                net.forward(i)
            } else {
                let e = Lightweight.batch(&[obs.as_ref().unwrap()]).pop().unwrap();
                (e.logits, e.value)
            };
            let best = (0..logits.len())
                .reduce(|i, j| if logits[j] > logits[i] { j } else { i })
                .unwrap();
            let p: Vec<_> = logits.iter().map(|x| (x - logits[best]).exp()).collect();
            let z = p.iter().sum::<f32>();
            let mut u = rng.gen::<f32>() * z;
            let index = if train {
                p.iter()
                    .position(|x| {
                        u -= x;
                        u < 0.
                    })
                    .unwrap_or(p.len() - 1)
            } else {
                best
            };
            let lp = (p[index] / z).ln();
            times[1] += now.elapsed().as_secs_f64();
            let now = Instant::now();
            if train {
                pack(&mut buf, input.as_ref().unwrap(), index, lp, v);
            }
            if attempts == 0 && a[8] == "1" {
                full.push(json!({"board":board,"menu":legal.iter().map(|x|format!("{x:?}")).collect::<Vec<_>>(),"index":index,"logits":logits,"v":v,"lp":lp}));
            }
            times[3] += now.elapsed().as_secs_f64();
            let now = Instant::now();
            let result = env.step(index);
            times[2] += now.elapsed().as_secs_f64();
            if let Err(s) = result {
                return s;
            }
            steps += 1;
            if matches!(
                legal[index],
                sts2_core::Action::DrinkPotion { .. } | sts2_core::Action::UsePotion { .. }
            ) {
                drinks += 1;
            }
        };
        let status = catch_unwind(AssertUnwindSafe(&mut play))
            .unwrap_or(Outcome::Unresolved("panic".into()));
        let end = env.observe();
        let reward = match status {
            Outcome::Victory => Some(1. + 0.5 * end.hp as f32 / end.max_hp as f32),
            Outcome::Death => Some(0.),
            _ => None,
        };
        let now = Instant::now();
        if let Some(y) = reward {
            valid += steps;
            if train {
                batch.write_all(&(steps as u32).to_le_bytes()).unwrap();
                batch.write_all(&y.to_le_bytes()).unwrap();
                batch.write_all(&buf).unwrap();
            }
        }
        let r = env.resources();
        let summary = json!({"seed":root.seed,"world_audit":if train{None}else{Some(root.env.bucket_hint())},"floor":r.floor,"act":r.act,"room":root.room,"strat":strat,"status":status,"hp":[opening.hp,end.hp],"max_hp":[opening.max_hp,end.max_hp],"gold":[opening.gold,end.gold],"potions":[opening.potions,end.potions],"drinks":drinks,"relics":[opening.relics,end.relics],"steps":steps,"turn":end.turn,"reward":reward});
        writeln!(log, "{summary}").unwrap();
        if !full.is_empty() {
            writeln!(trace, "{}", json!({"root":summary,"decisions":full})).unwrap();
        }
        times[3] += now.elapsed().as_secs_f64();
        attempts += 1;
        assert!(attempts < budget * 10 + 100);
    }
    batch.flush().unwrap();
    log.flush().unwrap();
    trace.flush().unwrap();
    println!(
        "{}",
        json!({"load_s":load_s,"donors":runs,"roots":roots.len(),"valid":valid,"attempts":attempts,"donor_s":donor_s,"wall_s":start.elapsed().as_secs_f64(),"encode_infer_step_io_s":times})
    );
}
