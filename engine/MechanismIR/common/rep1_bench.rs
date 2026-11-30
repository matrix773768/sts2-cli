mod online;
#[allow(dead_code)]
mod baseline {
    include!("bench.rs");
    use super::online::{self, CommonState, CommonTable, Span};
    type Panel = Vec<(Observation, Vec<Option<usize>>)>;
    fn bindings(env: &Environment, o: &Observation) -> Vec<Option<usize>> {
        let Menu::Run(menu) = &o.bindings else {
            unreachable!()
        };
        menu.iter().map(|a| env.offered_deck_index(a)).collect()
    }
    fn replay(manifest: &Value) -> Panel {
        let mut env = Environment::new(manifest["seed"].as_u64().unwrap() as u32);
        let mut panel = vec![];
        for (i, expected) in manifest["observations"]
            .as_array()
            .unwrap()
            .iter()
            .enumerate()
        {
            let o = env.observe();
            let targets = bindings(&env, &o);
            let hash = serde_json::to_vec(&(&o, &targets))
                .unwrap()
                .into_iter()
                .fold(14695981039346656037u64, |h, b| {
                    (h ^ u64::from(b)).wrapping_mul(1099511628211)
                });
            assert_eq!(
                expected,
                &json!([o.run.phase, o.menu.len(), format!("{hash:016x}")])
            );
            if let Some(step) = manifest["prefix"].get(i) {
                env.step(&o, step.as_u64().unwrap() as usize).unwrap();
            }
            panel.push((o, targets));
        }
        panel
    }
    fn additional() -> Panel {
        let mut panel = vec![];
        for seed in [84400452, 84400456] {
            let mut env = Environment::new(seed);
            let mut fights = 0;
            for i in 0..100 {
                let o = env.observe();
                let Menu::Run(m) = &o.bindings else {
                    unreachable!()
                };
                if m.is_empty() || env.outcome().is_some() {
                    break;
                }
                let index = m
                    .iter()
                    .position(|a| matches!(a, RunAction::PlayCard { .. }))
                    .unwrap_or(0);
                let targets = bindings(&env, &o);
                let combat = o.combat.is_some();
                if combat && fights == 0 {
                    let mut probe = env.clone();
                    spire_engine::rep1_preview_panel(&mut probe);
                    let sample = probe.observe();
                    let indices = bindings(&probe, &sample);
                    panel.push((sample, indices));
                }
                let ok = env.step(&o, index).is_ok();
                if i < 2 || combat {
                    panel.push((o, targets));
                }
                if combat {
                    fights += 1;
                }
                if fights >= 4 || !ok {
                    break;
                }
            }
        }
        panel
    }
    fn common_action(
        o: &Observation,
        targets: &[Option<usize>],
        i: usize,
        tab: &Table,
        extra: &CommonState,
        cache: &CommonTable,
    ) -> (ActionRow, Option<Span>) {
        let row = action(o, targets, i, tab);
        let span = extra.action_span(row.source, &o.run.deck, &tab.index, cache);
        (row, span)
    }
    fn sample(panel: &Panel, tab: &Table, cache: &CommonTable, combat: bool, new: bool) -> Value {
        let mut states = vec![];
        let mut actions = vec![];
        let filtered: Vec<_> = panel
            .iter()
            .filter(|(o, _)| o.combat.is_some() == combat)
            .collect();
        for (o, t) in &filtered {
            let extra = online::encode(o.combat.as_ref(), &tab.index, cache);
            states.push(measure(|| {
                let base = black_box(state(o, tab));
                let mut bytes = base.len() * 32;
                if new {
                    bytes +=
                        black_box(online::encode(o.combat.as_ref(), &tab.index, cache)).bytes();
                }
                bytes
            }));
            for i in 0..o.menu.len() {
                actions.push(measure(|| {
                    if new {
                        std::mem::size_of_val(&black_box(common_action(
                            o, t, i, tab, &extra, cache,
                        )))
                    } else {
                        std::mem::size_of_val(&black_box(action(o, t, i, tab)))
                    }
                }));
                let (binding, span) = common_action(o, t, i, tab, &extra, cache);
                if let Some((2, j)) = binding.source {
                    let c = &o.combat.as_ref().unwrap().hand[j];
                    assert_eq!(Some(tab.get(&c.kind).unwrap()[0]), binding.static_id);
                    assert_eq!(span, Some(cache.spans[tab.index[&c.kind] as usize]));
                }
            }
        }
        let (ns, _) = timed(|| {
            for _ in 0..32 {
                for (o, t) in &filtered {
                    let base = state(o, tab);
                    if new {
                        let extra = online::encode(o.combat.as_ref(), &tab.index, cache);
                        black_box(
                            (0..o.menu.len())
                                .map(|i| common_action(o, t, i, tab, &extra, cache))
                                .collect::<Vec<_>>(),
                        );
                        black_box(extra);
                    } else {
                        black_box(
                            (0..o.menu.len())
                                .map(|i| action(o, t, i, tab))
                                .collect::<Vec<_>>(),
                        );
                    }
                    black_box(base);
                }
            }
        });
        json!({"state":stats(states),"action":stats(actions),"states_with_menu_per_s":filtered.len() as f64*32e9/ns as f64})
    }
    pub fn run() {
        let out = PathBuf::from(std::env::args().nth(2).unwrap());
        let prev = out.with_file_name("m1-rep-0");
        let manifest: Value =
            serde_json::from_slice(&fs::read(prev.join("panel.json")).unwrap()).unwrap();
        let tab = load(&fs::read(prev.join("static.json")).unwrap());
        let source = manifest["source"].as_str().unwrap();
        let (read_ns, bytes) = timed(|| fs::read(out.join("common.json")).unwrap());
        let (load_ns, cache) = timed(|| CommonTable::load(&bytes, source, &tab.index));
        let footprint = cache.records.len() * online::WIDTH * 2 + cache.spans.len() * 8;
        let mut ledger = json!({"schema":"rep/common-1","source":source,"static_json_bytes":bytes.len(),"static_read_ns":read_ns,
            "initial_parse_ns":load_ns,"records_and_card_spans_bytes":footprint,
            "rebuild":stats((0..8).map(|_|measure(||black_box(CommonTable::load(&bytes,source,&tab.index)).records.len()*online::WIDTH*2)).collect()),
            "lookup":stats((0..64).map(|_|measure(||black_box(cache.rules(cache.spans[black_box(tab.index["Bloodletting"]) as usize])).len()*online::WIDTH*2)).collect())});
        for (label, panel) in [("frozen", replay(&manifest)), ("additional", additional())] {
            let mut available = std::collections::BTreeMap::<String, usize>::new();
            for (o, _) in &panel {
                if let Some(b) = &o.combat {
                    let extra = online::encode(Some(b), &tab.index, &cache);
                    for (c, r) in b.hand.iter().zip(extra.hand) {
                        if r[3] != i32::MIN || r[4] != i32::MIN {
                            *available.entry(c.kind.clone()).or_default() += 1;
                        }
                    }
                }
            }
            ledger["available_previews"][label] = json!(available);
            for combat in [true, false] {
                let phase = if combat { "combat" } else { "noncombat" };
                let mut rounds = vec![];
                for round in 0..10 {
                    let mut pair = json!({});
                    for new in [round % 2 != 0, round % 2 == 0] {
                        pair[if new { "REP1" } else { "REP0" }] =
                            sample(&panel, &tab, &cache, combat, new);
                    }
                    if round >= 2 {
                        rounds.push(pair);
                    }
                }
                ledger["rounds"][label][phase] = json!(rounds);
            }
        }
        fs::write(
            out.join("performance.json"),
            serde_json::to_vec_pretty(&ledger).unwrap(),
        )
        .unwrap();
    }
}
fn main() {
    baseline::run()
}
