pub fn public_values_and_hidden_order() {
    use std::{collections::HashMap, fs, path::PathBuf};
    use sts2_content::cards::{live::live_attack, preview::calculated_block, v0111::card_pod_for};
    let out = PathBuf::from(std::env::args().nth(2).unwrap());
    let prev: serde_json::Value = serde_json::from_slice(
        &fs::read(out.with_file_name("m1-rep-0").join("static.json")).unwrap(),
    )
    .unwrap();
    let slots: HashMap<_, _> = prev["cards"]
        .as_object()
        .unwrap()
        .keys()
        .enumerate()
        .map(|(i, k)| (k.clone(), i as u32))
        .collect();
    let cache = crate::online::CommonTable::load(
        &fs::read(out.join("common.json")).unwrap(),
        prev["source"].as_str().unwrap(),
        &slots,
    );
    let (mut s, target) = fresh_state_with_enemy(100);
    for (i, (id, up)) in [
        (CardId::BodySlam, false),
        (CardId::PerfectedStrike, false),
        (CardId::PerfectedStrike, true),
        (CardId::Stack, true),
        (CardId::StrikeIronclad, false),
        (CardId::DefendIronclad, false),
        (CardId::StrikeIronclad, false),
        (CardId::StrikeIronclad, false),
        (CardId::StrikeIronclad, false),
    ]
    .into_iter()
    .enumerate()
    {
        let mut c = card_pod_for(id, up, s.game_version).unwrap();
        c.uid = CardUid::new(i as u32 + 1).unwrap();
        s.cards.push(c);
        match i {
            0..=3 => s.player.hand.push(c.uid),
            4..=6 => s.player.draw.push(c.uid),
            7 => s.player.discard.push(c.uid),
            _ => s.player.exhaust.push(c.uid),
        }
    }
    let top = s.player.draw[0];
    sts2_core::cards::pin_top(&mut s.player, top);
    for block in [0, 17] {
        s.player.block = block;
        let before = spire_engine::rep1_fixture_board(&s);
        let a = crate::online::encode(Some(&before), &slots, &cache);
        assert_eq!(a.hand[0][3], block);
        for (i, uid) in s.player.hand.iter().enumerate().take(3) {
            let attack = live_attack(&s, *uid, target).unwrap();
            assert_eq!(a.hand[i][3], attack.base);
        }
        assert_eq!((a.hand[1][3], a.hand[2][3]), (18, 24));
        assert_eq!(Some(a.hand[3][4]), calculated_block(&s, &s.cards[3], None));
        assert_eq!(a.hand[3][4], s.cards[3].base_block + 1);
        s.player.draw.swap(1, 2);
        s.rng = sts2_core::dotnet_rng::Rng::new(731_i32);
        let after = spire_engine::rep1_fixture_board(&s);
        assert_eq!(before, after);
        assert_eq!(a, crate::online::encode(Some(&after), &slots, &cache));
    }
    // Same-ID hand instances keep different upgrade operands; distinct choice indices stay addressable.
    let mut b = spire_engine::rep1_fixture_board(&s);
    let source = b.hand[1].clone();
    b.choice = Some(spire_engine::public::Choice {
        kind: "PutBack".into(),
        options: vec![
            (
                source.kind.clone(),
                false,
                Some(source),
                Some("Discard".into()),
            ),
            (
                b.hand[2].kind.clone(),
                true,
                Some(b.hand[2].clone()),
                Some("Discard".into()),
            ),
        ],
        min: 1,
        max: 1,
        skip: false,
        picked: vec![],
    });
    let extended = crate::online::encode(Some(&b), &slots, &cache);
    assert_eq!((extended.choices[0][2], extended.choices[1][2]), (0, 1));
    assert_eq!(
        extended.action_span(Some((11, 1)), &[], &slots, &cache),
        extended.action_span(Some((2, 2)), &[], &slots, &cache)
    );
    // Changing zone membership, unlike hidden order, must change the operand.
    s.player.exhaust.clear();
    let reduced =
        crate::online::encode(Some(&spire_engine::rep1_fixture_board(&s)), &slots, &cache);
    assert_eq!((reduced.hand[1][3], reduced.hand[2][3]), (16, 21));
}
pub fn common_resources_both_forms() {
    use sts2_content::cards::v0111::card_pod_for;
    for up in [false, true] {
        for id in [CardId::Bloodletting, CardId::Impervious, CardId::ShrugItOff] {
            let (mut s, _) = fresh_state_with_enemy(100);
            push_draw_card(
                &mut s,
                CardId::StrikeIronclad,
                CardType::Attack,
                TargetType::Enemy,
            );
            let uid = push_play_card(&mut s, id, 0, 0);
            let mut card = card_pod_for(id, up, s.game_version).unwrap();
            card.uid = uid;
            s.cards[uid.0.get() as usize - 1] = card;
            s.player.energy = 0;
            dispatch(&mut s, id, None);
            match id {
                CardId::Bloodletting => assert_eq!(
                    (s.player.current_hp, s.player.energy),
                    (77, if up { 3 } else { 2 })
                ),
                CardId::Impervious => {
                    assert_eq!(s.player.block, if up { 40 } else { 30 });
                    assert!(sts2_core::card_effects::card_exhausts_inst(&card));
                }
                _ => assert_eq!(
                    (s.player.block, s.player.hand.len()),
                    (if up { 11 } else { 8 }, 1)
                ),
            }
        }
    }
}
pub fn skill_disposal_and_corruption() {
    for (id, corruption, cost, exhausts) in [
        (CardId::Impervious, false, 2, true),
        (CardId::DefendIronclad, false, 1, false),
        (CardId::DefendIronclad, true, 0, true),
    ] {
        let (mut s, _) = fresh_state_with_enemy(100);
        s.phase = CombatPhase::PlayerPlayPhase;
        s.player.energy = 3;
        if corruption {
            let uid = PowerUid::new(88).unwrap();
            s.powers.push(Power {
                id: uid.0,
                kind: PowerKind::Corruption,
                amount: 1,
                counter: 0,
                applier: None,
                skip_next_tick: false,
            });
            s.player.powers.push(uid);
        }
        let mut card = sts2_content::cards::v0111::card_pod_for(id, false, s.game_version).unwrap();
        card.uid = CardUid::new(1).unwrap();
        s.cards.push(card);
        s.player.hand.push(card.uid);
        assert_eq!(spire_engine::rep1_fixture_board(&s).hand[0].cost, cost);
        sts2_core::combat_loop::play_card(&mut s, 0, None);
        assert_eq!(s.player.exhaust.contains(&card.uid), exhausts);
        assert_eq!(s.player.discard.contains(&card.uid), !exhausts);
    }
}
