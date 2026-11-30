use super::navigation::Navigation;
use crate::{
    environment::{Environment, Outcome, PhysicalKey},
    public::{self, Board, CardFact, RunFacts},
};
use std::sync::Arc;
use sts2_core::{
    map::MapPointType,
    run_manager::{Phase, RunAction},
};

pub type Map = Vec<((i32, i32), String, Vec<u16>)>;
#[derive(Default, Clone, Debug, PartialEq)]
pub struct Offers {
    pub grant: Vec<CardFact>,
    pub grant_bounds: Option<(usize, usize)>,
    pub relic: Option<(String, bool)>,
    pub swap: Option<String>,
    pub map_moves: Vec<(i32, usize)>,
    pub chest: Vec<(usize, String)>,
    pub choice_positions: Vec<Option<usize>>,
    pub deck_bounds: Option<(usize, usize)>,
    pub extra_picks: Vec<usize>,
}
pub struct Frame {
    pub(super) key: PhysicalKey,
    pub(super) run: RunFacts,
    pub(super) combat: Option<Board>,
    pub(super) map: Arc<Map>,
    pub(super) menu: Vec<RunAction>,
    pub(super) targets: Vec<Option<usize>>,
    pub(super) history: Vec<String>,
    pub(super) offers: Offers,
    pub(super) masked: Option<usize>,
}
#[derive(Clone, Copy)]
pub struct View<'a> {
    pub run: &'a RunFacts,
    pub combat: Option<&'a Board>,
    pub map: &'a Map,
    pub menu: &'a [RunAction],
    pub targets: &'a [Option<usize>],
    pub history: &'a [String],
    pub offers: &'a Offers,
    pub masked: Option<usize>,
}
impl Frame {
    pub fn view(&self) -> View<'_> {
        View {
            run: &self.run,
            combat: self.combat.as_ref(),
            map: &self.map,
            menu: &self.menu,
            targets: &self.targets,
            history: &self.history,
            offers: &self.offers,
            masked: self.masked,
        }
    }
    pub fn native_index(&self, actor: usize) -> Option<usize> {
        let index = actor.checked_add(usize::from(self.masked.is_some_and(|m| actor >= m)))?;
        (index < self.menu.len()).then_some(index)
    }
}
fn room(t: MapPointType) -> &'static str {
    use MapPointType::*;
    match t {
        Unassigned => "Unassigned",
        Unknown => "Unknown",
        Monster => "Monster",
        Elite => "Elite",
        Boss => "Boss",
        Shop => "Shop",
        RestSite => "RestSite",
        Treasure => "Treasure",
        Ancient => "Ancient",
    }
}
pub(crate) fn offers(env: &Environment, menu: &[RunAction], board: Option<&Board>) -> Offers {
    use RunAction::*;
    let r = &env.rm;
    let s = &r.run_state;
    let mut x = Offers::default();
    if let (Some(c), Some(q)) = (r.combat.as_ref(), board.and_then(|b| b.choice.as_ref())) {
        // Only positions in already ordered public zones may be translated. No middle-draw index.
        for (o, (_, _, _, zone)) in c
            .pending_choice
            .as_ref()
            .unwrap()
            .options
            .iter()
            .zip(&q.options)
        {
            let uid = o.card_uid;
            let pile: Option<&[sts2_core::CardUid]> = match zone.as_deref() {
                Some("Hand") => Some(&c.player.hand),
                Some("Discard") => Some(&c.player.discard),
                Some("Exhaust") => Some(&c.player.exhaust),
                Some("Play") => Some(&c.player.play),
                _ => None,
            };
            x.choice_positions
                .push(pile.and_then(|p| p.iter().position(|v| Some(*v) == uid)));
        }
    }
    for a in menu {
        match *a {
            GrantDeckCard { .. } if x.grant_bounds.is_none() => {
                let g = &s.pending_card_grants[0];
                x.grant_bounds = Some((g.min_pick, g.pick));
                x.grant = g
                    .options
                    .iter()
                    .map(|c| CardFact::new(c, c.local_cost()))
                    .collect();
            }
            Move { col } => {
                let m = s.current_act_map.as_ref().unwrap();
                let cur = s.current_room.and_then(|r| r.map_coord);
                let coord = cur.or_else(|| m.start.map(|i| m.point(i).coord));
                let connected = coord.and_then(|c| {
                    m.children_of(c)
                        .into_iter()
                        .find(|p| p.col() == col && m.grid.contains_key(&p.coord))
                });
                let off_path = || {
                    cur.filter(|_| s.winged_boots_uses_remaining())
                        .and_then(|c| {
                            m.points_in_row(c.row + 1)
                                .into_iter()
                                .find(|p| p.col() == col)
                        })
                };
                let idx = connected
                    .or_else(off_path)
                    .and_then(|p| m.grid.get(&p.coord).copied())
                    .or_else(|| m.boss.filter(|i| m.point(*i).col() == col))
                    .expect("offered map target");
                x.map_moves.push((col, idx.into()));
            }
            PickRelicReward => {
                let e = s.relic_rewards.last().unwrap();
                x.relic = Some((format!("{:?}", e.relic_id), e.is_wax));
            }
            PotionSwap { discard_slot: None } => {
                x.swap = s.pending_potion_swaps.first().map(|p| format!("{p:?}"))
            }
            TakeChestRelic { idx } => {
                if let Some((_, id)) = r
                    .blitz_chest()
                    .and_then(|c| c.relics.iter().find(|p| p.0 == idx))
                {
                    x.chest.push((idx, format!("{id:?}")));
                }
            }
            _ => {}
        }
    }
    let deck_options = menu
        .iter()
        .filter(|a| {
            matches!(
                a,
                SmithCard { .. }
                    | RemoveDeckCard { .. }
                    | UpgradeDeckCard { .. }
                    | EnchantDeckCard { .. }
                    | TransformDeckCard { .. }
            )
        })
        .count();
    if deck_options > 0 || menu.contains(&ConfirmDeckSelection) {
        if let Some(claws) = &s.pending_claws_selection {
            x.extra_picks = claws
                .selected
                .iter()
                .map(|i| claws.candidates[*i].0)
                .collect();
            x.deck_bounds = Some((0, claws.max_count.min(claws.candidates.len())));
        } else if let Some(choice) = &s.pending_choice {
            x.deck_bounds = Some((choice.min_select.into(), choice.max_select.into()));
        } else if deck_options > 0 {
            let available = deck_options + r.deck_select_picked().len();
            // The displayed pick-N selector groups identical consecutive transform/enchant offers.
            let requested = if s.pending_deck_removals > 0 {
                s.pending_deck_removals as usize
            } else if s.pending_deck_upgrades > 0 {
                s.pending_deck_upgrades as usize
            } else if let Some(front) = s.pending_deck_transforms.first() {
                s.pending_deck_transforms
                    .iter()
                    .take_while(|e| *e == front)
                    .count()
            } else if let Some(front) = s.pending_deck_enchants.first() {
                if front.optional {
                    1
                } else {
                    s.pending_deck_enchants
                        .iter()
                        .take_while(|e| *e == front)
                        .count()
                }
            } else {
                1
            };
            let limit = requested.min(available);
            x.deck_bounds = Some((
                if menu.contains(&ConfirmDeckSelection) {
                    0
                } else {
                    limit
                },
                limit,
            ));
        }
    }
    x
}
#[derive(Clone)]
pub struct Driver {
    env: Environment,
    nav: Navigation,
    map: Arc<Map>,
}
impl Driver {
    pub fn new(seed: u32) -> Self {
        Self::from_environment(Environment::new(seed))
    }
    pub fn from_environment(env: Environment) -> Self {
        Self {
            env,
            nav: Navigation::default(),
            map: Arc::default(),
        }
    }
    pub fn environment(&self) -> &Environment {
        &self.env
    }
    pub fn navigation_loop(&self) -> bool {
        self.nav.repeat_streak >= 4
    }
    pub fn observe(&mut self) -> Frame {
        let r = &self.env.rm;
        let points = r
            .run_state
            .current_act_map
            .iter()
            .flat_map(|m| m.points.iter());
        if !points
            .clone()
            .map(|p| ((p.coord.col, p.coord.row), room(p.point_type), &p.children))
            .eq(self.map.iter().map(|(c, k, e)| (*c, k.as_str(), e)))
        {
            self.map = Arc::new(
                points
                    .map(|p| {
                        (
                            (p.coord.col, p.coord.row),
                            room(p.point_type).to_owned(),
                            p.children.clone(),
                        )
                    })
                    .collect(),
            );
        }
        let menu = r.get_available_actions();
        let combat = r
            .combat
            .as_ref()
            .filter(|_| r.phase() == Phase::Combat)
            .map(public::board);
        let mut f = Frame {
            key: self.env.physical_key(),
            run: RunFacts::project_run(r, false),
            map: self.map.clone(),
            offers: offers(&self.env, &menu, combat.as_ref()),
            combat,
            targets: menu
                .iter()
                .map(|a| self.env.offered_deck_index(a))
                .collect(),
            menu,
            history: self.env.history().to_owned(),
            masked: None,
        };
        if self.nav.mask_cancel(&f) {
            f.masked = Some(
                f.menu
                    .iter()
                    .position(|a| *a == RunAction::ConfirmDeckSelection)
                    .expect("certified cancel"),
            );
        }
        f
    }
    pub fn step(&mut self, before: &Frame, actor_index: usize) -> Result<Frame, Outcome> {
        if before.key != self.env.physical_key() {
            return Err(Outcome::Illegal);
        }
        let index = before.native_index(actor_index).ok_or(Outcome::Illegal)?;
        let a = before.menu[index];
        self.env.apply_public_action(a, before.combat.as_ref())?;
        let mut after = self.observe();
        if before.run.phase == "RestSite" || self.nav.repeat_streak > 0 {
            self.nav
                .observe(before, a, &after, self.env.empty_rest_cancel());
            after.masked = if self.nav.mask_cancel(&after) {
                Some(
                    after
                        .menu
                        .iter()
                        .position(|x| *x == RunAction::ConfirmDeckSelection)
                        .unwrap(),
                )
            } else {
                None
            };
        }
        Ok(after)
    }
}
