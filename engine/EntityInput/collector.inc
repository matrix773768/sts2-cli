fn choose(o: &Observation, targets: &[Option<usize>], mask: bool, net: &Net) -> usize {
    let (s, act) = fw5::encode(o, Some(targets));
    let raw = Lightweight.batch(&[o]).pop().unwrap().logits;
    let max = raw.iter().copied().fold(f32::NEG_INFINITY, f32::max);
    let prior: Vec<_> = raw.iter().map(|p| (p - max).clamp(-18., 0.)).collect();
    let (logits, _) = net.forward(&s, &act, &prior, false);
    let Menu::Run(menu) = &o.bindings else {
        unreachable!()
    };
    (0..menu.len())
        .filter(|i| !(mask && menu[*i] == RunAction::ConfirmDeckSelection))
        .reduce(|i, j| if logits[j] > logits[i] { j } else { i })
        .unwrap()
}
fn rollout(trace: &Value, net: &Net, assets: &Assets) -> (Vec<Pair>, Value) {
    let seed = trace["seed"].as_u64().unwrap() as u32;
    let acts: Vec<usize> = serde_json::from_value(trace["actions"].clone()).unwrap();
    let mut subset = vec![];
    let mut old = Environment::new(seed);
    let mut d = Driver::new(seed);
    let mut f = d.observe();
    let mut nav = rest::Navigation::default();
    let mut o = old.observe();
    let mut phases = BTreeMap::new();
    let mut fingerprint = 0u64;
    for (i, &native) in acts.iter().enumerate() {
        let Menu::Run(menu) = &o.bindings else {
            unreachable!()
        };
        let v = f.view();
        assert_eq!(menu, v.menu);
        assert_eq!(v.masked.is_some(), nav.mask_cancel(&o));
        assert_eq!(o.combat.as_ref(), v.combat);
        assert_eq!(o.run.map, *v.map);
        let mut r = o.run.clone();
        r.map.clear();
        assert_eq!(&r, v.run);
        assert_eq!(o.history, v.history);
        assert!(v
            .targets
            .iter()
            .copied()
            .eq(menu.iter().map(|a| old.offered_deck_index(a))));
        fingerprint = fingerprint.rotate_left(7)
            ^ fnv(&serde_json::to_vec(&(&o, v.targets, native)).unwrap());
        let count = phases.entry(o.run.phase.clone()).or_insert(0);
        *count += 1;
        if *count <= 3 || i % 19 == 0 {
            subset.push(pair(&old));
        }
        let actor = native - usize::from(v.masked.is_some_and(|m| m < native));
        assert_eq!(f.native_index(actor), Some(native));
        let action = menu[native];
        old.step(&o, native).unwrap();
        let next = old.observe();
        if o.run.phase == "RestSite" || nav.repeat_streak > 0 {
            nav.observe(&o, action, &next, old.empty_rest_cancel());
        }
        f = d.step(&f, actor).unwrap();
        o = next;
    }
    assert_eq!(serde_json::to_value(&o.run).unwrap(), trace["end"]);
    assert_eq!(old.outcome(), d.environment().outcome());
    let end = d.environment().observe();
    assert_eq!(end.run, o.run);
    assert_eq!(
        format!("{:?}", old.outcome().unwrap()),
        trace["status"].as_str().unwrap()
    );
    let mut ledger = json!({"steps":acts.len(),"terminal":trace["status"],"hp":o.run.hp,"gold":o.run.gold,"floor":o.run.floor,
        "phases":phases,"public_menu_action_fingerprint":format!("{fingerprint:016x}"),"frozen_exe_worker_s":trace["worker_s"]});
    // Fixed behavior replay removes scorer cost from both sides. Live shadow keeps the exact FW5 scorer.
    for round in 0..5 {
        for mode in if round % 2 == 0 {
            [
                "fw5_replay",
                "compact_replay",
                "fw5_live",
                "compact_live",
                "live_with_shadow",
            ]
        } else {
            [
                "live_with_shadow",
                "compact_live",
                "fw5_live",
                "compact_replay",
                "fw5_replay",
            ]
        } {
            let mut samples = vec![];
            let mut extra_ns = 0u64;
            let mut enc = Encoder::default();
            let started = Instant::now();
            if mode == "compact_replay" || mode == "compact_live" {
                let mut d = Driver::new(seed);
                let mut f = d.observe();
                for &native in &acts {
                    let t = Instant::now();
                    if mode == "compact_live" {
                        let bridge = Instant::now();
                        let obs = spire_engine::rep2_witness::scorer_observation(&f);
                        extra_ns += bridge.elapsed().as_nanos() as u64;
                        assert_eq!(
                            native,
                            choose(&obs, f.view().targets, f.view().masked.is_some(), net)
                        );
                    }
                    let s = black_box(enc.encode(f.view(), assets));
                    let actor = native - usize::from(f.view().masked.is_some_and(|m| m < native));
                    assert_eq!(s.actions[actor].native_menu_index, native as i32);
                    f = d.step(&f, actor).unwrap();
                    samples.push(t.elapsed().as_nanos() as u64);
                }
            } else {
                let mut e = Environment::new(seed);
                let mut o = e.observe();
                let mut nav = rest::Navigation::default();
                for &expected in &acts {
                    let t = Instant::now();
                    let Menu::Run(menu) = &o.bindings else {
                        unreachable!()
                    };
                    let targets: Vec<_> = menu.iter().map(|x| e.offered_deck_index(x)).collect();
                    let masked = nav.mask_cancel(&o);
                    let native = if mode == "fw5_replay" {
                        black_box(fw5::encode(&o, Some(&targets)));
                        expected
                    } else {
                        choose(&o, &targets, masked, net)
                    };
                    assert_eq!(native, expected);
                    if mode == "live_with_shadow" {
                        let shadow = Instant::now();
                        let ext =
                            spire_engine::rep2_witness::shadow_offers(&e, menu, o.combat.as_ref());
                        let view = View {
                            run: &o.run,
                            combat: o.combat.as_ref(),
                            map: &o.run.map,
                            menu,
                            targets: &targets,
                            history: &o.history,
                            offers: &ext,
                            masked: if masked {
                                menu.iter()
                                    .position(|a| *a == RunAction::ConfirmDeckSelection)
                            } else {
                                None
                            },
                        };
                        black_box(enc.encode(view, assets));
                        extra_ns += shadow.elapsed().as_nanos() as u64;
                    }
                    let action = menu[native];
                    e.step(&o, native).unwrap();
                    let after = e.observe();
                    if o.run.phase == "RestSite" || nav.repeat_streak > 0 {
                        nav.observe(&o, action, &after, e.empty_rest_cancel());
                    }
                    o = after;
                    samples.push(t.elapsed().as_nanos() as u64);
                }
            }
            let wall = started.elapsed().as_nanos() as u64;
            samples.sort_unstable();
            if round > 0 {
                if !ledger[mode].is_array() {
                    ledger[mode] = json!([]);
                }
                ledger[mode].as_array_mut().unwrap().push(json!({"elapsed_ns":wall,"isolated_shadow_or_bridge_ns":extra_ns,"step_p50_ns":samples[(samples.len()-1)/2],"step_p95_ns":samples[(95*samples.len()).div_ceil(100)-1],"decisions_per_s":1e9*acts.len()as f64/wall as f64}));
            }
        }
    }
    (subset, ledger)
}
