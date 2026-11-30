use super::*;
use sts2_core::run_manager::RunAction;
impl<'a> Prepared<'a> {
    /// The borrow prevents joining a menu to an encoder already reused for a later frame.
    pub fn finish(mut self) -> &'a Sample {
        self.menu();
        self.enc.data()
    }
    pub fn menu(&mut self) -> &Sample {
        let e = &mut *self.enc;
        let v = self.v;
        assert_eq!(v.targets.len(), v.menu.len());
        e.data().actions.clear();
        use RunAction::*;
        use Verb as A;
        use Zone as Z;
        let belt = if v.combat.is_some() {
            Z::CombatPotion
        } else {
            Z::RunPotion
        };
        for (i, a) in v.menu.iter().enumerate() {
            if v.masked == Some(i) {
                continue;
            }
            let get = |z, j| {
                let n = e.find(z, j);
                assert_ne!(n, M, "missing {z:?}[{j}] for {a:?}");
                n
            };
            let ix = |j: usize| i32::try_from(j).unwrap();
            let opt = |j: Option<usize>| j.map_or(M, ix);
            let enemy = |t: Option<u32>| t.map_or(M, |j| get(Z::Enemy, j as usize));
            let deck = || get(Z::Deck, v.targets[i].expect("FW4A offered deck index"));
            let single = |kind, j, z| (kind, ix(j), M, get(z, j), M);
            let plain = |kind| (kind, M, M, M, M);
            let (kind, arg0, arg1, source, target) = match *a {
                Move { col } => {
                    let j = v
                        .offers
                        .map_moves
                        .iter()
                        .find(|x| x.0 == col)
                        .expect("offered map node")
                        .1;
                    (A::Move, col, M, M, get(Z::Map, j))
                }
                PlayCard { hand_idx, target } => (
                    A::PlayCard,
                    ix(hand_idx),
                    target.map_or(M, |x| x as i32),
                    get(Z::Hand, hand_idx),
                    enemy(target),
                ),
                EndTurn => plain(A::EndTurn),
                CombatResolveChoice { option } => (
                    A::CombatResolveChoice,
                    opt(option),
                    M,
                    option.map_or_else(|| get(Z::Choice, 0), |j| get(Z::ChoiceOption, j)),
                    M,
                ),
                CombatResolveChoiceTakeFirst { count } => (
                    A::CombatResolveChoiceTakeFirst,
                    count.into(),
                    M,
                    get(Z::Choice, 0),
                    M,
                ),
                DrinkPotion {
                    potion_slot,
                    target,
                } => (
                    A::DrinkPotion,
                    ix(potion_slot),
                    target.map_or(M, |x| x as i32),
                    get(belt, potion_slot),
                    enemy(target),
                ),
                PickCardReward { idx } => (
                    A::PickCardReward,
                    opt(idx),
                    M,
                    idx.map_or(M, |j| {
                        get(
                            if v.run.card_reward_bundles.is_some() {
                                Z::Bundle
                            } else {
                                Z::CardReward
                            },
                            j,
                        )
                    }),
                    M,
                ),
                PickRelicReward => (A::PickRelicReward, M, M, get(Z::OfferedRelic, 0), M),
                SkipRelic => (A::SkipRelic, M, M, e.find(Z::OfferedRelic, 0), M),
                PickBossRelic { idx } => single(A::PickBossRelic, idx, Z::BossRelic),
                LeaveShop => plain(A::LeaveShop),
                ShopBuyCard { idx } => single(A::ShopBuyCard, idx, Z::ShopCard),
                ShopBuyRelic { idx } => single(A::ShopBuyRelic, idx, Z::ShopRelic),
                ShopBuyPotion { idx } => single(A::ShopBuyPotion, idx, Z::ShopPotion),
                ShopRemoveCard { deck_idx } => {
                    (A::ShopRemoveCard, ix(deck_idx), M, get(Z::Shop, 0), deck())
                }
                RestOption { idx } => single(A::RestOption, idx, Z::Rest),
                SmithCard { idx } => (A::SmithCard, ix(idx), M, M, deck()),
                PotionSwap { discard_slot } => (
                    A::PotionSwap,
                    opt(discard_slot),
                    M,
                    get(Z::Swap, 0),
                    discard_slot.map_or(M, |j| get(Z::RunPotion, j)),
                ),
                EventChoice { idx } => single(A::EventChoice, idx, Z::EventOption),
                CollectTreasure => plain(A::CollectTreasure),
                SacrificeCardReward => plain(A::SacrificeCardReward),
                RemoveDeckCard { idx } => (A::RemoveDeckCard, ix(idx), M, M, deck()),
                UpgradeDeckCard { idx } => (A::UpgradeDeckCard, ix(idx), M, M, deck()),
                TransformDeckCard { idx } => (A::TransformDeckCard, ix(idx), M, M, deck()),
                ConfirmDeckSelection => plain(A::ConfirmDeckSelection),
                EnchantDeckCard { idx } => (A::EnchantDeckCard, ix(idx), M, M, deck()),
                GrantDeckCard { idx } => (
                    A::GrantDeckCard,
                    ix(idx),
                    M,
                    if idx == v.offers.grant.len() {
                        get(Z::Grant, 0)
                    } else {
                        get(Z::GrantCard, idx)
                    },
                    M,
                ),
                BlitzChoice { idx } => single(A::BlitzChoice, idx, Z::Blitz),
                TakeChestRelic { idx } => single(A::TakeChestRelic, idx, Z::Chest),
                UsePotionOutOfCombat { potion_slot } => {
                    single(A::UsePotionOutOfCombat, potion_slot, belt)
                }
                DiscardPotion { potion_slot } => single(A::DiscardPotion, potion_slot, belt),
                TakeReward { idx } => single(A::TakeReward, idx, Z::Reward),
                SkipReward { idx } => single(A::SkipReward, idx, Z::Reward),
                ProceedRewards => plain(A::ProceedRewards),
                Unhandled => plain(A::Unhandled),
                _ => panic!("action outside pinned schema {a:?}"),
            };
            let (mut off, mut len) = e.rules(source);
            if len == 0 {
                (off, len) = e.rules(target)
            }
            e.data().actions.push(Action {
                kind: kind as i32,
                native_menu_index: ix(i),
                arg0,
                arg1,
                source,
                target,
                rule_offset: off,
                rule_count: len,
            });
        }
        e.data()
    }
}
