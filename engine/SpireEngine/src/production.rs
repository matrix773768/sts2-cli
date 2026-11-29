use crate::strategy::{Greedy, Strategy};
use crate::{
    environment::{Environment, Observation, Outcome},
    inference::{Lightweight, Model, ENCODER, POLICY},
    ENGINE, PROTOCOL, RULES,
};
use serde_json::{json, Value};
use std::{
    io::{self, Write},
    time::Instant,
};
fn record(w: &mut impl Write, v: &Value) -> io::Result<()> {
    serde_json::to_writer(&mut *w, v)?;
    w.write_all(b"\n")
}
struct Lane {
    env: Environment,
    seed: u32,
    steps: usize,
    battles: usize,
    in_fight: bool,
    end: Option<Outcome>,
    last_floor: i32,
}
/// One call per policy per batch of ready lanes. Replace either policy independently.
pub fn run_batch(
    seeds: &[u32],
    combat: &dyn Model,
    overworld: &dyn Model,
    cap: usize,
    out: &mut impl Write,
) -> io::Result<Value> {
    run_with_strategies(seeds, combat, overworld, &Greedy, &Greedy, cap, out)
}
pub fn run_with_strategies(
    seeds: &[u32],
    combat: &dyn Model,
    overworld: &dyn Model,
    combat_strategy: &dyn Strategy,
    run_strategy: &dyn Strategy,
    cap: usize,
    out: &mut impl Write,
) -> io::Result<Value> {
    let start = Instant::now();
    let mut lanes: Vec<_> = seeds
        .iter()
        .map(|&seed| Lane {
            env: Environment::new(seed),
            seed,
            steps: 0,
            battles: 0,
            in_fight: false,
            end: None,
            last_floor: 0,
        })
        .collect();
    let mut times = [0u64; 4];
    let mut calls = 0;
    let mut samples = 0;
    let mut max_batch = 0;
    record(
        out,
        &json!({"type":"header","engine":ENGINE,"rules":RULES,"wire":PROTOCOL,"encoder":ENCODER,"combat_model":combat.id(),"run_model":overworld.id(),"lightweight_scoring":POLICY,"combat_strategy":combat_strategy.id(),"run_strategy":run_strategy.id()}),
    )?;
    loop {
        let mut ready = vec![];
        for (i, l) in lanes.iter_mut().enumerate() {
            if l.end.is_some() {
                continue;
            }
            let tick = Instant::now();
            let o = l.env.observe();
            times[0] += tick.elapsed().as_nanos() as u64;
            l.last_floor = o.run.floor;
            if l.in_fight && o.combat.is_none() {
                record(
                    out,
                    &json!({"type":"battle_end","run":i,"steps":l.steps,"floor":l.last_floor,"outcome":if l.env.outcome()==Some(Outcome::Death){"death"}else{"survived"},"resources":o.run}),
                )?;
            }
            if !l.in_fight && o.combat.is_some() {
                l.battles += 1;
                record(
                    out,
                    &json!({"type":"battle_root","run":i,"step":l.steps,"run_facts":o.run,"board":o.combat}),
                )?;
            }
            l.in_fight = o.combat.is_some();
            l.end = l
                .env
                .outcome()
                .or_else(|| (l.steps >= cap).then_some(Outcome::Truncated))
                .or_else(|| {
                    o.menu
                        .is_empty()
                        .then(|| Outcome::Unresolved("empty menu".into()))
                });
            if l.end.is_none() {
                ready.push((i, o))
            }
        }
        if ready.is_empty() {
            break;
        }
        for (is_combat, model) in [(true, combat), (false, overworld)] {
            let group: Vec<_> = ready
                .iter()
                .filter(|(_, o)| o.combat.is_some() == is_combat)
                .collect();
            if group.is_empty() {
                continue;
            }
            let inputs: Vec<_> = group.iter().map(|(_, o)| o).collect();
            let tick = Instant::now();
            let values = model.batch(&inputs);
            times[1] += tick.elapsed().as_nanos() as u64;
            calls += 1;
            samples += group.len();
            max_batch = max_batch.max(group.len());
            if values.len() != group.len() {
                return Err(io::Error::other("model batch length mismatch"));
            }
            for ((i, o), v) in group.into_iter().zip(values) {
                let l = &mut lanes[*i];
                if v.logits.len() != o.menu.len()
                    || !v.value.is_finite()
                    || !v.logits.iter().all(|x| x.is_finite())
                {
                    return Err(io::Error::other("invalid model output"));
                }
                let strategy = if is_combat {
                    combat_strategy
                } else {
                    run_strategy
                };
                let choice = strategy
                    .select(o, &v)
                    .filter(|i| *i < o.menu.len())
                    .ok_or_else(|| io::Error::other("invalid strategy binding"))?;
                let tick = Instant::now();
                let result = l.env.step(o, choice);
                times[2] += tick.elapsed().as_nanos() as u64;
                let tick = Instant::now();
                record(
                    out,
                    &json!({"type":"decision","run":i,"step":l.steps,"observation":o,"index":choice,"evaluation":v,"error":result.as_ref().err()}),
                )?;
                times[3] += tick.elapsed().as_nanos() as u64;
                if let Err(reason) = result {
                    l.end = Some(reason)
                } else {
                    l.steps += 1
                }
            }
        }
    }
    let outcomes:Vec<_>=lanes.iter().enumerate().map(|(i,l)|json!({"run":i,"seed":l.seed,"steps":l.steps,"battles":l.battles,"floor":l.last_floor,"outcome":l.end})).collect();
    for (row, lane) in outcomes.iter().zip(&lanes) {
        record(
            out,
            &json!({"type":"run_end","result":row,"last_observation":lane.env.observe()}),
        )?
    }
    out.flush()?;
    Ok(
        json!({"runs":outcomes,"batch_calls":calls,"samples":samples,"max_batch":max_batch,"wall_ns":start.elapsed().as_nanos() as u64,"projection_menu_encoding_ns":times[0],"inference_ns":times[1],"legal_bind_and_rule_ns":times[2],"decision_json_write_ns":times[3]}),
    )
}
fn best(o: &Observation) -> usize {
    Lightweight.batch(&[o])[0].best().unwrap()
}
pub fn fork_map(seed: u32) -> Result<Value, String> {
    let mut e = Environment::new(seed);
    for _ in 0..200 {
        let o = e.observe();
        let moves: Vec<_> = o
            .menu
            .iter()
            .enumerate()
            .filter(|(_, a)| a.starts_with("Move "))
            .map(|(i, _)| i)
            .collect();
        if moves.len() > 1 {
            let saved = e.checkpoint();
            let mut results = vec![];
            for i in [moves[0], moves[1], moves[0]] {
                e.restore(&saved);
                e.step(&o, i).map_err(|v| format!("{v:?}"))?;
                for _ in 0..100 {
                    let q = e.observe();
                    if let Some(b) = q.combat {
                        results.push(json!({"index":i,"route":q.run.route,"board":b}));
                        break;
                    }
                    if e.outcome().is_some() || q.menu.is_empty() {
                        return Err("branch ended before combat".into());
                    }
                    e.step(&q, best(&q)).map_err(|v| format!("{v:?}"))?;
                }
            }
            if results.len() != 3
                || results[0] != results[2]
                || results[0]["route"] == results[1]["route"]
            {
                return Err("map restoration mismatch".into());
            }
            return Ok(json!({"branches":results}));
        }
        if o.menu.is_empty() {
            break;
        }
        e.step(&o, best(&o)).map_err(|v| format!("{v:?}"))?;
    }
    Err("map fork unavailable".into())
}
pub fn core(seed: u32, out: &mut impl Write) -> Result<Value, String> {
    let mut e = Environment::new(seed);
    for _ in 0..4000 {
        let o = e.observe();
        if let Ok(root) = e.public_root() {
            let tick = Instant::now();
            let again = e.public_root()?;
            let root_ns = tick.elapsed().as_nanos() as u64;
            drop(again);
            let menu = root.legal();
            let tick = Instant::now();
            let edges = root.expand_many(&(0..menu.len()).collect::<Vec<_>>());
            let expand_ns = tick.elapsed().as_nanos() as u64;
            let fixtures = crate::reference::cases()?;
            record(out, &json!({"type":"migration_fixtures","cases":fixtures}))
                .map_err(|v| v.to_string())?;
            let mut linked = false;
            let mut children = 0;
            let mut physical = 0;
            let mut c_count = 0;
            let mut resume_ns = 0;
            let mut support = 0;
            let mut sample_ns = 0;
            record(out,&json!({"type":"root","engine":ENGINE,"wire":PROTOCOL,"rules":RULES,"run":root.resources(),"board":root.observe(),"menu":menu.iter().map(|a|format!("{a:?}")).collect::<Vec<_>>()})).map_err(|v|v.to_string())?;
            for (i, edge) in edges.into_iter().enumerate() {
                physical += edge.physical_steps;
                children += edge.children.len();
                record(out,&json!({"type":"edge","action":i,"unresolved":edge.unresolved,"reason":edge.reason,"physical":edge.physical_steps})).map_err(|v|v.to_string())?;
                for (p, n) in edge.children {
                    record(out,&json!({"type":"child","action":i,"mass":p,"board":n.observe(),"c":n.boundary()})).map_err(|v|v.to_string())?;
                    if !linked && n.boundary().is_none() {
                        if let Some(stop) = n
                            .legal()
                            .iter()
                            .position(|a| matches!(a, sts2_core::Action::EndTurn))
                        {
                            let next = n.expand(stop);
                            for (prob, leaf) in next.children {
                                if leaf.boundary().is_some() || leaf.observe().terminal.is_some() {
                                    let q = leaf.model_input().ok_or("missing context")?;
                                    record(out,&json!({"type":"two_edge_leaf","path":[i,stop],"mass":p*prob,"boundary":leaf.boundary(),"observation":q,"evaluation":Lightweight.batch(&[&q])[0]})).map_err(|v|v.to_string())?;
                                    linked = true;
                                }
                            }
                        }
                    }
                    if n.boundary().is_some() {
                        c_count += 1;
                        let tick = Instant::now();
                        let after = n.resume();
                        resume_ns += tick.elapsed().as_nanos() as u64;
                        if (after.children.iter().map(|(p, _)| p).sum::<f64>() + after.unresolved
                            - 1.)
                            .abs()
                            > 1e-9
                        {
                            return Err("mass not conserved".into());
                        }
                        support += after.children.len();
                        record(out,&json!({"type":"C_resolution","unresolved":after.unresolved,"reason":after.reason,"transitions":after.physical_steps})).map_err(|v|v.to_string())?;
                        let inputs: Vec<_> = after
                            .children
                            .iter()
                            .filter_map(|(_, b)| b.model_input())
                            .collect();
                        let values = Lightweight.batch(&inputs.iter().collect::<Vec<_>>());
                        for ((p, b), value) in after.children.into_iter().zip(values) {
                            record(out,&json!({"type":"C_successor","conditional_mass":p,"board":b.observe(),"evaluation":value})).map_err(|v|v.to_string())?
                        }
                        let tick = Instant::now();
                        let sample = n.sample(47).resume()?;
                        sample_ns += tick.elapsed().as_nanos() as u64;
                        record(out,&json!({"type":"sampled_C_successor","search_seed":47,"board":sample.observe()})).map_err(|v|v.to_string())?;
                    }
                }
            }
            out.flush().map_err(|v| v.to_string())?;
            return Ok(
                json!({"floor":o.run.floor,"actions":menu.len(),"children":children,"physical":physical,"c":c_count,"C_support":support,"two_edge_leaf":linked,"mechanism_cases":fixtures,"root_ns":root_ns,"expand_ns":expand_ns,"C_resume_ns":resume_ns,"C_sample_ns":sample_ns}),
            );
        }
        if e.outcome().is_some() || o.menu.is_empty() {
            break;
        }
        e.step(&o, best(&o)).map_err(|v| format!("{v:?}"))?;
    }
    Err("no supported natural opening for this seed".into())
}
