use super::*;
use spire_engine::entity_input::View;
use sts2_core::run_manager::RunAction;
pub fn directed(a: &Assets) -> Vec<fixtures::Case> {
    let mut driver = Driver::new(84400448);
    let mut f = driver.observe();
    let doc = read_json(&Path::new(&std::env::args().nth(2).unwrap()).join("m1-rep-0/panel.json"));
    for idx in doc["prefix"].as_array().unwrap() {
        if f.view().combat.is_some() {
            break;
        }
        f = driver.step(&f, idx.as_u64().unwrap() as usize).unwrap();
    }
    let v = f.view();
    let card = |i, up| spire_engine::rep3_witness::public_test_card(driver.environment(), i, up);
    let mut encoder = Encoder::default();
    let mut cases = vec![];
    for tag in [
        "five",
        "body_hand",
        "body_exhaust",
        "no_head",
        "no_shrug",
        "no_block",
        "no_blood",
        "energy",
        "upgrade",
        "block",
        "top",
        "bag",
        "bottom",
        "listener",
        "synergy",
        "deck_synergy",
        "deck_plain",
        "stress",
    ] {
        let mut b = v.combat.unwrap().clone();
        let mut run = v.run.clone();
        b.energy = if tag == "energy" { 1 } else { 3 };
        b.block = if tag == "block" { 18 } else { 2 };
        b.powers.clear();
        b.top.clear();
        b.bottom.clear();
        b.bag.clear();
        b.exhaust.clear();
        b.discard.clear();
        b.play.clear();
        let mut ids = vec![0, 1, 2, 3, 4, 4, 4, 5, 5, 5];
        for (remove, i) in [
            ("no_head", 3),
            ("no_shrug", 2),
            ("no_block", 1),
            ("no_blood", 0),
        ] {
            if tag == remove {
                ids.retain(|&x| x != i)
            }
        }
        b.hand = ids
            .iter()
            .map(|&i| card(i, tag == "upgrade" && i == 1))
            .collect();
        match tag {
            "body_hand" => {
                b.hand.pop();
                b.hand.push(card(6, false))
            }
            "body_exhaust" => b.exhaust.push(card(6, false)),
            _ => b.discard.push(card(6, false)),
        }
        if tag == "top" {
            b.top.push(card(6, false))
        }
        if tag == "bag" {
            b.bag.push((card(6, false), 3))
        }
        if tag == "bottom" {
            b.bottom.push(card(6, false))
        }
        if tag == "synergy" || tag == "listener" || tag == "stress" {
            b.powers = vec![("FeelNoPain".into(), 3), ("DarkEmbrace".into(), 1)];
        }
        if tag == "synergy" || tag == "stress" {
            b.hand[0] = card(7, false)
        }
        if tag == "stress" {
            run.deck = (0..100).map(|i| card(i % 10, i % 2 == 0)).collect();
            b.discard = run.deck[..42].to_vec();
            b.exhaust = run.deck[..30].to_vec();
            b.bag = (0..10).map(|i| (card(i, false), 3)).collect();
            b.top = run.deck[..3].to_vec();
            b.bottom = run.deck[..2].to_vec();
            b.enemies = vec![b.enemies[0].clone(); 5];
            for e in &mut b.enemies {
                e.powers = vec![
                    ("Strength".into(), 2),
                    ("Vulnerable".into(), 2),
                    ("Weak".into(), 1),
                    ("Dexterity".into(), 2),
                ];
            }
        }
        let outside = tag.starts_with("deck_");
        let mut menu = vec![];
        if outside {
            run.phase = "CardReward".into();
            run.deck = vec![
                card(if tag == "deck_plain" { 4 } else { 8 }, false),
                card(9, false),
            ];
            run.card_reward = vec![("BurningPact".into(), false)];
            menu.push(RunAction::PickCardReward { idx: Some(0) });
            menu.push(RunAction::PickCardReward { idx: None });
        } else {
            for (i, c) in b.hand.iter().enumerate() {
                if c.cost > b.energy {
                    continue;
                }
                let enemy = ["Headbutt", "StrikeIronclad", "BodySlam"].contains(&c.kind.as_str());
                if enemy {
                    for j in 0..b.enemies.len() {
                        menu.push(RunAction::PlayCard {
                            hand_idx: i,
                            target: Some(j as u32),
                        })
                    }
                } else {
                    menu.push(RunAction::PlayCard {
                        hand_idx: i,
                        target: None,
                    })
                }
            }
            menu.push(RunAction::EndTurn);
        }
        let refs = vec![None; menu.len()];
        let s = encoder.encode(
            View {
                run: &run,
                combat: (!outside).then_some(&b),
                menu: &menu,
                targets: &refs,
                masked: None,
                ..v
            },
            a,
        );
        cases.push(fixtures::Case {
            name: tag.into(),
            group: "directed",
            eval: true,
            labels: vec![],
            sample: s.clone(),
        });
    }
    cases
}
