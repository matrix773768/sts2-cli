use super::*;
use rand::{rngs::StdRng, Rng, SeedableRng};
use spire_engine::environment::Outcome;
use std::io::{BufWriter, Write};

#[path = "early_reward.rs"]
mod early_reward;

fn vector<T>(buf: &mut Vec<u8>, v: &[T], mut encode: impl FnMut(&mut Vec<u8>, &T)) {
    buf.extend_from_slice(&(v.len() as u32).to_le_bytes());
    for x in v {
        encode(buf, x)
    }
}
fn write_frame(
    buf: &mut Vec<u8>,
    p: &Packed,
    g: &Graph,
    idx: usize,
    lp: f32,
    value: f32,
    reward: f32,
    combat: bool,
) {
    buf.extend_from_slice(&(idx as u32).to_le_bytes());
    for x in [lp, value, reward] {
        buf.extend_from_slice(&x.to_le_bytes())
    }
    buf.push(u8::from(combat));
    macro_rules! column {
        ($v:expr) => {
            vector(buf, $v, |b, x| b.extend_from_slice(&x.to_le_bytes()))
        };
    }
    macro_rules! matrix {
        ($v:expr) => {
            vector(buf, $v, |b, row| {
                for x in row {
                    b.extend_from_slice(&x.to_le_bytes())
                }
            })
        };
    }
    column!(&p.ids);
    column!(&p.weights);
    column!(&p.ends);
    column!(&p.groups);
    column!(&p.static_rows);
    matrix!(&p.links);
    column!(&p.focus);
    matrix!(&p.actions);
    column!(&g.kinds);
    matrix!(&g.send);
    matrix!(&g.recv);
}
pub fn run(a: &Assets, f: &Features, r: &Rules, net: &Policy, work: &Path, jobs: &Value) {
    let mut report = vec![];
    let mut file = BufWriter::new(fs::File::create(work.join("rollout.bin")).unwrap());
    for job in jobs.as_array().unwrap() {
        let seed = job["seed"].as_u64().unwrap() as u32;
        let train = job["sample"] == true;
        let early = job
            .get("reward")
            .map(|key| early_reward::Boundary::parse(key.as_str().expect("reward version")));
        let mut rng = StdRng::seed_from_u64(job["rng"].as_u64().unwrap());
        let mut d = Driver::new(seed);
        let mut frame = d.observe();
        let task = job["task"].as_str().unwrap_or("A");
        let practice = task == "C";
        let mut tape = vec![];
        let mut acts = vec![];
        if let Some(prefix) = job["prefix"].as_array() {
            for physical in prefix {
                let native = physical.as_u64().unwrap() as usize;
                let local = (0..frame.view().menu.len())
                    .find(|&i| frame.native_index(i) == Some(native)).expect("prefix binding");
                frame = d.step(&frame, local).expect("natural prefix replay");
            }
            assert_eq!(frame.view().run.floor as i64, job["floor"].as_i64().unwrap());
            assert_eq!(frame.view().run.act as u64, job["act"].as_u64().unwrap());
            assert_eq!(d.environment().encounter().map(|x| x.0), job["enc"].as_str());
            assert!(frame.view().combat.is_some() && d.environment().outcome().is_none());
        }
        assert!(!practice || job["prefix"].is_array());
        let mut enc = Encoder::default();
        let mut high = frame.view().run.floor;
        let mut steps = 0;
        let mut data = vec![];
        let (mut inside, mut name, mut stage, mut turn) = (false, "", 0u8, 0u32);
        let mut bosses = vec![];
        let mut passed = vec![];
        let mut reward_sum = 0.;
        let mut fingerprint = 0u64;
        let status = loop {
            if let Some(end) = d.environment().outcome() {
                break format!("{end:?}");
            }
            if d.navigation_loop() {
                break "PolicyNavigationLoop".into();
            }
            if steps >= 2500 {
                break "Truncated".into();
            }
            let v = frame.view();
            let combat = v.combat.is_some();
            if combat && !inside {
                let (id, _, b) = d
                    .environment()
                    .encounter()
                    .unwrap_or(("unknown", "Special", 0));
                name = id;
                stage = b;
                turn = v.combat.unwrap().turn;
                if b > 0 {
                    bosses.push(b)
                }
            }
            let s = enc.encode(v, a);
            let p = prepare(s, a, f);
            if p.actions.is_empty() {
                break "EmptyMenu".into();
            }
            let g = net.graph(s, &p, r);
            let pred = net.forward(&p, f, &g);
            let best = (0..pred.logits.len())
                .reduce(|i, j| {
                    if pred.logits[j] > pred.logits[i] {
                        j
                    } else {
                        i
                    }
                })
                .unwrap();
            let idx = if train {
                let mut u = rng.gen::<f32>();
                pred.prob
                    .iter()
                    .position(|&w| {
                        u -= w;
                        u < 0.
                    })
                    .unwrap_or(best)
            } else {
                best
            };
            let native = frame.native_index(idx).unwrap();
            assert_eq!(p.actions[idx][2], native as i32);
            if job.get("task").is_some() {
                acts.push(v.run.act);
                if task == "A" && train { tape.push(native); }
            }
            let next = match d.step(&frame, idx) {
                Ok(x) => x,
                Err(e) => break format!("{e:?}"),
            };
            fingerprint = fingerprint.rotate_left(7) ^ native as u64;
            steps += 1;
            inside = combat;
            let v = next.view();
            let mut reward = 0f32;
            let advanced = v.run.floor.saturating_sub(high).max(0) as u32;
            let mut won_stage = 0;
            if v.run.floor > high {
                reward = 0.0005 * (v.run.floor - high) as f32;
                high = v.run.floor
            }
            if combat && v.combat.is_none() && stage > 0 {
                let win = !matches!(d.environment().outcome(), Some(Outcome::Death));
                let (hp, max, last) = d.environment().boss_progress(name);
                let damage = if max > 0 {
                    (1. - hp as f32 / max as f32).clamp(0., 1.)
                } else {
                    0.
                };
                let t = last.saturating_sub(turn) as f32;
                let score = if win {
                    1.
                } else {
                    0.8 * damage * damage + 0.15 * damage * (1. - (-t / 4.).exp())
                };
                reward += [0., 0.1, 0.3, 0.5, 1.][stage as usize] * score;
                if win {
                    won_stage = stage;
                    passed.push(stage)
                }
            }
            if let Some(rule) = early {
                reward = rule.transition(
                    advanced,
                    won_stage,
                    matches!(d.environment().outcome(), Some(Outcome::Victory)),
                );
            }
            let fight_end = practice && (v.combat.is_none() || d.environment().outcome().is_some());
            let fight_won = fight_end && !matches!(d.environment().outcome(), Some(Outcome::Death));
            if practice {
                reward = if fight_won {
                    1. + 0.5 * (v.run.hp as f32 / v.run.max_hp as f32).clamp(0., 1.)
                } else { 0. };
            }
            reward_sum += reward;
            if train {
                write_frame(
                    &mut data,
                    &p,
                    &g,
                    idx,
                    pred.prob[idx].ln(),
                    pred.values[usize::from(practice)],
                    reward,
                    combat,
                )
            }
            frame = next;
            if fight_end { break if fight_won { "BattleVictory" } else { "Death" }.into(); }
        };
        assert!(
            !matches!(status.as_str(), "EmptyMenu" | "Illegal" | "EnginePanic"),
            "collector {seed}: {status}"
        );
        let valid = status == "Death" || status == "Victory" || (practice && status == "BattleVictory");
        if valid && train {
            file.write_all(&data).unwrap()
        }
        let mut row = json!({"seed":seed,"steps":steps,"valid":valid,"status":status,"floor":high,"act":frame.view().run.act,"reward":reward_sum,"boss":bosses,"pass":passed,"actions_hash":format!("{fingerprint:016x}")});
        if job.get("task").is_some() {
            row["task"] = json!(task);
            row["rng"] = job["rng"].clone();
            row["acts"] = json!(acts);
            if task == "A" && train && status == "Victory" { row["tape"] = json!(tape); }
        }
        report.push(row);
    }
    file.flush().unwrap();
    save(&work.join("episodes.json"), &json!(report))
}
