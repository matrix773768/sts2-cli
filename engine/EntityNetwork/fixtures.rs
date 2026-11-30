use super::*;
use spire_engine::entity_input::View;
use spire_engine::environment::Environment;
use spire_engine::public::Board;
use sts2_core::run_manager::RunAction;
pub struct Case {
    pub name: String,
    pub group: &'static str,
    pub sample: Sample,
    pub labels: Vec<[f32; 2]>,
    pub eval: bool,
}
fn case(name: String, group: &'static str, s: &Sample) -> Case {
    Case {
        name,
        group,
        sample: s.clone(),
        labels: vec![],
        eval: false,
    }
}
pub fn cases(exp: &Path, a: &Assets) -> Vec<Case> {
    let doc = read_json(&exp.join("m1-rep-0/panel.json"));
    let mut d = Driver::new(doc["seed"].as_u64().unwrap() as u32);
    let mut f = d.observe();
    let mut enc = Encoder::default();
    let mut panel = vec![];
    let mut first = None;
    for (i, expected) in doc["observations"].as_array().unwrap().iter().enumerate() {
        let v = f.view();
        let old = d.environment().observe();
        let bytes = serde_json::to_vec(&(&old, v.targets)).unwrap();
        let sig = bytes.iter().fold(14695981039346656037u64, |h, &b| {
            (h ^ u64::from(b)).wrapping_mul(1099511628211)
        });
        assert_eq!(
            &json!([old.run.phase, old.menu.len(), format!("{sig:016x}")]),
            expected
        );
        if first.is_none() && v.combat.is_some() {
            first = Some(d.environment().clone());
        }
        panel.push(case(format!("frozen/{i}"), "frozen", enc.encode(v, a)));
        if let Some(step) = doc["prefix"].get(i) {
            f = d.step(&f, step.as_u64().unwrap() as usize).unwrap()
        }
    }
    let root = first.unwrap();
    for fixture in ["rest", "multi", "grant", "shop", "swap", "boss"] {
        let mut driver =
            Driver::from_environment(spire_engine::rep3_witness::fixture(84400461, fixture));
        panel.push(case(
            fixture.to_string(),
            "public",
            enc.encode(driver.observe().view(), a),
        ));
    }
    for ci in 0..8 {
        for pi in 0..4 {
            for variant in 0..4 {
                let mut env = root.clone();
                let (cost, react) =
                    spire_engine::rep3_witness::rep3_fixture(&mut env, ci, pi, variant);
                let mut driver = Driver::from_environment(env);
                let frame = driver.observe();
                let v = frame.view();
                let s = enc.encode(v, a);
                let mut c = case(format!("grid/{ci}/{pi}/{variant}"), "grid", s);
                c.labels = s
                    .actions
                    .iter()
                    .map(|ac| {
                        if matches!(
                            v.menu[ac.native_menu_index as usize],
                            RunAction::PlayCard { .. }
                        ) {
                            [cost as f32 / 4., react as u8 as f32]
                        } else {
                            [-99., -99.]
                        }
                    })
                    .collect();
                assert!(c.labels.iter().any(|x| x[0] > -90.));
                c.eval = matches!(
                    (ci, pi),
                    (0, 0) | (1, 1) | (2, 2) | (3, 3) | (4, 1) | (5, 0) | (6, 3) | (7, 2)
                );
                panel.push(c)
            }
        }
    }
    contrasts(&root, a, &mut panel);
    panel
}
fn contrasts(root: &Environment, a: &Assets, list: &mut Vec<Case>) {
    let mut env = root.clone();
    spire_engine::rep3_witness::rep1_preview_panel(&mut env);
    let mut driver = Driver::from_environment(env.clone());
    let frame = driver.observe();
    let v = frame.view();
    let base = v.combat.unwrap().clone();
    let mut enc = Encoder::default();
    for (name, order, rng) in [
        ("visible", false, false),
        ("hidden_draw", true, false),
        ("future_rng", false, true),
    ] {
        let mut changed = env.clone();
        if order || rng {
            spire_engine::rep3_witness::hidden(&mut changed, order, rng)
        }
        let mut d = Driver::from_environment(changed);
        let s = enc.encode(d.observe().view(), a);
        list.push(case(name.into(), "contrast", s));
    }
    let mut b = base.clone();
    b.hand[1] = b.hand[0].clone();
    b.enemies = vec![base.enemies[0].clone(); 2];
    b.enemies[0].powers = vec![("Strength".into(), 2)];
    b.enemies[1].powers = vec![("Weak".into(), 1)];
    let menu = [
        RunAction::PlayCard {
            hand_idx: 0,
            target: Some(0),
        },
        RunAction::PlayCard {
            hand_idx: 1,
            target: Some(0),
        },
        RunAction::PlayCard {
            hand_idx: 0,
            target: Some(1),
        },
    ];
    let mut push = |name: &str, board: &Board| {
        let s = enc.encode(
            View {
                combat: Some(board),
                menu: &menu,
                targets: &[None; 3],
                masked: None,
                ..v
            },
            a,
        );
        list.push(case(name.into(), "contrast", s));
    };
    push("base", &b);
    let mut c = b.clone();
    c.block += 1;
    push("block", &c);
    c.block += 4;
    push("block_plus_five", &c);
    c = b.clone();
    c.hand[1].cost += 1;
    c.hand[1].enchantments.push(("Nimble".into(), 2));
    push("instance", &c);
    c = b.clone();
    let (l, r) = c.enemies.split_at_mut(1);
    std::mem::swap(&mut l[0].powers, &mut r[0].powers);
    push("ownership", &c);
    c = b.clone();
    c.top.push(c.hand[0].clone());
    push("top", &c);
    c.discard.push(c.top.pop().unwrap());
    push("discard", &c);
    c.exhaust.push(c.discard.pop().unwrap());
    push("exhaust", &c);
    let reversed = [menu[2].clone(), menu[1].clone(), menu[0].clone()];
    let s = enc.encode(
        View {
            combat: Some(&b),
            menu: &reversed,
            targets: &[None; 3],
            masked: None,
            ..v
        },
        a,
    );
    let original = &list.iter().find(|c| c.name == "base").unwrap().sample;
    for (i, (a, b)) in s
        .actions
        .iter()
        .zip(original.actions.iter().rev())
        .enumerate()
    {
        assert_eq!(a.native_menu_index, i as i32);
        assert_eq!(
            (a.kind, a.arg0, a.arg1, a.source, a.target),
            (b.kind, b.arg0, b.arg1, b.source, b.target)
        );
    }
    list.push(case("menu_reversed".into(), "contrast", s));
    let s = enc.encode(
        View {
            combat: Some(&b),
            menu: &[],
            targets: &[],
            masked: None,
            ..v
        },
        a,
    );
    assert!(s.actions.is_empty());
    list.push(case("empty_menu".into(), "contrast", s));
    let mut missing = list
        .iter()
        .find(|c| c.name == "base")
        .unwrap()
        .sample
        .clone();
    let e = missing
        .entities
        .iter()
        .find(|e| e.zone == spire_engine::entity_input::Zone::Hand as i32)
        .unwrap();
    missing.values[e.value_offset as usize + 13] = spire_engine::entity_input::M;
    list.push(case("missing_preview".into(), "contrast", &missing));
    for (name, card) in [("reward_1", "ShrugItOff"), ("reward_2", "Headbutt")] {
        let mut r = v.run.clone();
        r.card_reward = vec![(card.into(), false)];
        let menu = [
            RunAction::PickCardReward { idx: Some(0) },
            RunAction::PickCardReward { idx: None },
        ];
        list.push(case(
            name.into(),
            "contrast",
            enc.encode(
                View {
                    run: &r,
                    combat: None,
                    menu: &menu,
                    targets: &[None; 2],
                    masked: None,
                    ..v
                },
                a,
            ),
        ));
    }
}
