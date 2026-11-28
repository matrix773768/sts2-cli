use serde_json::{json, Value};
use sts2_core::{
    cards::{Card, CardId, CardType, TargetType},
    CardUid, CombatState, GameVersion,
};

// Constructed fixture: empty hand, no hooks or powers, three explicitly public distinct instances.
// The engine pops from the top; both cards arrive before a player may act.
fn world(order: &[u32]) -> CombatState {
    let mut s = CombatState::default();
    s.player.current_hp = 60;
    s.player.max_hp = 80;
    s.init_player_creature();
    s.spawn_enemy(sts2_core::MonsterKind::Nibbit);
    s.game_version = GameVersion::V0_113_0;
    for (i, id) in [
        CardId::StrikeIronclad,
        CardId::DefendIronclad,
        CardId::Anger,
    ]
    .into_iter()
    .enumerate()
    {
        let uid = CardUid::new(i as u32 + 1).unwrap();
        s.cards.push(Card {
            uid,
            card_id: id,
            cost: sts2_core::CardEnergyCost::new(1),
            card_type: CardType::Skill,
            target_type: TargetType::Self_,
            ..Card::pod_defaults()
        });
    }
    s.player
        .draw
        .extend(order.iter().map(|i| CardUid::new(*i).unwrap()));
    s
}
pub fn draw_two() -> Value {
    let mut edges = Vec::new();
    let mut seen = std::collections::BTreeSet::new();
    for a in 1..=3 {
        for b in 1..=3 {
            if a == b {
                continue;
            }
            let mut s = world(&[a, b, 6 - a - b]);
            assert_eq!(s.draw_into_hand(2), 2);
            let dealt: Vec<_> = s.player.hand.iter().map(|u| u.get()).collect();
            assert!(seen.insert(dealt.clone()));
            edges.push(json!({"hand":dealt,"mass":[1,6]}));
        }
    }
    assert_eq!(seen.len(), 6);
    json!({"fixture":"draw_two_distinct_without_replacement","edges":edges,"unresolved":[0,1]})
}
