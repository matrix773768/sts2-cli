#![allow(dead_code)]
mod online;
mod probes {
    include!("bench.rs");
    use super::online::{self, CommonState, CommonTable, Span};
    use spire_engine::entity_input::{
        self as ei, Assets, Batch, Driver, Encoder, Frame, Kind, Sample, Verb, View, Zone,
        M as MISSING,
    };
    use spire_engine::inference::{Lightweight, Model};
    use std::collections::BTreeMap;
    include!("rep1_action.inc");
    include!("net.inc");
    struct Pair {
        env: Environment,
        o: Observation,
        f: Frame,
    }
    fn pair(env: &Environment) -> Pair {
        let mut d = Driver::from_environment(env.clone());
        let f = d.observe();
        let o = env.observe();
        let v = f.view();
        let Menu::Run(menu) = &o.bindings else {
            unreachable!()
        };
        assert_eq!(menu, v.menu);
        assert_eq!(v.combat, o.combat.as_ref());
        assert_eq!(v.history, o.history);
        assert_eq!(v.map, &o.run.map);
        let mut old = o.run.clone();
        old.map.clear();
        assert_eq!(&old, v.run);
        assert!(v
            .targets
            .iter()
            .copied()
            .eq(menu.iter().map(|a| env.offered_deck_index(a))));
        Pair {
            env: env.clone(),
            o,
            f,
        }
    }
    fn native(p: &Pair) -> View<'_> {
        let v = p.f.view();
        let Menu::Run(menu) = &p.o.bindings else {
            unreachable!()
        };
        View {
            run: &p.o.run,
            combat: p.o.combat.as_ref(),
            map: &p.o.run.map,
            menu,
            history: &p.o.history,
            ..v
        }
    }
    fn fnv(bytes: &[u8]) -> u64 {
        bytes.iter().fold(14695981039346656037u64, |h, b| {
            (h ^ u64::from(*b)).wrapping_mul(1099511628211)
        })
    }
    fn frozen(doc: &Value) -> Vec<Pair> {
        let mut env = Environment::new(doc["seed"].as_u64().unwrap() as u32);
        let mut pv = vec![];
        for (i, expected) in doc["observations"].as_array().unwrap().iter().enumerate() {
            let p = pair(&env);
            let h = fnv(&serde_json::to_vec(&(&p.o, p.f.view().targets)).unwrap());
            assert_eq!(
                expected,
                &json!([p.o.run.phase, p.o.menu.len(), format!("{h:016x}")])
            );
            if let Some(step) = doc["prefix"].get(i) {
                env.step(&p.o, step.as_u64().unwrap() as usize).unwrap()
            }
            pv.push(p);
        }
        pv
    }
    fn extras() -> Vec<Pair> {
        let mut pv = vec![];
        for seed in [84400452, 84400456] {
            let mut env = Environment::new(seed);
            let mut fights = 0;
            for i in 0..100 {
                let p = pair(&env);
                let menu = p.f.view().menu;
                if menu.is_empty() {
                    break;
                }
                let index = menu
                    .iter()
                    .position(|a| matches!(a, RunAction::PlayCard { .. }))
                    .unwrap_or(0);
                let combat = p.o.combat.is_some();
                if combat && fights == 0 {
                    let mut fixture = env.clone();
                    spire_engine::rep1_preview_panel(&mut fixture);
                    pv.push(pair(&fixture));
                }
                let ok = env.step(&p.o, index).is_ok();
                if i < 2 || combat {
                    pv.push(p)
                }
                fights += combat as usize;
                if !ok || fights >= 4 {
                    break;
                }
            }
        }
        assert_eq!(pv.len(), 14);
        pv
    }
    include!("checks.inc");
    include!("perf.inc");
    include!("collector.inc");
    pub fn run() {
        let exp = PathBuf::from(std::env::args().nth(1).unwrap());
        let out = exp.join("m1-rep-2");
        let read = |s: &str| fs::read(exp.join(s)).unwrap();
        let doc: Value = serde_json::from_slice(&read("m1-rep-0/panel.json")).unwrap();
        let base = load(&read("m1-rep-0/static.json"));
        let common = CommonTable::load(
            &read("m1-rep-1/common.json"),
            doc["source"].as_str().unwrap(),
            &base.index,
        );
        let assets = Assets::load();
        let mut ledger = json!({});
        let mut checks = json!({});
        let frozen = frozen(&doc);
        let mut extra = extras();
        checks["contrasts"] = contrasts(&extra, &assets);
        checks["selectors"] = selectors(&assets);
        checks["rep1_extra_count"] = json!(extra.len());
        let mut pending = extra
            .iter()
            .find(|p| p.o.combat.is_some())
            .unwrap()
            .env
            .clone();
        spire_engine::rep2_witness::combat_multi(&mut pending);
        extra.push(pair(&pending));
        for k in [
            "shop",
            "rest",
            "multi",
            "swap",
            "grant",
            "boss",
            "remove",
            "enchant",
            "transform",
        ] {
            extra.push(pair(&spire_engine::rep2_witness::fixture(84400461, k)));
        }
        let traces: Value =
            serde_json::from_slice(&fs::read(std::env::args().nth(2).unwrap()).unwrap()).unwrap();
        let net = Net(fs::read(std::env::args().nth(3).unwrap())
            .unwrap()
            .chunks_exact(4)
            .map(|b| f32::from_le_bytes(b.try_into().unwrap()))
            .collect());
        let mut varied = vec![];
        for t in traces.as_array().unwrap() {
            let (v, results) = rollout(t, &net, &assets);
            varied.extend(v);
            ledger["collection"][t["seed"].to_string()] = results;
        }
        for (k, panel) in [
            ("frozen", &frozen),
            ("supplement", &extra),
            ("a10", &varied),
        ] {
            eprintln!("measuring {k} {}", panel.len());
            checks[k] = batch_check(panel, &assets);
            for combat in [false, true] {
                ledger["panels"][k][if combat { "combat" } else { "noncombat" }] =
                    benchmark(panel, combat, &assets, &base, &common);
            }
        }
        ledger["static"] = static_perf(&assets);
        fs::write(
            out.join("performance.json"),
            serde_json::to_vec_pretty(&ledger).unwrap(),
        )
        .unwrap();
        fs::write(
            out.join("verification.json"),
            serde_json::to_vec_pretty(&checks).unwrap(),
        )
        .unwrap();
    }
}
fn main() {
    probes::run()
}
