// Small independent native clock probe. The production archive is linked read-only.
use sts2_core::{CardUid, CombatPhase, CombatState, Power, PowerKind, PowerUid};
fn main() {
    for name in ["plain", "pins", "held", "full", "exhausted", "zero", "no_draw_flag", "refill"] {
        let mut s = CombatState::default();
        s.round = 3;
        s.player.max_hp = 80;
        s.player.current_hp = 80;
        s.player.max_energy = 3;
        let id = std::num::NonZeroU32::new(1).unwrap();
        s.creatures.push(sts2_core::Creature {
            id, current_hp: 50, max_hp: 50, block: 0, powers: Default::default(),
            species: None, intent: None, intent_history: Default::default(),
            monster_id: sts2_core::MonsterId("ShrinkerBeetle"), ai: None,
        });
        s.enemy_uids.push(sts2_core::CreatureUid(id));
        assert!(!sts2_core::combat_loop::combat_is_ending(&s));
        s.phase = CombatPhase::PlayerTurnStart;
        let count = match name { "exhausted" => 0, "pins" => 5, "refill" => 3, _ => 7 };
        for j in 1..=count { s.player.draw.push(CardUid::new(j).unwrap()); }
        if name == "pins" {
            s.player.pinned_top.push(CardUid::new(1).unwrap());
            s.player.pinned_bottom.push(CardUid::new(5).unwrap());
        }
        if name == "refill" {
            for j in 21..=25 { s.player.discard.push(CardUid::new(j).unwrap()); }
        }
        if name == "held" || name == "full" {
            for j in 31..=if name == "held" { 32 } else { 40 } {
                s.player.hand.push(CardUid::new(j).unwrap());
            }
        }
        if name == "zero" || name == "no_draw_flag" {
            let id = std::num::NonZeroU32::new(1).unwrap();
            let (kind,n) = if name == "zero" {(PowerKind::MindRot,5)} else {(PowerKind::NoDraw,1)};
            s.powers.push(Power::new(id,kind,n));
            s.player.powers.push(PowerUid(id));
        }
        let r = sts2_core::combat_loop::start_player_turn(&mut s);
        let hand:Vec<_> = s.player.hand.iter().map(|v|v.get()).collect();
        println!("{name} {r:?} {hand:?}");
        if name == "plain" || name == "pins" { assert_eq!(hand, vec![1,2,3,4,5]); }
        if name == "zero" || name == "exhausted" { assert!(hand.is_empty()); }
        if name == "held" { assert_eq!(hand, vec![31,32,1,2,3,4,5]); }
        if name == "full" { assert_eq!(hand.len(),10); }
        if name == "refill" { assert_eq!(hand.len(),5); }
    }
}
