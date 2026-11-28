use sts2_core::run_manager::{RunAction, RunManager};
use sts2_core::{card_by_uid, CombatState};
pub type Row = [f32; 10];

// All inputs come from visible card text, effective costs, enemy intent and the bound menu.
pub fn observe(rm: &RunManager, menu: &[RunAction]) -> Vec<Row> {
    let rs = &rm.run_state;
    let combat = rm
        .combat
        .as_ref()
        .filter(|_| rm.phase() == sts2_core::run_manager::Phase::Combat);
    // Read the game's visible lethal warning. Keep the warned option in the legal menu.
    let event_options = if menu
        .iter()
        .any(|a| matches!(a, RunAction::EventChoice { .. }))
    {
        sts2_content::events::dispatch::present(rs)
    } else {
        None
    };
    let incoming: i32 = combat.map_or(0, |s| {
        s.enemy_uids
            .iter()
            .filter_map(|id| sts2_core::combat_loop::effective_intent_damage(s, *id))
            .map(|(amount, hits)| amount * i32::from(hits))
            .sum()
    });
    menu.iter()
        .map(|action| {
            let mut r = [0.; 10];
            r[0] = 1.;
            match (*action, combat) {
                (RunAction::PlayCard { hand_idx, target }, Some(s)) => {
                    let uid = s.player.hand[hand_idx];
                    let card = card_by_uid(&s.cards, uid).unwrap();
                    let damage = card.base_damage.max(0);
                    let block = card.base_block.min((incoming - s.player.block).max(0));
                    r[1] = damage as f32;
                    r[2] = block as f32;
                    r[3] = sts2_core::hooks::effective_card_cost(s, uid).max(0) as f32;
                    r[4] = target
                        .and_then(|i| s.enemy_uids.get(i as usize))
                        .and_then(|uid| s.creatures.iter().find(|c| c.id.get() == uid.get()))
                        .map_or(0., |c| {
                            if c.current_hp + c.block <= damage {
                                18.
                            } else {
                                4. / (1. + c.current_hp as f32 / 10.)
                            }
                        });
                    r[5] = if damage + card.base_block == 0 {
                        3.
                    } else {
                        0.
                    };
                    r[6] = hand_idx as f32 + 1.;
                    r[7] = s.player.energy as f32;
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
                    r[0] = if s.player.current_hp < 30 { 16. } else { -9. }
                }
                (
                    RunAction::ShopBuyRelic { .. }
                    | RunAction::TakeReward { .. }
                    | RunAction::PickRelicReward,
                    _,
                ) => r[0] = 8.,
                (RunAction::PickCardReward { idx: Some(i) }, _) => {
                    let name = format!("{:?}", rm.card_reward_options().get(i));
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
                    } else if rs.master_deck.len() < 16 {
                        4.
                    } else {
                        -2.
                    };
                }
                (RunAction::EventChoice { idx }, _) => {
                    let lethal = event_options
                        .as_ref()
                        .and_then(|opts| opts.get(idx))
                        .is_some_and(|opt| {
                            sts2_content::events::dispatch::option_will_kill_player(rs, opt)
                        });
                    r[0] = if lethal { -100. } else { 1. };
                }
                (RunAction::RestOption { idx }, _) => {
                    r[0] = if idx == usize::from(rs.current_hp * 4 > rs.max_hp * 3) {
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

// Fixed, project-authored ReLU network. Weights specify a workload, with no training claim.
fn forward(x: &Row) -> f32 {
    const W: [[f32; 5]; 4] = [
        [1., 1., 1.35, -0.5, 1.],
        [0., 0.4, 0., -0.7, 0.],
        [0., 0., 1., -1., 0.],
        [0., 0., 0., 0., 1.],
    ];
    W.iter()
        .zip([1., 0.18, 0.16, 0.2])
        .map(|(w, v)| v * w.iter().zip(x).map(|(a, b)| a * b).sum::<f32>().max(0.))
        .sum::<f32>()
        + x[5]
        + x[0].min(0.)
}

pub fn choose(mode: &str, rows: &[Row], seq: usize) -> (usize, usize, usize) {
    if mode == "A" {
        return (
            (seq.wrapping_mul(2654435761) ^ (seq >> 2)) % rows.len(),
            0,
            0,
        );
    }
    let mut scores: Vec<_> = rows
        .iter()
        .map(|x| {
            if mode == "C" {
                forward(x)
            } else {
                x[0] + x[1] + 1.35 * x[2] + x[4] + x[5] - 0.5 * x[3]
            }
        })
        .collect();
    let mut pairs = 0;
    if mode == "C" {
        let first = scores.clone();
        for (i, a) in rows.iter().enumerate().filter(|(_, r)| r[6] > 0.) {
            let mut next = 0f32;
            for (j, b) in rows.iter().enumerate() {
                if b[6] > 0. && a[6] != b[6] && a[3] + b[3] <= a[7] {
                    next = next.max(first[j]);
                    pairs += 1;
                }
            }
            scores[i] += 0.35 * next;
        }
    }
    let best = (0..scores.len())
        .reduce(|i, j| if scores[j] > scores[i] { j } else { i })
        .unwrap();
    (best, if mode == "C" { rows.len() } else { 0 }, pairs)
}

pub fn public_board(s: &CombatState) -> serde_json::Value {
    let hand: Vec<_> = s
        .player
        .hand
        .iter()
        .map(|u| {
            let c = card_by_uid(&s.cards, *u).unwrap();
            (
                u.get(),
                format!("{:?}", c.card_id),
                c.upgraded,
                sts2_core::hooks::effective_card_cost(s, *u),
            )
        })
        .collect();
    let enemies: Vec<_> = s
        .enemy_uids
        .iter()
        .filter_map(|u| s.creatures.iter().find(|c| c.id.get() == u.get()))
        .map(|c| {
            (
                c.id.get(),
                format!("{:?}", c.monster_id),
                c.current_hp,
                c.block,
                format!("{:?}", c.intent),
            )
        })
        .collect();
    let mut bag = std::collections::BTreeMap::new();
    for u in &s.player.draw {
        let c = card_by_uid(&s.cards, *u).unwrap();
        *bag.entry(format!("{:?}/{}", c.card_id, c.upgraded))
            .or_insert(0usize) += 1;
    }
    let powers = |ids: &[sts2_core::PowerUid]| {
        ids.iter()
            .filter_map(|id| s.powers.get_by_id(id.0))
            .map(|p| (format!("{:?}", p.kind), p.amount))
            .collect::<Vec<_>>()
    };
    let enemy_powers: Vec<_> = s
        .enemy_uids
        .iter()
        .filter_map(|u| s.creatures.iter().find(|c| c.id.get() == u.get()))
        .map(|c| powers(&c.powers))
        .collect();
    serde_json::json!([
        s.round,
        s.player.current_hp,
        s.player.energy,
        s.player.block,
        hand,
        enemies,
        s.player.draw.len(),
        s.player.discard.len(),
        s.player.max_hp,
        bag,
        format!("{:?}", s.player.discard),
        format!("{:?}", s.player.exhaust),
        format!("{:?}", s.player.pinned_top),
        format!("{:?}", s.player.pinned_bottom),
        powers(&s.player_power_uids()),
        enemy_powers,
        s.relics
            .iter()
            .map(|r| format!("{:?}", r.kind))
            .collect::<Vec<_>>(),
        format!("{:?}", s.player.potions),
        s.pending_choice.as_ref().map(|p| (
            format!("{:?}", p.kind),
            format!("{:?}", p.options),
            p.min_select,
            p.max_select,
            p.can_skip,
            format!("{:?}", p.picked)
        ))
    ])
}
