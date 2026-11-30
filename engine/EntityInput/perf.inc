type Metric = (u64, u64, u64, u64);
fn tick(mut f: impl FnMut() -> usize) -> Metric {
    let (t, n) = timed(&mut f);
    let (aa, bb) = (ALLOC.load(Relaxed), BYTES.load(Relaxed));
    COUNT.store(true, Relaxed);
    black_box(f());
    COUNT.store(false, Relaxed);
    (
        t,
        ALLOC.load(Relaxed) - aa,
        BYTES.load(Relaxed) - bb,
        n as u64,
    )
}
fn many(v: &[Metric]) -> Value {
    let mut d = stats(v.to_vec());
    d["calls_per_s"] =
        json!(1e9 * v.len() as f64 / v.iter().map(|x| x.0).sum::<u64>().max(1) as f64);
    d
}
fn benchmark(panel: &[Pair], combat: bool, a: &Assets, t: &Table, c: &CommonTable) -> Value {
    let ps: Vec<_> = panel
        .iter()
        .filter(|p| p.o.combat.is_some() == combat)
        .collect();
    let mut metrics = BTreeMap::<&str, Vec<Metric>>::new();
    let mut enc = Encoder::default();
    let mut batch = Batch::default();
    let mut singles = Vec::new();
    for p in &ps {
        let v = p.f.view();
        let mut driver = Driver::from_environment(p.env.clone());
        black_box(driver.observe());
        let s = enc.encode(v, a);
        singles.push(s.clone());
        let ex = online::encode(v.combat, &t.index, c);
        for pass in 0..6 {
            let mut record = |k: &'static str, m: Metric| {
                if pass > 0 {
                    metrics.entry(k).or_default().push(m)
                }
            };
            record(
                "fw5_project",
                tick(|| {
                    black_box(p.env.observe());
                    0
                }),
            );
            record(
                "rep2_project_warm_map",
                tick(|| {
                    black_box(driver.observe());
                    0
                }),
            );
            record(
                "fw5_state",
                tick(|| black_box(split::state(&p.o)).len() * 2),
            );
            record(
                "fw5_menu",
                tick(|| {
                    black_box(
                        (0..v.menu.len())
                            .map(|i| split::action(&p.o, v.targets, i))
                            .collect::<Vec<_>>(),
                    )
                    .iter()
                    .map(|v| v.len() * 2)
                    .sum()
                }),
            );
            record(
                "rep1_state",
                tick(|| {
                    black_box(state(&p.o, t)).len() * 32
                        + black_box(online::encode(v.combat, &t.index, c)).bytes()
                }),
            );
            record(
                "rep1_menu",
                tick(|| {
                    black_box(
                        (0..v.menu.len())
                            .map(|i| common_action(&p.o, v.targets, i, t, &ex, c))
                            .collect::<Vec<_>>(),
                    )
                    .len()
                        * 96
                }),
            );
            record(
                "rep0_state_only",
                tick(|| black_box(state(&p.o, t)).len() * 32),
            );
            record(
                "rep1_extra_only",
                tick(|| black_box(online::encode(v.combat, &t.index, c)).bytes()),
            );
            record(
                "rep0_menu_only",
                tick(|| {
                    black_box(
                        (0..v.menu.len())
                            .map(|i| action(&p.o, v.targets, i, t))
                            .collect::<Vec<_>>(),
                    )
                    .len()
                        * 80
                }),
            );
            record(
                "rep2_cold_buffer",
                tick(|| black_box(Encoder::default().encode(v, a)).bytes()),
            );
            record(
                "rep2_state",
                tick(|| black_box(enc.prepare(v, a).state()).bytes()),
            );
            let mut ready = enc.prepare(v, a);
            record(
                "rep2_menu",
                tick(|| black_box(ready.menu()).actions.len() * std::mem::size_of::<ei::Action>()),
            );
            record(
                "rep2_state_menu",
                tick(|| black_box(enc.encode(v, a)).bytes()),
            );
        }
    }
    let mut aggregate = vec![];
    let mut copy = vec![];
    let mut mirror = Batch::default();
    for pass in 0..12 {
        let m = tick(|| {
            batch.clear();
            for s in &singles {
                batch.push(s);
            }
            black_box(batch.data.bytes() + batch.samples.len() * 32)
        });
        let c = tick(|| {
            macro_rules! cp {
                ($a:expr,$b:expr) => {{
                    $a.clear();
                    $a.extend_from_slice(&$b);
                    black_box(&$a);
                }};
            }
            cp!(mirror.data.entities, batch.data.entities);
            cp!(mirror.data.values, batch.data.values);
            cp!(mirror.data.text, batch.data.text);
            cp!(mirror.data.actions, batch.data.actions);
            cp!(mirror.samples, batch.samples);
            mirror.data.bytes() + mirror.samples.len() * 32
        });
        if pass > 0 {
            aggregate.push(m);
            copy.push(c)
        }
    }
    let mut pairs = json!({});
    for (k, v) in metrics {
        pairs[k] = many(&v);
    }
    pairs["batch_append_all"] = many(&aggregate);
    pairs["host_transfer_all"] = many(&copy);
    pairs["states"] = json!(ps.len());
    let modes = ["FW5", "REP0", "REP0_plus_common_state", "REP1", "REP2"];
    let mut series: BTreeMap<&str, Vec<f64>> = BTreeMap::new();
    for round in 0..6 {
        for index in 0..modes.len() {
            let mode = modes[(round + index) % modes.len()];
            let (ns, ()) = timed(|| {
                for _ in 0..12 {
                    for p in &ps {
                        let v = p.f.view();
                        match mode {
                            "FW5" => {
                                black_box(fw5::encode(&p.o, Some(v.targets)));
                            }
                            "REP0" | "REP0_plus_common_state" => {
                                black_box(state(&p.o, t));
                                if mode == "REP0_plus_common_state" {
                                    black_box(online::encode(v.combat, &t.index, c));
                                }
                                black_box(
                                    (0..v.menu.len())
                                        .map(|i| action(&p.o, v.targets, i, t))
                                        .collect::<Vec<_>>(),
                                );
                            }
                            "REP1" => {
                                black_box(state(&p.o, t));
                                let ex = online::encode(v.combat, &t.index, c);
                                black_box(
                                    (0..v.menu.len())
                                        .map(|i| common_action(&p.o, v.targets, i, t, &ex, c))
                                        .collect::<Vec<_>>(),
                                );
                                black_box(ex);
                            }
                            _ => {
                                black_box(enc.encode(v, a));
                            }
                        }
                    }
                }
            });
            if round > 0 {
                series
                    .entry(mode)
                    .or_default()
                    .push(12e9 * ps.len() as f64 / ns as f64);
            }
        }
    }
    pairs["throughput_rounds"] = json!(series);
    for (mode, mut values) in series {
        values.sort_by(f64::total_cmp);
        pairs["state_with_menu_per_s"][mode] = json!(values[values.len() / 2]);
    }
    pairs
}
fn static_perf(a: &Assets) -> Value {
    let load: Vec<_> = (0..6)
        .map(|_| {
            let (t, loaded) = timed(Assets::load);
            drop(loaded);
            let (aa, bb, ff) = (
                ALLOC.load(Relaxed),
                BYTES.load(Relaxed),
                FREED.load(Relaxed),
            );
            COUNT.store(true, Relaxed);
            let loaded = Assets::load();
            COUNT.store(false, Relaxed);
            let allocated = BYTES.load(Relaxed) - bb;
            let retained = allocated - (FREED.load(Relaxed) - ff);
            drop(loaded);
            (t, ALLOC.load(Relaxed) - aa, allocated, retained)
        })
        .collect();
    let mut id = 0;
    let keys = ["Headbutt", "BodySlam", "ShrugItOff", "Bloodletting"];
    let lookup: Vec<_> = (0..64)
        .map(|_| {
            let mut m = tick(|| {
                for _ in 0..256 {
                    id = (id + 1) % 4;
                    let slot = a.card_slots[black_box(keys[id])];
                    black_box(a.common.spans[slot as usize]);
                }
                0
            });
            m.0 /= 256;
            m
        })
        .collect();
    json!({"load":many(&load),"lookup_name_and_span":many(&lookup),"symbols":a.symbols.len(),"card_slots":a.card_slots.len(),"relations":a.common.records.len(),"load_retained_heap_bytes":load[0].3,"enemy_species_refs":a.enemy_species.len()})
}
