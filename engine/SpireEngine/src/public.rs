//! Wire projections are whitelisted. Internal arena references never leave the projection.
use serde::Serialize;
use sts2_core::run_manager::{Phase, RunManager};
use sts2_core::{
    card_by_uid,
    cards::{Card, VarKey},
    CardUid, CombatState, PowerUid,
};

#[derive(Clone, Debug, Eq, PartialEq, Ord, PartialOrd, Serialize, Hash)]
pub struct CardFact {
    pub kind: String,
    pub level: u16,
    pub card_type: String,
    pub target: String,
    pub cost: i32,
    pub base_cost: i8,
    pub cost_modifiers: Vec<(i8, u8)>,
    pub damage: i32,
    pub block: i32,
    pub replay: i32,
    pub enchantments: Vec<(String, i32)>,
    pub variables: Vec<(String, i32)>,
    pub affliction: String,
    pub keywords: String,
    pub tags: String,
}
impl CardFact {
    pub(crate) fn new(c: &Card, cost: i32) -> Self {
        Self {
            kind: format!("{:?}", c.card_id),
            level: u16::from(c.upgraded) + u16::from(c.extra_upgrades),
            card_type: format!("{:?}", c.card_type),
            target: format!("{:?}", c.target_type),
            cost,
            base_cost: c.cost.base(),
            cost_modifiers: c
                .cost
                .mods()
                .iter()
                .map(|m| (m.amount(), m.flags()))
                .collect(),
            damage: c.base_damage,
            block: c.base_block,
            replay: c.base_replay_count,
            enchantments: c
                .enchantments
                .iter()
                .map(|(k, v)| (format!("{k:?}"), v))
                .collect(),
            variables: c
                .combat_vars
                .iter()
                .filter(|(k, _)| {
                    matches!(
                        k,
                        VarKey::RampageDamage
                            | VarKey::ClawBuff
                            | VarKey::GeneticAlgorithmBlock
                            | VarKey::RitualDaggerDamage
                    )
                })
                .map(|(k, v)| (format!("{k:?}"), v))
                .collect(),
            affliction: format!("{:?}", c.affliction),
            keywords: format!("{:?}", c.keyword_override),
            tags: format!("{:?}", c.tags),
        }
    }
}
pub(crate) fn card(s: &CombatState, u: CardUid) -> CardFact {
    CardFact::new(
        card_by_uid(&s.cards, u).unwrap(),
        sts2_core::hooks::effective_card_cost(s, u),
    )
}
#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
pub struct Enemy {
    pub kind: String,
    pub hp: i32,
    pub max_hp: i32,
    pub block: i32,
    pub intent: Option<String>,
    pub visible_intents: Vec<String>,
    pub previous_intent: Option<String>,
    pub consecutive: u8,
    pub attack: Option<(i32, u8)>,
    pub powers: Vec<(String, i32)>,
}
#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
pub struct Choice {
    pub kind: String,
    pub options: Vec<(String, bool, Option<CardFact>, Option<String>)>,
    pub min: u8,
    pub max: u8,
    pub skip: bool,
    pub picked: Vec<u8>,
}
#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
pub struct Board {
    pub round: u32,
    pub turn: u32,
    pub stars: i8,
    pub phase: String,
    pub hp: i32,
    pub max_hp: i32,
    pub energy: i32,
    pub max_energy: i32,
    pub block: i32,
    pub gold: i32,
    pub hand: Vec<CardFact>,
    pub discard: Vec<CardFact>,
    pub exhaust: Vec<CardFact>,
    pub play: Vec<CardFact>,
    pub top: Vec<CardFact>,
    pub bag: Vec<(CardFact, usize)>,
    pub bottom: Vec<CardFact>,
    pub enemies: Vec<Enemy>,
    pub powers: Vec<(String, i32)>,
    pub relics: Vec<(String, Option<i32>)>,
    pub potions: Vec<String>,
    pub potion_slots: Vec<u8>,
    pub choice: Option<Choice>,
    pub terminal: Option<bool>,
}
pub(crate) fn board(s: &CombatState) -> Board {
    let zone = |p: &[CardUid]| p.iter().map(|u| card(s, *u)).collect::<Vec<_>>();
    let powers = |p: &[PowerUid]| {
        p.iter()
            .filter_map(|u| s.powers.get_by_id(u.0))
            .map(|p| (format!("{:?}", p.kind), p.amount))
            .collect()
    };
    let p = &s.player;
    let mut bag = std::collections::BTreeMap::new();
    for u in &p.draw {
        if !p.pinned_top.contains(u) && !p.pinned_bottom.contains(u) {
            *bag.entry(card(s, *u)).or_insert(0) += 1;
        }
    }
    Board {
        round: s.round.into(),
        turn: s.turn_number().into(),
        stars: p.stars,
        phase: format!("{:?}", s.phase),
        hp: p.current_hp,
        max_hp: p.max_hp,
        energy: p.energy,
        max_energy: p.max_energy.into(),
        block: p.block,
        gold: s.gold,
        hand: zone(&p.hand),
        discard: zone(&p.discard),
        exhaust: zone(&p.exhaust),
        play: zone(&p.play),
        top: zone(&p.pinned_top),
        bottom: zone(&p.pinned_bottom),
        bag: bag.into_iter().collect(),
        powers: powers(&s.player_power_uids()),
        relics: s
            .relics
            .iter()
            .map(|r| relic_counter(format!("{:?}", r.kind), r.counter))
            .collect(),
        potion_slots: p.potion_slot_indices.to_vec(),
        potions: p.potions.iter().map(|v| format!("{v:?}")).collect(),
        enemies: s
            .enemy_uids
            .iter()
            .filter_map(|u| {
                s.creatures
                    .iter()
                    .find(|c| c.id.get() == u.get())
                    .map(|c| Enemy {
                        kind: format!("{:?}", c.monster_id),
                        hp: c.current_hp,
                        max_hp: c.max_hp,
                        block: c.block,
                        intent: c.intent.map(|i| format!("{:?}", i.kind())),
                        visible_intents: if c.intent.is_some() {
                            c.ai.as_ref()
                                .and_then(|a| a.current_move_opt())
                                .filter(|m| m.intents.first().copied() == c.intent)
                                .map(|m| {
                                    m.intents
                                        .iter()
                                        .map(|i| format!("{:?}", i.kind()))
                                        .collect()
                                })
                                .unwrap_or_default()
                        } else {
                            vec![]
                        },
                        previous_intent: c.intent_history.last_kind.map(|v| format!("{v:?}")),
                        consecutive: c.intent_history.consecutive,
                        attack: sts2_core::combat_loop::effective_intent_damage(s, *u),
                        powers: powers(&c.powers),
                    })
            })
            .collect(),
        choice: s.pending_choice.as_ref().map(|q| Choice {
            kind: format!("{:?}", q.kind),
            options: q
                .options
                .iter()
                .map(|o| {
                    (
                        format!("{:?}", o.card_id),
                        o.upgraded,
                        o.card_uid.map(|u| card(s, u)),
                        o.source_pile.map(|p| format!("{p:?}")),
                    )
                })
                .collect(),
            min: q.min_select,
            max: q.max_select,
            skip: q.can_skip,
            picked: q.picked.to_vec(),
        }),
        terminal: s.is_over.then_some(s.player_won),
    }
}
#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
pub struct RunFacts {
    pub phase: String,
    pub floor: i32,
    pub act: u8,
    pub hp: i32,
    pub max_hp: i32,
    pub gold: i32,
    pub rest_options: Vec<String>,
    pub deck: Vec<CardFact>,
    pub relics: Vec<(String, Option<i32>)>,
    pub potions: Vec<String>,
    pub potion_slots: Vec<u8>,
    pub map: Vec<((i32, i32), String, Vec<u16>)>,
    pub route: Vec<(i32, i32)>,
    pub event: Option<String>,
    pub options: Vec<(String, String, bool, bool)>,
    pub rewards: Vec<(usize, String)>,
    pub card_reward: Vec<(String, bool)>,
    pub boss_relics: Vec<String>,
    pub deck_selected: Vec<usize>,
    pub belt_capacity: i32,
    pub shop: Option<Shop>,
    pub card_reward_enchants: Vec<Vec<(String, i32)>>,
    pub card_reward_bundles: Option<Vec<Vec<String>>>,
}
#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
pub struct Shop {
    pub cards: Vec<(Option<CardFact>, i32, bool)>,
    pub relics: Vec<(Option<String>, i32)>,
    pub potions: Vec<(Option<String>, i32)>,
    pub removal_cost: i32,
    pub removal_used: bool,
}
impl RunFacts {
    pub(crate) fn from_run(r: &RunManager) -> Self {
        use sts2_core::runstate::ScreenReward::*;
        let s = &r.run_state;
        let phase = r.phase();
        Self {
            phase: format!("{phase:?}"),
            rest_options: if phase == Phase::RestSite {
                s.rest_site_options()
                    .iter()
                    .map(|v| format!("{v:?}"))
                    .collect()
            } else {
                vec![]
            },
            floor: s.total_floor,
            act: s.act_index,
            hp: s.current_hp,
            max_hp: s.max_hp,
            gold: s.gold,
            deck: s
                .master_deck
                .iter()
                .map(|c| CardFact::new(c, c.local_cost().into()))
                .collect(),
            relics: s
                .relics
                .iter()
                .map(|k| relic_counter(format!("{k:?}"), *s.relic_counters.get(k).unwrap_or(&0)))
                .collect(),
            potion_slots: s.potion_slot_indices.clone(),
            potions: s.potions.iter().map(|p| format!("{p:?}")).collect(),
            map: s
                .current_act_map
                .iter()
                .flat_map(|m| m.points.iter())
                .map(|p| {
                    (
                        (p.coord.col, p.coord.row),
                        format!("{:?}", p.point_type),
                        p.children.clone(),
                    )
                })
                .collect(),
            route: s
                .visited_map_coords
                .iter()
                .map(|c| (c.col, c.row))
                .collect(),
            event: if phase == Phase::Event {
                s.current_event.map(|id| format!("{id:?}"))
            } else {
                None
            },
            options: if phase == Phase::Event {
                sts2_content::events::dispatch::present(s)
                    .unwrap_or_default()
                    .iter()
                    .map(|o| {
                        (
                            o.option_id.to_owned(),
                            o.description.clone(),
                            o.enabled,
                            sts2_content::events::dispatch::option_will_kill_player(s, o),
                        )
                    })
                    .collect()
            } else {
                vec![]
            },
            rewards: if phase == Phase::Rewards {
                r.reward_screen()
                    .unwrap_or_default()
                    .iter()
                    .map(|e| {
                        (
                            e.index,
                            match &e.reward {
                                Gold(v) => format!("Gold/{v}"),
                                Potion(v) => format!("Potion/{v:?}"),
                                Relic { relic, .. } => format!("Relic/{relic:?}"),
                                SpecialCard(c) => format!("Card/{:?}/{}", c.card_id, c.upgraded),
                                Card(_) => "CardPick".into(),
                                CardRemoval(n) => format!("Remove/{n}"),
                                ChestRelic(k) => format!("Chest/{k:?}"),
                            },
                        )
                    })
                    .collect()
            } else {
                vec![]
            },
            card_reward: if phase == Phase::CardReward {
                r.card_reward_options()
                    .iter()
                    .enumerate()
                    .map(|(i, c)| {
                        (
                            format!("{c:?}"),
                            r.card_reward_upgraded_flags()
                                .get(i)
                                .copied()
                                .unwrap_or(false),
                        )
                    })
                    .collect()
            } else {
                vec![]
            },
            deck_selected: r.deck_select_picked_deck_indices(),
            belt_capacity: s.max_potion_slots,
            shop: r.engine_shop().map(|v| Shop {
                cards: v
                    .cards
                    .iter()
                    .chain(&v.colorless_cards)
                    .map(|p| {
                        (
                            p.card.as_ref().map(|c| CardFact::new(c, c.local_cost())),
                            p.price,
                            p.on_sale,
                        )
                    })
                    .collect(),
                relics: v
                    .relics
                    .iter()
                    .map(|p| (p.relic_id.map(|k| format!("{k:?}")), p.price))
                    .collect(),
                potions: v
                    .potions
                    .iter()
                    .map(|p| (p.potion_kind.map(|k| format!("{k:?}")), p.price))
                    .collect(),
                removal_cost: v.removal_cost,
                removal_used: v.removal_used,
            }),
            card_reward_enchants: if phase == Phase::CardReward {
                r.card_reward_enchantments()
                    .iter()
                    .map(|e| e.iter().map(|(k, v)| (format!("{k:?}"), v)).collect())
                    .collect()
            } else {
                vec![]
            },
            card_reward_bundles: if phase == Phase::CardReward {
                r.card_reward_bundles().map(|b| {
                    b.iter()
                        .map(|row| row.iter().map(|k| format!("{k:?}")).collect())
                        .collect()
                })
            } else {
                None
            },
            boss_relics: if phase == Phase::BossRelic {
                r.boss_relic_options()
                    .iter()
                    .map(|k| format!("{k:?}"))
                    .collect()
            } else {
                vec![]
            },
        }
    }
}

fn relic_counter(kind: String, counter: i32) -> (String, Option<i32>) {
    let visible = matches!(
        kind.as_str(),
        "PenNib" | "InkBottle" | "HappyFlower" | "IncenseBurner" | "Nunchaku"
    );
    (kind, visible.then_some(counter))
}
