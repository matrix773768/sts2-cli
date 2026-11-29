//! A posterior owns one rule frame. Its unpinned middle is a multiset, never a witness order.
use crate::{
    environment::identity,
    public::{board, card, Board, CardFact, RunFacts},
};
use rand::{seq::SliceRandom, SeedableRng};
use std::{collections::BTreeMap, sync::Arc};
use sts2_core::{cards::CardId, legal_actions, Action, CardUid, CombatState, StepResult};

#[derive(Clone, Copy, Debug, serde::Serialize, Eq, PartialEq)]
pub struct BeforeInitialDraw {
    pub draw_count: i32,
    pub side_turn_start_already_fired: bool,
}
#[derive(Clone, Eq, PartialEq, Hash, Debug)]
pub struct SemanticKey {
    origin: u64,
    path: Vec<(usize, Vec<CardFact>)>,
    events: Vec<String>,
    contract: String,
}
#[derive(Clone)]
pub struct PublicRoot {
    state: CombatState,
    history: Vec<String>,
    context: Option<Arc<RunFacts>>,
    boundary: Option<(i32, bool)>,
    key: SemanticKey,
}
pub struct Expansion {
    pub children: Vec<(f64, PublicRoot)>,
    pub unresolved: f64,
    pub reason: Option<&'static str>,
    pub physical_steps: usize,
}
impl Expansion {
    /// Reuse a posterior after a real public observation. Ambiguous histories require
    /// further public conditioning; unexpanded mass may also match the observation.
    pub fn condition(
        self,
        observed: &Board,
        boundary: Option<BeforeInitialDraw>,
    ) -> Result<(f64, PublicRoot), &'static str> {
        if self.unresolved != 0. {
            return Err("incomplete conditional support");
        }
        let mut matches = self
            .children
            .into_iter()
            .filter(|(_, c)| c.boundary() == boundary && c.observe() == *observed);
        let node = matches.next().ok_or("observation outside support")?;
        if matches.next().is_some() {
            return Err("multiple histories match observation");
        }
        Ok(node)
    }
    fn unknown(reason: &'static str) -> Self {
        Self {
            children: vec![],
            unresolved: 1.,
            reason: Some(reason),
            physical_steps: 0,
        }
    }
}
fn middle(s: &CombatState) -> (usize, usize) {
    let p = &s.player;
    (p.pinned_top.len(), p.draw.len() - p.pinned_bottom.len())
}
fn canonical(s: &mut CombatState) {
    let (a, b) = middle(s);
    let mut items = s.player.draw[a..b].to_vec();
    items.sort_by_cached_key(|u| card(s, *u));
    s.player.draw[a..b].copy_from_slice(&items);
}
impl PublicRoot {
    fn new(mut state: CombatState, context: Option<RunFacts>) -> Self {
        // Drop the true RNG streams. Keep BeliefDraw's pins; exact prefix installation drives
        // the ordinary kernel draw path, and samples shuffle using a separate search stream.
        state.run_rng = sts2_core::run_rng_set::RunRngSet::new_for(state.game_version, 0);
        sts2_core::blindfold::belief_root(&mut state, 0);
        state.player.deferred_draw_order = false;
        canonical(&mut state);
        Self {
            state,
            history: vec![],
            context: context.map(Arc::new),
            boundary: None,
            key: SemanticKey {
                origin: identity(),
                path: vec![],
                events: vec![],
                contract: String::new(),
            },
        }
    }
    pub(crate) fn opening(s: &CombatState, context: RunFacts) -> Result<Self, &'static str> {
        // In this opening the only remaining latent pile information is the original uniform
        // shuffle conditional on the dealt hand. Seapunk has a public first move and cycle.
        use CardId::*;
        if s.round != 1
            || s.phase != sts2_core::CombatPhase::PlayerPlayPhase
            || s.enemy_uids.len() != 1
            || !s.creatures.iter().any(|c| c.monster_id.0 == "Seapunk")
            || !s.player.potions.is_empty()
            || !s.player.discard.is_empty()
            || !s.player.exhaust.is_empty()
            || !s.player.play.is_empty()
            || s.pending_choice.is_some()
            || !s.player.pinned_top.is_empty()
            || !s.player.pinned_bottom.is_empty()
            || !s.player_power_uids().is_empty()
            || !s.relics.iter().all(|r| {
                matches!(
                    format!("{:?}", r.kind).as_str(),
                    "BurningBlood" | "ScrollBoxes"
                )
            })
            || !s.player.draw.iter().chain(&s.player.hand).all(|u| {
                let c = sts2_core::card_by_uid(&s.cards, *u).unwrap();
                matches!(
                    c.card_id,
                    StrikeIronclad
                        | DefendIronclad
                        | Bash
                        | BodySlam
                        | Inflame
                        | SetupStrikeCard
                        | PommelStrike
                        | Headbutt
                ) && c.enchantments.iter().next().is_none()
                    && c.affliction.is_none()
                    && c.combat_vars.iter().next().is_none()
            })
        {
            return Err("uncertified opening distribution");
        }
        Ok(Self::new(s.clone(), Some(context)))
    }
    /// Isolated no-trigger Ironclad domain. Supports duplicate card types and upgraded instances.
    pub fn laboratory(
        hand: &[(CardId, bool)],
        bag: &[(CardId, bool)],
        discard: &[(CardId, bool)],
    ) -> Result<Self, &'static str> {
        use CardId::*;
        if hand.len() > 10
            || hand.len() + bag.len() + discard.len() > 64
            || hand.iter().chain(bag).chain(discard).any(|(k, _)| {
                !matches!(
                    k,
                    StrikeIronclad
                        | DefendIronclad
                        | Bash
                        | PommelStrike
                        | Headbutt
                        | SwordBoomerang
                        | InfernalBlade
                )
            })
        {
            return Err("outside fixture domain");
        }
        sts2_content::cards::dispatch::ensure_installed();
        let mut s = CombatState {
            game_version: sts2_core::GameVersion::V0_113_0,
            phase: sts2_core::CombatPhase::PlayerPlayPhase,
            round: 1,
            ..Default::default()
        };
        s.player.current_hp = 60;
        s.player.max_hp = 80;
        s.player.energy = 3;
        s.player.max_energy = 3;
        s.player.character = Some(sts2_core::potions::CharacterId::Ironclad);
        s.init_player_creature();
        for _ in 0..2 {
            s.spawn_enemy(sts2_core::MonsterKind::Nibbit);
        }
        for c in &mut s.creatures {
            if c.species.is_some() {
                c.current_hp = 80;
                c.max_hp = 80;
            }
        }
        let mut idx = 1;
        for (zone, cards) in [hand, bag, discard].iter().enumerate() {
            for &(id, up) in *cards {
                let mut c = sts2_content::cards::v0111::card_pod_for(id, up, s.game_version)
                    .ok_or("card catalog")?;
                c.uid = CardUid::new(idx).unwrap();
                idx += 1;
                match zone {
                    0 => s.player.hand.push(c.uid),
                    1 => s.player.draw.push(c.uid),
                    _ => s.player.discard.push(c.uid),
                }
                s.cards.push(c);
            }
        }
        Ok(Self::new(s, None))
    }
    pub fn history(&self) -> &[String] {
        &self.history
    }
    pub fn observe(&self) -> Board {
        board(&self.state)
    }
    pub fn resources(&self) -> Option<&RunFacts> {
        self.context.as_deref()
    }
    pub fn laboratory_piles(
        hand: &[(CardId, bool)],
        top: &[(CardId, bool)],
        bag: &[(CardId, bool)],
        bottom: &[(CardId, bool)],
        discard: &[(CardId, bool)],
    ) -> Result<Self, &'static str> {
        let all = [top, bag, bottom].concat();
        let mut n = Self::laboratory(hand, &all, discard)?;
        // Arena allocation follows this public construction order; it is used only to install the supplied positions.
        let ids: Vec<_> = (0..all.len())
            .map(|j| CardUid::new((hand.len() + j + 1) as u32).unwrap())
            .collect();
        n.state.player.draw.clear();
        n.state.player.draw.extend(ids.iter().copied());
        n.state
            .player
            .pinned_top
            .extend(ids[..top.len()].iter().copied());
        n.state
            .player
            .pinned_bottom
            .extend(ids[all.len() - bottom.len()..].iter().copied());
        canonical(&mut n.state);
        Ok(n)
    }
    pub fn boundary(&self) -> Option<BeforeInitialDraw> {
        self.boundary.map(
            |(draw_count, side_turn_start_already_fired)| BeforeInitialDraw {
                draw_count,
                side_turn_start_already_fired,
            },
        )
    }
    pub fn legal(&self) -> Vec<Action> {
        if self.boundary.is_some() || self.state.is_over {
            vec![]
        } else {
            legal_actions(&self.state).into_vec()
        }
    }
    pub fn resume(&self) -> Expansion {
        self.resume_limited(4096)
    }
    pub fn resume_limited(&self, limit: usize) -> Expansion {
        let Some((count, _)) = self.boundary else {
            return Expansion::unknown("not at C");
        };
        let draws = (count.max(0) as usize).min(10 - self.state.player.hand.len());
        if draws > self.state.player.draw.len() {
            return Expansion::unknown("reshuffle at C");
        }
        let (start, end) = middle(&self.state);
        let mut out = Expansion {
            children: vec![],
            unresolved: 0.,
            reason: None,
            physical_steps: 0,
        };
        self.prefixes(
            usize::MAX,
            &Action::EndTurn,
            start,
            end,
            draws.saturating_sub(start).min(end - start),
            &mut Vec::new(),
            1.,
            &mut out,
            limit,
        );
        out
    }
    pub fn semantic_key(&self, contract: &str) -> SemanticKey {
        let mut k = self.key.clone();
        k.contract = contract.into();
        k
    }
    pub fn expand_many(&self, indices: &[usize]) -> Vec<Expansion> {
        let m = self.legal();
        indices.iter().map(|&i| self.edge(i, &m)).collect()
    }
    pub fn expand(&self, i: usize) -> Expansion {
        self.edge(i, &self.legal())
    }
    fn edge(&self, i: usize, menu: &[Action]) -> Expansion {
        use CardId::*;
        let Some(action) = menu.get(i) else {
            return Expansion::unknown("illegal binding");
        };
        let s = &self.state;
        if !self.key.events.is_empty()
            && s.player
                .hand
                .iter()
                .chain(&s.player.discard)
                .chain(&s.player.draw)
                .chain(&s.player.exhaust)
                .any(|u| {
                    let c = sts2_core::card_by_uid(&s.cards, *u).unwrap();
                    !matches!(
                        c.card_id,
                        StrikeIronclad
                            | DefendIronclad
                            | Bash
                            | Headbutt
                            | PommelStrike
                            | SwordBoomerang
                            | InfernalBlade
                    )
                })
        {
            return Expansion::unknown("unclassified generated passive");
        }
        let draws = match action {
            Action::EndTurn if self.context.is_some() => 0,
            Action::ResolveChoice { .. } => 0, // Only Headbutt can create a prompt along a resolved path.
            Action::PlayCard { hand_index, .. } => {
                let c =
                    sts2_core::card_by_uid(&s.cards, s.player.hand[*hand_index as usize]).unwrap();
                if matches!(c.card_id, SwordBoomerang | InfernalBlade) {
                    let mut out = Expansion {
                        children: vec![],
                        unresolved: 0.,
                        reason: None,
                        physical_steps: 0,
                    };
                    self.event(i, action, &mut Vec::new(), 1., &mut out);
                    return out;
                }
                match c.card_id {
                    StrikeIronclad | DefendIronclad | Bash | Headbutt => 0,
                    PommelStrike => 1 + usize::from(c.upgraded),
                    _ => return Expansion::unknown("unclassified card triggers"),
                }
            }
            _ => return Expansion::unknown("unclassified conditional event"),
        };
        if draws > s.player.draw.len()
            || (draws > 0
                && (s.player.hand.len() > 8
                    || s.creatures
                        .iter()
                        .any(|e| e.species.is_some() && e.current_hp <= 20)))
        {
            return Expansion::unknown("reshuffle, hand cap or lethal draw dependency");
        }
        // Count only the portion consumed from the unknown middle. Known top and bottom stay
        // physically pinned and are consumed by the same rule transition as the true game.
        let (start, end) = middle(s);
        let take = draws.saturating_sub(start).min(end - start);
        let mut out = Expansion {
            children: vec![],
            unresolved: 0.,
            reason: None,
            physical_steps: 0,
        };
        self.prefixes(
            i,
            action,
            start,
            end,
            take,
            &mut Vec::new(),
            1.,
            &mut out,
            4096,
        );
        out
    }
    fn event(
        &self,
        i: usize,
        action: &Action,
        prefix: &mut Vec<usize>,
        mass: f64,
        out: &mut Expansion,
    ) {
        let mut n = self.clone();
        out.physical_steps += 1;
        let (step, next) = sts2_core::engine_chance::replay(prefix, || {
            sts2_core::apply(&mut n.state, action.clone())
        });
        if let Some((_, width)) = next {
            for index in 0..width {
                prefix.push(index);
                self.event(i, action, prefix, mass / width as f64, out);
                prefix.pop();
            }
        } else if matches!(step, StepResult::IllegalPlay | StepResult::InvalidTarget) {
            out.unresolved += mass;
            out.reason = Some("event binding rejected")
        } else {
            let generated = action.card_play().is_some_and(|(slot, _)| {
                let uid = self.state.player.hand[usize::from(slot)];
                sts2_core::card_by_uid(&self.state.cards, uid)
                    .unwrap()
                    .card_id
                    == CardId::InfernalBlade
            });
            let (event, visible) = if generated {
                let Some(uid) = n.state.player.hand.last() else {
                    out.reason = Some("generated card not visible");
                    out.unresolved += mass;
                    return;
                };
                let result = card(&n.state, *uid);
                (format!("generated {}", result.kind), vec![result])
            } else {
                (format!("living target ranks {prefix:?}"), vec![])
            };
            n.history.push(format!("{action:?} {event}"));
            n.key.path.push((i, visible));
            n.key.events.push(event);
            out.children.push((mass, n));
        }
    }
    fn prefixes(
        &self,
        i: usize,
        action: &Action,
        start: usize,
        end: usize,
        take: usize,
        prefix: &mut Vec<CardUid>,
        mass: f64,
        out: &mut Expansion,
        limit: usize,
    ) {
        if out.physical_steps >= limit {
            out.unresolved += mass;
            out.reason = Some("prefix budget");
            return;
        }
        if prefix.len() < take {
            let mut types = BTreeMap::<CardFact, (CardUid, usize)>::new();
            for &u in &self.state.player.draw[start..end] {
                if !prefix.contains(&u) {
                    types.entry(card(&self.state, u)).or_insert((u, 0)).1 += 1;
                }
            }
            for (_, (u, count)) in types {
                let p = mass * count as f64 / (end - start - prefix.len()) as f64;
                prefix.push(u);
                self.prefixes(i, action, start, end, take, prefix, p, out, limit);
                prefix.pop();
            }
            return;
        }
        let mut n = self.clone();
        for (j, u) in prefix.iter().enumerate() {
            let k = n.state.player.draw.iter().position(|v| v == u).unwrap();
            n.state.player.draw.swap(start + j, k);
        }
        out.physical_steps += 1;
        let step = if let Some((count, side)) = n.boundary.take() {
            sts2_core::combat_loop::engine_resume_draw(&mut n.state, count, side)
        } else {
            let (step, boundary) =
                sts2_core::combat_loop::engine_step(&mut n.state, action.clone());
            n.boundary = boundary;
            step
        };
        if matches!(step, StepResult::IllegalPlay | StepResult::InvalidTarget) {
            out.unresolved += mass;
            out.reason = Some("kernel rejected binding");
            return;
        }
        canonical(&mut n.state);
        n.history.push(if self.boundary.is_some() {
            "InitialDraw".to_owned()
        } else {
            format!("{action:?}")
        });
        n.key
            .path
            .push((i, prefix.iter().map(|u| card(&self.state, *u)).collect()));
        out.children.push((mass, n));
    }
    pub fn sample(&self, seed: u64) -> Sample {
        let mut state = self.state.clone();
        sts2_core::blindfold::belief_root(&mut state, seed);
        state.player.deferred_draw_order = false;
        canonical(&mut state);
        let (l, r) = middle(&state);
        state.player.draw[l..r].shuffle(&mut rand::rngs::StdRng::seed_from_u64(seed));
        Sample {
            state,
            history: self.history.clone(),
            context: self.context.clone(),
            boundary: self.boundary,
            seed,
        }
    }
}
#[derive(Clone)]
pub struct Sample {
    state: CombatState,
    history: Vec<String>,
    context: Option<Arc<RunFacts>>,
    boundary: Option<(i32, bool)>,
    pub seed: u64,
}
impl Sample {
    pub fn history(&self) -> &[String] {
        &self.history
    }
    pub fn observe(&self) -> Board {
        board(&self.state)
    }
    pub fn resources(&self) -> Option<&RunFacts> {
        self.context.as_deref()
    }
    pub fn boundary(&self) -> Option<BeforeInitialDraw> {
        self.boundary.map(
            |(draw_count, side_turn_start_already_fired)| BeforeInitialDraw {
                draw_count,
                side_turn_start_already_fired,
            },
        )
    }
    pub fn legal(&self) -> Vec<Action> {
        if self.boundary.is_some() || self.state.is_over {
            vec![]
        } else {
            legal_actions(&self.state).into_vec()
        }
    }
    pub fn expand(&self, i: usize) -> Result<Self, &'static str> {
        let a = self
            .legal()
            .get(i)
            .cloned()
            .ok_or("illegal sample binding")?;
        let mut n = self.clone();
        n.history.push(format!("{a:?}"));
        let (step, c) = sts2_core::combat_loop::engine_step(&mut n.state, a);
        if matches!(step, StepResult::IllegalPlay | StepResult::InvalidTarget) {
            return Err("kernel rejected sample");
        }
        n.boundary = c;
        Ok(n)
    }
    pub fn resume(&self) -> Result<Self, &'static str> {
        let (count, side) = self.boundary.ok_or("not at pre-draw C")?;
        let mut n = self.clone();
        n.history.push("InitialDraw".into());
        n.boundary = None;
        sts2_core::combat_loop::engine_resume_draw(&mut n.state, count, side);
        Ok(n)
    }
}

#[cfg(test)]
#[path = "regression.rs"]
mod regression;
