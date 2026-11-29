use crate::public::{Board, RunFacts};
use sts2_core::run_manager::RunAction;
pub type Row = [f32; 10];

pub fn rows(rs: &RunFacts, combat: Option<&Board>, menu: &[RunAction]) -> Vec<Row> {
    menu.iter()
        .map(|action| {
            let mut r = [0.; 10];
            r[0] = 1.;
            match (*action, combat) {
                (RunAction::PlayCard { hand_idx, target }, Some(s)) => {
                    return crate::search_input::play_row(s, hand_idx, target.map(|v| v as usize));
                }
                (RunAction::DiscardPotion { .. } | RunAction::UsePotionOutOfCombat { .. }, _) => {
                    r[0] = -8.
                }
                (
                    RunAction::SmithCard { .. }
                    | RunAction::RemoveDeckCard { .. }
                    | RunAction::TransformDeckCard { .. }
                    | RunAction::UpgradeDeckCard { .. },
                    _,
                ) => r[0] = 5.,
                (RunAction::ConfirmDeckSelection, _) => r[0] = 0.5,
                (RunAction::EndTurn, _) => r[0] = -5.,
                (RunAction::DrinkPotion { .. }, Some(s)) => {
                    r[0] = if s.hp < 30 { 16. } else { -9. }
                }
                (
                    RunAction::ShopBuyRelic { .. }
                    | RunAction::TakeReward { .. }
                    | RunAction::PickRelicReward,
                    _,
                ) => r[0] = 8.,
                (RunAction::PickCardReward { idx: Some(i) }, _) => {
                    let name = format!("{:?}", rs.card_reward.get(i));
                    r[0] = if [
                        "PommelStrike",
                        "ShrugItOff",
                        "Inflame",
                        "Carnage",
                        "Uppercut",
                        "BattleTrance",
                        "Whirlwind",
                    ]
                    .iter()
                    .any(|s| name.contains(s))
                    {
                        12.
                    } else if rs.deck.len() < 16 {
                        4.
                    } else {
                        -2.
                    };
                }
                (RunAction::EventChoice { idx }, _) => {
                    let lethal = rs.options.get(idx).is_some_and(|o| o.3);
                    r[0] = if lethal { -100. } else { 1. };
                }
                (RunAction::RestOption { idx }, _) => {
                    r[0] = if idx == usize::from(rs.hp * 4 > rs.max_hp * 3) {
                        9.
                    } else {
                        1.
                    }
                }
                _ => {}
            }
            r
        })
        .collect()
}
