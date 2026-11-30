fn legacy_hidden(m: &Model, c: Option<&Cross>, p: &Packed, f: &Features, g: &Graph) -> Hidden {
    m.encode_with(p, f, |rows| {
        if let Some(c) = c {
            c.interact_into(rows, p, g, 2, &mut Scratch::default())
        }
    })
}
fn deck_receives(p: &Packed, g: &Graph) -> bool {
    g.recv.iter().any(|row| p.groups[row[0] as usize] == 1)
}
fn verify_cache(
    sequence: &[(String, Sample)],
    m: &Model,
    c: Option<&Cross>,
    a: &Assets,
    f: &Features,
    r: &Rules,
) -> Value {
    let mut reuse = Reuse::new(m);
    reuse.time_pools = true;
    let mut pool_times: [[Vec<u64>; 2]; 2] = Default::default();
    let mut graph = GraphCache::new(r);
    let mut scratch = Scratch::default();
    let mut packed = Packed::default();
    let mut err = [0f32; 5];
    let mut mismatch = 0;
    let mut total = 0;
    for (name, s) in sequence {
        let reference = prepare(s, a, f);
        prepare_into(&mut packed, s, a, f);
        assert!(reference == packed);
        let off = if c.is_some() {
            Graph::build(s, &reference, r)
        } else {
            Graph::default()
        };
        let on = if c.is_some() {
            graph.get(s, &packed)
        } else {
            &off
        };
        assert!(&off == on, "graph {name}");
        let expected = legacy_hidden(m, c, &reference, f, &off);
        let y = m.score(&reference, &expected);
        let reference_y = if let Some(c) = c {
            c.forward(&reference, f, &off, 2)
        } else {
            m.forward(&reference, f)
        };
        assert_eq!(y.logits, reference_y.logits);
        assert_eq!(y.prob, reference_y.prob);
        assert_eq!(y.values, reference_y.values);
        let actual = reuse.encode(&packed, deck_receives(&packed, on), |rows| {
            if let Some(c) = c {
                c.interact_into(rows, &packed, on, 2, &mut scratch)
            }
        });
        let z = m.score(&packed, actual);
        for (j, (left, right)) in [
            (expected.rows.as_flattened(), actual.rows.as_flattened()),
            (&expected.context[..], &actual.context[..]),
            (&y.logits, &z.logits),
            (&y.prob, &z.prob),
            (&y.values[..], &z.values[..]),
        ]
        .into_iter()
        .enumerate()
        {
            err[j] = err[j].max(error(left, right))
        }
        mismatch += usize::from(best(&z.logits) != best(&y.logits));
        for (group, measurement) in reuse.pool_measurements.iter().enumerate() {
            if let Some((hit, ns)) = measurement {
                pool_times[group][usize::from(*hit)].push(*ns)
            }
        }
        total += s.actions.len();
    }
    assert!(
        err.iter().all(|&v| v == 0.) && mismatch == 0,
        "legacy {err:?}"
    );
    json!({"observations":sequence.len(),"legal_rows":total,"max_abs_hidden_context_logits_prob_value":err,"greedy_differences":mismatch,
           "deck_map_miss_hit_ns":pool_times.map(|pair|pair.map(stats))})
}
fn old_perf(
    seq: &[(String, Sample)],
    m: &Model,
    c: Option<&Cross>,
    a: &Assets,
    f: &Features,
    r: &Rules,
    cached: bool,
) -> Value {
    let mut times = vec![];
    let mut calls = vec![];
    let mut bytes = vec![];
    let mut total_ns = 0;
    let (mut raw, mut dense, mut total, mut groups, mut gh, mut prefixes) = (0, 0, 0, 0, 0, 0);
    let (mut hit_ns, mut miss_ns, mut pack_ns, mut graph_ns, mut encoding_ns, mut head_ns) =
        (vec![], vec![], vec![], vec![], vec![], vec![]);
    for _ in 0..4 {
        let mut buf = Packed::default();
        let mut reuse = Reuse::new(m);
        let mut scratch = Scratch::default();
        let mut graphs = GraphCache::new(r);
        for (_, s) in seq {
            let t = Instant::now();
            let nc = CALLS.load(Relaxed);
            let nb = BYTES.load(Relaxed);
            if cached {
                prepare_into(&mut buf, s, a, f)
            } else {
                buf = prepare(s, a, f)
            }
            let ptime = t.elapsed().as_nanos() as u64;
            let gt = Instant::now();
            let local;
            let g = if cached && c.is_some() {
                graphs.get(s, &buf)
            } else {
                local = if c.is_some() {
                    Graph::build(s, &buf, r)
                } else {
                    Graph::default()
                };
                &local
            };
            let gtime = gt.elapsed().as_nanos() as u64;
            let e = Instant::now();
            let h;
            let x = if cached {
                reuse.encode(&buf, deck_receives(&buf, g), |rows| {
                    if let Some(c) = c {
                        c.interact_into(rows, &buf, g, 2, &mut scratch)
                    }
                })
            } else {
                h = legacy_hidden(m, c, &buf, f, g);
                &h
            };
            let etime = e.elapsed().as_nanos() as u64;
            let astart = Instant::now();
            std::hint::black_box(m.score(&buf, x));
            let atime = astart.elapsed().as_nanos() as u64;
            let ns = t.elapsed().as_nanos() as u64;
            let alloc = CALLS.load(Relaxed) - nc;
            let b = BYTES.load(Relaxed) - nb;
            total_ns += ns;
            times.push(ns);
            calls.push(alloc as u64);
            bytes.push(b as u64);
            pack_ns.push(ptime);
            graph_ns.push(gtime);
            encoding_ns.push(etime);
            head_ns.push(atime);
            if cached {
                let hits = reuse.hits;
                raw += hits.raw;
                dense += hits.dense;
                total += hits.total;
                groups += hits.groups;
                prefixes += hits.prefixes;
                if c.is_some() {
                    if graphs.hit {
                        gh += 1;
                        hit_ns.push(gtime)
                    } else {
                        miss_ns.push(gtime)
                    }
                }
            }
        }
    }
    json!({"n":times.len(),"states_s":times.len() as f64*1e9/total_ns as f64,"prepare_graph_entity_heads_total_ns":[stats(pack_ns),stats(graph_ns),stats(encoding_ns),stats(head_ns),stats(times)],
        "allocations":stats(calls),"allocated_bytes":stats(bytes),"raw_dense_total_pool_graph_prefix":[raw,dense,total,groups,gh,prefixes],"graph_hit_ns":stats(hit_ns),"graph_miss_ns":stats(miss_ns)})
}
fn audit(
    cases: &[fixtures::Case],
    a: &Assets,
    f: &Features,
    r: &Rules,
    work: &Path,
    exp: &Path,
) -> Value {
    let mut result = json!({});
    let panel: Vec<_> = cases
        .iter()
        .filter(|c| c.group == "frozen")
        .map(|c| (c.name.clone(), c.sample.clone()))
        .collect();
    let mut seq: Vec<_> = cases
        .iter()
        .map(|c| (c.name.clone(), c.sample.clone()))
        .collect();
    let base = cases
        .iter()
        .find(|c| c.name == "five")
        .unwrap()
        .sample
        .clone();
    let mut checks = vec![];
    for (label, k, z, j) in [
        ("upgrade", Kind::Card, Zone::Deck, 2),
        ("instance_cost", Kind::Card, Zone::Hand, 4),
        ("relic_counter", Kind::Relic, Zone::RunRelic, 0),
        ("act", Kind::Run, Zone::Run, 1),
        ("route_position", Kind::Route, Zone::Route, 0),
    ] {
        let mut changed = base.clone();
        let e = changed
            .entities
            .iter()
            .find(|e| e.kind == k as i32 && e.zone == z as i32)
            .unwrap();
        let val = &mut changed.values[e.value_offset as usize + j];
        *val = if *val == i32::MIN { 1 } else { *val + 1 };
        seq.extend([
            (label.to_string(), changed),
            (format!("restore/{label}"), base.clone()),
        ]);
        checks.push(label);
    }
    let mut extended = base.clone();
    let card = extended
        .entities
        .iter()
        .find(|e| e.zone == Zone::Deck as i32)
        .unwrap()
        .clone();
    extended.entities.push(card.clone());
    seq.push(("deck_add".into(), extended.clone()));
    extended.entities.pop();
    seq.push(("deck_remove".into(), extended));
    for (name, k) in [("enchant", Kind::Enchant), ("variable", Kind::Variable)] {
        let mut s = base.clone();
        let mut e = card.clone();
        e.kind = k as i32;
        e.zone = Zone::Other as i32;
        e.parent = s
            .entities
            .iter()
            .position(|e| e.zone == Zone::Hand as i32)
            .unwrap() as i32;
        e.value_offset = s.values.len() as i32;
        e.value_count = 1;
        s.values.push(2);
        s.entities.push(e);
        seq.push((name.into(), s.clone()));
        *s.values.last_mut().unwrap() = 7;
        seq.push((format!("{name}/changed"), s))
    }
    let mut s = base.clone();
    let e = s
        .entities
        .iter_mut()
        .find(|e| e.kind == Kind::MapNode as i32 && e.value_count > 2)
        .unwrap();
    e.identity = 0;
    s.values[e.value_offset as usize + 2] = 0;
    seq.push(("map_changed".into(), s));
    for mode in ["A", "B", "P2"] {
        let dir = work.join(format!("old-{mode}"));
        let plain = Model::load(&dir.join("weights.bin"), f);
        let cross = (mode == "P2")
            .then(|| Cross::load(&dir.join("weights.bin"), &dir.join("extra.bin"), f, r));
        let c = cross.as_ref();
        let m = c.map(Cross::base).unwrap_or(&plain);
        let paired_off = replay(exp, a, |s| {
            let p = prepare(s, a, f);
            let y = if let Some(c) = c {
                c.forward(&p, f, &Graph::build(s, &p, r), 2)
            } else {
                m.forward(&p, f)
            };
            let i = best(&y.logits).unwrap();
            (i, p.actions[i][2])
        });
        if mode == "A" {
            result[mode] = json!({"paired_off":paired_off});
            continue;
        }
        let mut reuse = Reuse::new(m);
        let mut pack = Packed::default();
        let mut gc = GraphCache::new(r);
        let mut scratch = Scratch::default();
        let paired_on = replay(exp, a, |s| {
            prepare_into(&mut pack, s, a, f);
            let empty = Graph::default();
            let g = if c.is_some() {
                gc.get(s, &pack)
            } else {
                &empty
            };
            let h = reuse.encode(&pack, deck_receives(&pack, g), |x| {
                if let Some(c) = c {
                    c.interact_into(x, &pack, g, 2, &mut scratch)
                }
            });
            let i = best(&m.score(&pack, h).logits).unwrap();
            (i, pack.actions[i][2])
        });
        assert_eq!(paired_off["greedy"], paired_on["greedy"]);
        let mut natural = vec![];
        for seed in [94430123, 94430124] {
            let mut d = Driver::new(seed);
            let mut e = Encoder::default();
            let mut frame = d.observe();
            for i in 0..180 {
                let s = e.encode(frame.view(), a);
                natural.push((format!("{seed}/{i}"), s.clone()));
                let p = prepare(s, a, f);
                let g = if c.is_some() {
                    Graph::build(s, &p, r)
                } else {
                    Graph::default()
                };
                let y = m.score(&p, &legacy_hidden(m, c, &p, f, &g));
                let Some(idx) = best(&y.logits) else { break };
                if i > 1 && p.actions.len() > 1 {
                    let mut fork = d.clone();
                    let forked = fork.observe();
                    if let Ok(next) = fork.step(&forked, (idx + 1) % p.actions.len()) {
                        seq.push(("fork".into(), e.encode(next.view(), a).clone()))
                    }
                }
                match d.step(&frame, idx) {
                    Ok(next) => frame = next,
                    Err(_) => break,
                }
                if d.navigation_loop() || d.environment().outcome().is_some() {
                    break;
                }
            }
        }
        let mut all = seq.clone();
        all.extend_from_slice(&natural);
        let mut row = verify_cache(&all, m, c, a, f, r);
        row["mutation_checks"] = json!(checks);
        row["paired_off"] = paired_off;
        row["paired_on"] = paired_on;
        for (label, s) in [("frozen", &panel), ("natural", &natural)] {
            row[label] = json!({"off":old_perf(s,m,c,a,f,r,false),"on":old_perf(s,m,c,a,f,r,true)})
        }
        let stress = vec![
            (
                "stress".to_owned(),
                cases
                    .iter()
                    .find(|c| c.name == "stress")
                    .unwrap()
                    .sample
                    .clone()
            );
            12
        ];
        row["stress_repeated"] =
            json!({"off":old_perf(&stress,m,c,a,f,r,false),"on":old_perf(&stress,m,c,a,f,r,true)});
        result[mode] = row;
    }
    result
}
