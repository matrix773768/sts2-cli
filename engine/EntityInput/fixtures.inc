// Compiled only into the separate probe library.
pub fn hidden(env: &mut crate::environment::Environment, order: bool, rng: bool) {
    let s = env.rm.combat.as_mut().unwrap();
    if order {
        let unpinned: Vec<_> = s
            .player
            .draw
            .iter()
            .enumerate()
            .filter(|(_, u)| {
                !s.player.pinned_top.contains(u) && !s.player.pinned_bottom.contains(u)
            })
            .map(|(i, _)| i)
            .collect();
        assert!(unpinned.len() >= 2);
        let i = unpinned[0];
        let j = unpinned
            .iter()
            .copied()
            .find(|j| {
                crate::public::card(s, s.player.draw[*j])
                    != crate::public::card(s, s.player.draw[i])
            })
            .expect("distinct private order witness");
        s.player.draw.swap(i, j);
    }
    if rng {
        s.rng = sts2_core::dotnet_rng::Rng::new(73012_i32)
    }
}
pub fn fixture(seed: u32, kind: &str) -> crate::environment::Environment {
    use sts2_core::{cards::EnchantmentId, RelicId};
    let mut env = crate::environment::Environment::new(seed);
    let r = &mut env.rm;
    r.debug_clear_pending_choices();
    match kind {
        "rest" => {
            r.debug_enter_rest_site(vec![]);
        }
        "multi" => {
            r.debug_queue_deck_upgrades(2);
        }
        "boss" => {
            r.debug_open_boss_relic(vec![RelicId::PenNib, RelicId::BurningBlood]);
        }
        "grant" => {
            let g = r.run_state.master_deck[..3].to_vec();
            r.debug_queue_card_grant(g, 2, 1);
        }
        "swap" => {
            use sts2_core::potions::PotionKind::*;
            r.run_state.potions = vec![BloodPotion, FirePotion];
            r.run_state.potion_slot_indices = vec![1, 3];
            r.debug_queue_potion_swap(BloodPotion);
        }
        "enchant" => {
            r.debug_queue_deck_enchants(1, EnchantmentId::Nimble, 1, false, None);
        }
        "transform" => {
            r.debug_queue_deck_transforms(1, true);
        }
        "remove" => {
            r.debug_queue_deck_removals(1);
        }
        "shop" => {
            use sts2_core::shop::*;
            let c = r.run_state.master_deck[0];
            let mut sh = ShopInventory::empty();
            sh.removal_cost = 10;
            sh.cards.push(ShopCardEntry {
                rarity: sts2_core::card_rewards::RewardRarity::Common,
                card_type: c.card_type,
                card: Some(c),
                is_colorless: false,
                on_sale: true,
                price: 10,
            });
            r.debug_open_shop(sh);
        }
        _ => panic!("unknown fixture"),
    }
    env
}

pub fn shadow_offers(
    e: &crate::environment::Environment,
    menu: &[sts2_core::run_manager::RunAction],
    b: Option<&crate::public::Board>,
) -> crate::entity_input::frame::Offers {
    crate::entity_input::frame::offers(e, menu, b)
}

pub fn combat_multi(env: &mut crate::environment::Environment) {
    use sts2_core::{cards::PileKind, ChoiceKind, ChoiceOption, PendingChoice};
    let s = env.rm.combat.as_mut().unwrap();
    let options = s
        .player
        .hand
        .iter()
        .take(3)
        .map(|uid| {
            let c = sts2_core::card_by_uid(&s.cards, *uid).unwrap();
            ChoiceOption {
                card_id: c.card_id,
                upgraded: c.upgraded,
                card_uid: Some(*uid),
                source_pile: Some(PileKind::Hand),
            }
        })
        .collect();
    s.pending_choice = Some(PendingChoice {
        kind: ChoiceKind::DiscardFromHand,
        options,
        min_select: 1,
        max_select: 2,
        ..Default::default()
    });
}
/// The probe runs the unchanged scorer against the public frame. Bridge copies are timed separately.
pub fn scorer_observation(frame: &crate::entity_input::Frame) -> crate::environment::Observation {
    use crate::environment::{Menu, Observation};
    let v = frame.view();
    let mut run = v.run.clone();
    run.map = v.map.clone();
    Observation {
        rows: crate::encoding::rows(&run, v.combat, v.menu),
        run,
        combat: v.combat.cloned(),
        history: v.history.to_vec(),
        menu: v.menu.iter().map(|a| format!("{a:?}")).collect(),
        bindings: Menu::Run(v.menu.to_vec()),
        revision: 0,
    }
}
