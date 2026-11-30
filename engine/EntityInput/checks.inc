fn vals<'a>(s: &'a Sample, e: &ei::Entity) -> &'a [i32] {
    &s.values[e.value_offset as usize..(e.value_offset + e.value_count) as usize]
}
fn row(s: &Sample, z: Zone, pos: i32) -> &ei::Entity {
    s.entities
        .iter()
        .find(|e| e.zone == z as i32 && e.position == pos)
        .unwrap()
}
fn contrasts(panel: &[Pair], a: &Assets) -> Value {
    let p = panel
        .iter()
        .find(|p| {
            p.o.combat
                .as_ref()
                .is_some_and(|b| b.hand.iter().any(|c| c.kind == "BodySlam"))
        })
        .unwrap();
    let v = p.f.view();
    let mut enc = Encoder::default();
    let mut b = v.combat.unwrap().clone();
    let snapshot = |b: &spire_engine::public::Board| {
        Encoder::default()
            .encode(
                View {
                    combat: Some(b),
                    ..v
                },
                a,
            )
            .clone()
    };
    let original = snapshot(&b);
    b.block = 12;
    let low = snapshot(&b);
    b.block = 13;
    let high = snapshot(&b);
    let mut old = p.o.clone();
    old.combat.as_mut().unwrap().block = 12;
    let fs = split::state(&old);
    old.combat.as_mut().unwrap().block = 13;
    assert_eq!(fs, split::state(&old));
    assert_eq!(vals(&low, row(&low, Zone::Hand, 0))[13], 12);
    assert_eq!(vals(&high, row(&high, Zone::Hand, 0))[13], 13);
    let mut e = b.enemies[0].clone();
    e.powers = vec![("Strength".into(), 3)];
    b.enemies = vec![e.clone(), e];
    b.enemies[1].powers = vec![("Weak".into(), 2)];
    let first = snapshot(&b);
    let (x, y) = b.enemies.split_at_mut(1);
    std::mem::swap(&mut x[0].powers, &mut y[0].powers);
    let second = snapshot(&b);
    assert_ne!(first, second);
    let power_parent = |s: &Sample| {
        s.entities
            .iter()
            .find(|e| {
                e.zone == Zone::EnemyPower as i32
                    && ei::atom_text(e.identity, a, &s.text) == Some("Strength")
            })
            .unwrap()
            .parent
    };
    assert_eq!(first.entities[power_parent(&first) as usize].position, 0);
    assert_eq!(second.entities[power_parent(&second) as usize].position, 1);
    b.hand[1] = b.hand[0].clone();
    b.hand[1].level += 1;
    b.hand[1].cost = 0;
    b.hand[1].enchantments.push(("Nimble".into(), 2));
    b.hand[1].variables.push(("ClawBuff".into(), 7));
    let menu = [
        RunAction::PlayCard {
            hand_idx: 0,
            target: Some(0),
        },
        RunAction::PlayCard {
            hand_idx: 1,
            target: Some(1),
        },
    ];
    let s = enc.encode(
        View {
            combat: Some(&b),
            menu: &menu,
            targets: &[None, None],
            masked: None,
            ..v
        },
        a,
    );
    let (aa, ab) = (&s.actions[0], &s.actions[1]);
    assert_ne!(aa.source, ab.source);
    assert_ne!(aa.target, ab.target);
    assert_eq!(
        s.entities[aa.source as usize].identity,
        s.entities[ab.source as usize].identity
    );
    assert_ne!(
        vals(s, &s.entities[aa.source as usize])[2],
        vals(s, &s.entities[ab.source as usize])[2]
    );
    for (k, num) in [(Kind::Enchant, 2), (Kind::Variable, 7)] {
        assert!(s
            .entities
            .iter()
            .any(|e| e.parent == ab.source && e.kind == k as i32 && vals(s, e) == [num]));
    }
    let c = b.hand[0].clone();
    b.top = vec![c.clone()];
    let top = snapshot(&b);
    b.top[0] = b.hand[2].clone();
    assert_ne!(
        row(&top, Zone::Top, 0).identity,
        row(&snapshot(&b), Zone::Top, 0).identity
    );
    let empty = View {
        menu: &[],
        targets: &[],
        masked: None,
        ..v
    };
    b.hand.remove(0);
    b.discard.push(c.clone());
    let moved = enc
        .encode(
            View {
                combat: Some(&b),
                ..empty
            },
            a,
        )
        .clone();
    b.exhaust.push(b.discard.pop().unwrap());
    let exhausted = enc.encode(
        View {
            combat: Some(&b),
            ..empty
        },
        a,
    );
    assert_ne!(moved, *exhausted);
    assert_eq!(
        row(exhausted, Zone::Exhaust, (b.exhaust.len() - 1) as i32).identity,
        row(&original, Zone::Hand, 0).identity
    );
    let mut r = v.run.clone();
    r.card_reward = vec![("Headbutt".into(), false)];
    let menu = [RunAction::PickCardReward { idx: Some(0) }];
    let offer = |r: &spire_engine::public::RunFacts| {
        Encoder::default()
            .encode(
                View {
                    combat: None,
                    run: r,
                    menu: &menu,
                    targets: &[None],
                    ..v
                },
                a,
            )
            .clone()
    };
    let before = offer(&r);
    r.card_reward[0] = ("ShrugItOff".into(), true);
    let after = offer(&r);
    for (sample, name, op) in [
        (&before, "Headbutt", "pin_top"),
        (&after, "ShrugItOff", "Draw"),
        (&original, "BodySlam", "preview"),
    ] {
        let item = sample
            .entities
            .iter()
            .find(|e| {
                e.kind == Kind::Card as i32
                    && ei::atom_text(e.identity, a, &sample.text) == Some(name)
            })
            .unwrap();
        assert!(a.common.records
            [item.rule_offset as usize..(item.rule_offset + item.rule_count) as usize]
            .iter()
            .any(|x| a.mechanism_symbols[x[0] as usize] == op));
    }
    assert_ne!(before, after);
    use spire_engine::public::Choice;
    b.choice = Some(Choice {
        kind: "PutBack".into(),
        min: 1,
        max: 2,
        skip: false,
        picked: vec![1],
        options: vec![
            (
                c.kind.clone(),
                false,
                Some(c.clone()),
                Some("Discard".into()),
            ),
            (c.kind.clone(), true, Some(c), Some("Discard".into())),
        ],
    });
    let menu = [
        RunAction::CombatResolveChoice { option: Some(0) },
        RunAction::CombatResolveChoice { option: None },
    ];
    let multi = enc.encode(
        View {
            combat: Some(&b),
            menu: &menu,
            targets: &[None, None],
            ..v
        },
        a,
    );
    assert_eq!(vals(multi, row(multi, Zone::Choice, 0)), [1, 2, 0]);
    assert_eq!(vals(multi, row(multi, Zone::ChoiceOption, 1))[3], 1);
    assert_eq!(multi.entities[multi.actions[0].source as usize].position, 0);
    let mut combat_env = p.env.clone();
    spire_engine::rep2_witness::combat_multi(&mut combat_env);
    let mut driver = Driver::from_environment(combat_env);
    let opened = driver.observe();
    let pick = opened
        .view()
        .menu
        .iter()
        .position(|a| *a == RunAction::CombatResolveChoice { option: Some(1) })
        .unwrap();
    let pending = driver.step(&opened, pick).unwrap();
    let mut restored = driver.clone();
    let resumed = restored.observe();
    let offered = enc.encode(pending.view(), a).clone();
    assert_eq!(offered, *enc.encode(resumed.view(), a));
    let opt = row(&offered, Zone::ChoiceOption, 1);
    let source = vals(&offered, opt)[2];
    assert_eq!(offered.entities[source as usize].position, 1);
    assert!(!pending
        .view()
        .menu
        .contains(&RunAction::CombatResolveChoice { option: Some(1) }));
    let confirm = resumed
        .view()
        .menu
        .iter()
        .position(|a| *a == RunAction::CombatResolveChoice { option: None })
        .unwrap();
    let end = restored.step(&resumed, confirm).unwrap();
    assert!(end.view().combat.unwrap().choice.is_none());
    for (order, rng) in [(true, false), (false, true), (true, true)] {
        let mut env = p.env.clone();
        spire_engine::rep2_witness::hidden(&mut env, order, rng);
        let mut d = Driver::from_environment(env);
        let f = d.observe();
        assert_eq!(original, *enc.encode(f.view(), a));
    }
    json!([
        "same FW5 block bucket with different exact block and Body Slam",
        "enemy power owner permutation",
        "same-name hand slots, upgrade/cost/enchant/variable, distinct enemy targets",
        "changed card reward and rule links",
        "known top",
        "hand/discard/exhaust",
        "pending choice, ordered picked set and confirm",
        "native multi-pick pause/restore/finalize with bound hand source",
        "hidden draw order only",
        "future RNG only",
        "hidden draw + RNG"
    ])
}
fn selectors(a: &Assets) -> Value {
    let mut enc = Encoder::default();
    let mut shop = Driver::from_environment(spire_engine::rep2_witness::fixture(84400461, "shop"));
    let stock = shop.observe();
    let sample = enc.encode(stock.view(), a);
    let offer = sample
        .actions
        .iter()
        .position(|a| a.kind == Verb::ShopBuyCard as i32)
        .unwrap();
    let item = sample.entities[sample.actions[offer].source as usize];
    assert_eq!(item.kind, Kind::Card as i32);
    assert_eq!(
        vals(sample, &sample.entities[item.parent as usize]),
        [10, 1, 1]
    );
    let bought = shop.step(&stock, offer).unwrap();
    let sample = enc.encode(bought.view(), a);
    assert!(!sample
        .actions
        .iter()
        .any(|a| a.kind == Verb::ShopBuyCard as i32));
    let product = sample
        .entities
        .iter()
        .find(|e| e.kind == Kind::Product as i32 && e.zone == Zone::ShopCard as i32)
        .unwrap();
    assert_eq!(vals(sample, product)[2], 0);
    let mut d = Driver::from_environment(spire_engine::rep2_witness::fixture(84400461, "rest"));
    let parent = d.observe();
    let smith=parent.view().menu.iter().position(|x|matches!(x,RunAction::RestOption{idx} if parent.view().run.rest_options[*idx].starts_with("Smith"))).unwrap();
    let pending = d.step(&parent, smith).unwrap();
    assert!(matches!(
        d.step(&parent, smith),
        Err(spire_engine::environment::Outcome::Illegal)
    ));
    let cancel = pending
        .view()
        .menu
        .iter()
        .position(|x| *x == RunAction::ConfirmDeckSelection)
        .unwrap();
    let again = d.step(&pending, cancel).unwrap();
    let reopen = d.step(&again, smith).unwrap();
    let sample = enc.encode(reopen.view(), a);
    assert_eq!(sample.actions.len() + 1, reopen.view().menu.len());
    assert_eq!(reopen.view().masked, Some(cancel));
    assert!(sample
        .actions
        .iter()
        .all(|x| x.native_menu_index != cancel as i32));
    let mut d = Driver::from_environment(spire_engine::rep2_witness::fixture(84400462, "multi"));
    let f = d.observe();
    let pick = f
        .view()
        .menu
        .iter()
        .position(|x| matches!(x, RunAction::UpgradeDeckCard { idx: 1 }))
        .unwrap();
    let chosen = f.view().targets[pick].unwrap();
    let next = d.step(&f, pick).unwrap();
    assert_eq!(next.view().run.deck_selected, vec![chosen]);
    let s = enc.encode(next.view(), a);
    for x in &s.actions {
        if x.kind == Verb::UpgradeDeckCard as i32 {
            assert_ne!(s.entities[x.target as usize].position, chosen as i32);
        }
    }
    let mut d = Driver::from_environment(spire_engine::rep2_witness::fixture(84400462, "swap"));
    let f = d.observe();
    let s = enc.encode(f.view(), a);
    let x = s.actions.iter().find(|x| x.arg0 == 1).unwrap();
    assert_eq!(vals(s, &s.entities[x.target as usize]), [3]);
    json!([
        "FW4A Smith open/cancel/reopen masks certified cancel",
        "stale frame rejected",
        "multi-upgrade retained prior pick and rebased remaining menu",
        "potion compact index 1 targets physical slot 3",
        "shop card binds offered instance, price and sale; native purchase changes availability"
    ])
}
fn batch_check(panel: &[Pair], a: &Assets) -> Value {
    let mut enc = Encoder::default();
    let mut batch = Batch::default();
    let mut menus = 0;
    let mut counts = BTreeMap::new();
    for p in panel {
        let s = enc.encode(p.f.view(), a);
        let legacy = Encoder::default().encode(native(p), a).clone();
        assert_eq!(*s, legacy);
        let r = batch.push(s);
        let d = &batch.data;
        assert_eq!(s.entities, d.entities[r.entities.slice()]);
        assert_eq!(s.values, d.values[r.values.slice()]);
        assert_eq!(s.actions, d.actions[r.actions.slice()]);
        assert_eq!(s.text, d.text[r.text.slice()]);
        let view = batch.sample(batch.samples.len() - 1).unwrap();
        for (i, item) in view.entities.iter().enumerate() {
            assert!(item.parent == MISSING || (item.parent >= 0 && (item.parent as usize) < i));
            assert!(
                item.identity == MISSING || ei::atom_text(item.identity, a, view.text).is_some()
            );
            assert!(
                item.rule_count == 0
                    || (item.rule_offset >= 0
                        && (item.rule_offset + item.rule_count) as usize <= a.common.records.len())
            );
            let values = view.values_of(item);
            if item.kind == Kind::MapNode as i32 {
                assert!(values[2..]
                    .iter()
                    .all(|j| *j >= 0 && (*j as usize) < p.f.view().map.len()));
            }
            if item.kind == Kind::Card as i32 {
                assert_eq!(values.len(), 15);
            }
        }
        for (actor, x) in s.actions.iter().enumerate() {
            for pos in [x.source, x.target] {
                if pos != MISSING {
                    assert_eq!(
                        d.entities[r.entities.global(pos).unwrap()],
                        s.entities[pos as usize]
                    );
                }
            }
            assert_eq!(Some(x.native_menu_index as usize), p.f.native_index(actor));
            let native = p.f.view().menu[x.native_menu_index as usize];
            match native {
                RunAction::PlayCard { hand_idx, target } => {
                    assert_eq!(s.entities[x.source as usize].position, hand_idx as i32);
                    assert_eq!(
                        target.map(|_| s.entities[x.target as usize].position),
                        target.map(|j| j as i32)
                    );
                }
                RunAction::SmithCard { .. }
                | RunAction::TransformDeckCard { .. }
                | RunAction::UpgradeDeckCard { .. }
                | RunAction::RemoveDeckCard { .. }
                | RunAction::EnchantDeckCard { .. }
                | RunAction::ShopRemoveCard { .. } => {
                    assert_eq!(
                        s.entities[x.target as usize].position,
                        p.f.view().targets[x.native_menu_index as usize].unwrap() as i32
                    );
                }
                _ => {}
            }
        }
        menus += s.actions.len();
        *counts.entry(p.o.run.phase.clone()).or_insert(0) += 1;
    }
    json!({"states":panel.len(),"actions":menus,"phases":counts,"all_arrays_and_references_equal":true})
}
