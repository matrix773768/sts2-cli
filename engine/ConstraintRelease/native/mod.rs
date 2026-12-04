use super::*;
use std::collections::{BTreeMap, BTreeSet, VecDeque};
use std::rc::Rc;

mod logic;
mod model;
mod scheduling;

use logic::{pair, Change, Hypothesis};
use model::Actor;
use scheduling::{offers, pick, static_menu, Offer, StaticPlan};

type Card = u32;
type Enemy = u32;

#[derive(Clone, Copy, Debug)]
struct Played {
    card: Card,
    target: Option<Enemy>,
}

#[derive(Clone, Copy)]
struct Move {
    index: usize,
    played: Option<Played>,
}

struct Menu {
    moves: Vec<Move>,
    hand: Vec<Card>,
    domains: BTreeMap<Card, Vec<Option<Enemy>>>,
    ready: BTreeSet<Card>,
    aux: Vec<usize>,
    end: Option<usize>,
    pending: bool,
}

impl Menu {
    fn new(state: &Driver, view: View) -> Self {
        let board = view.combat.unwrap();
        let hand = state.environment().night_hand();
        let foes = state.environment().night_enemies();
        let enemies = foes.iter().zip(&board.enemies).map(|(&id, e)| (e.hp > 0).then_some(id)).collect::<Vec<_>>();
        let mut end = None;
        let mut aux = Vec::new();
        let mut ready = BTreeSet::new();
        let moves = view.menu.iter().enumerate().filter(|(i, _)| Some(*i) != view.masked).map(|(index, action)| {
            let played = match action {
                PlayCard { hand_idx, target } => {
                    let card = hand[*hand_idx];
                    ready.insert(card);
                    Some(Played { card, target: target.and_then(|slot| foes.get(slot as usize).copied()) })
                }
                EndTurn => { end = Some(index); None }
                _ => { aux.push(index); None }
            };
            Move { index, played }
        }).collect::<Vec<_>>();
        let domains = hand.iter().zip(&board.hand).map(|(&id, card)| {
            let options: Vec<_> = moves.iter().filter_map(|m| m.played.filter(|p| p.card == id).map(|p| p.target)).collect();
            let options = if !options.is_empty() { options }
                else if matches!(card.target.as_str(), "Enemy" | "AnyEnemy") { enemies.iter().copied().filter(Option::is_some).collect() }
                else { vec![None] };
            (id, options)
        }).collect();
        Self { moves, hand, domains, ready, aux, end, pending: board.choice.is_some() }
    }

    fn find(&self, index: usize) -> Option<Move> {
        self.moves.iter().find(|m| m.index == index).copied()
    }
}

#[derive(Clone)]
struct Prefix {
    driver: Rc<Driver>,
    actions: Vec<usize>,
    played: Vec<Played>,
}

#[derive(Clone)]
struct Trial {
    id: usize,
    parent: Option<usize>,
    changes: Vec<Change>,
    hypothesis: Hypothesis,
    anchor: Prefix,
    plan: Option<StaticPlan>,
    dimension: &'static str,
}

#[derive(Clone, Copy)]
struct Limits {
    physical: usize,
    logical: usize,
    generated: usize,
    attempted: usize,
    reference: usize,
}

impl Limits {
    fn new(physical: usize) -> Self {
        assert!((4..=128).contains(&physical));
        Self { physical, logical: physical * 7, generated: physical * 4, attempted: physical,
               reference: (physical / 2).min(18) }
    }
}

const DIMENSIONS: [&str; 4] = ["use", "target", "order", "aux"];

type Counts = BTreeMap<&'static str, usize>;
fn tick(counts: &mut Counts, key: &'static str, by: usize) {
    *counts.entry(key).or_default() += by;
}

struct Search {
    root: Prefix,
    actor: Actor,
    core: BTreeSet<Card>,
    limit: Limits,
    transitions: NightStats,
    counts: Counts,
    cache: BTreeMap<Vec<usize>, SavedStep>,
    priors: BTreeMap<Vec<usize>, Vec<usize>>,
    candidates: Vec<Value>,
    routes: BTreeMap<Vec<usize>,usize>,
    first: BTreeSet<usize>,
    frontiers: Vec<Value>,
    exits: Counts,
    attempts: Vec<Value>,
    generated: Vec<Value>,
    detailed: bool,
    reference: bool,
}

struct Walker<'a, 'model> {
    assets: &'a Assets,
    features: &'a Features,
    rules: &'a Rules,
    net: &'a Policy<'model>,
}

struct Walked {
    exit: &'static str,
    proposals: Vec<Offer>,
    path: Vec<usize>,
    reorganization: Vec<Value>,
}

impl Search {
    fn mechanics(&mut self, parent: &Prefix, action: Move, local: usize, driver: Driver,
                 physical_stop: usize) -> Result<(Vec<usize>, SavedStep), &'static str> {
        if self.transitions.logical >= self.limit.logical { return Err("logical_limit"); }
        if parent.actions.is_empty() { self.first.insert(action.index); }
        let mut path = parent.actions.clone();
        path.push(action.index);
        if let Some(moved) = self.cache.get(&path) {
            self.transitions.cache_hits += 1;
            self.transitions.logical += 1;
            return Ok((path, moved.clone()));
        }
        if self.transitions.steps >= physical_stop { return Err("physical_limit"); }
        self.transitions.logical += 1;
        let moved = deterministic_step(driver, local, &mut self.transitions);
        self.cache.insert(path.clone(), moved.clone());
        Ok((path, moved))
    }

    fn prior(&mut self, prefix: &Prefix, view: View, runner: &Walker) -> Vec<usize> {
        if let Some(row) = self.priors.get(&prefix.actions) { return row.clone(); }
        let order = open_scores(view, runner.assets, runner.features, runner.rules, runner.net);
        tick(&mut self.counts, "reference_forwards", 1);
        self.priors.insert(prefix.actions.clone(), order.clone());
        order
    }

    fn record(&mut self, path: &[usize], end: Value, id: usize, reference: bool, failure: Option<&'static str>) {
        if let Some(&index) = self.routes.get(path) {
            self.transitions.repeated += 1;
            let candidate=&mut self.candidates[index];
            if failure.is_none() && candidate["constraint_exit"].is_string() {
                candidate["rank"]=json!(id);
                candidate["constraint_exit"]=Value::Null;
            }
            return;
        }
        // The same action tape from this sanitized root is exact. Equal public projections alone are insufficient.
        self.transitions.uncertain += usize::from(self.candidates.iter().any(|row| row["end"] == end));
        self.routes.insert(path.to_vec(),self.candidates.len());
        self.candidates.push(json!({"actions":path,"end":end,"rank":id,"reference":reference,"constraint_exit":failure}));
    }

    fn stat_exit(&mut self, exit: &'static str) {
        tick(&mut self.exits, exit, 1);
        if matches!(exit, "physical_limit" | "logical_limit") { self.transitions.exhausted += 1; }
    }

    fn walk(&mut self, trial: &Trial, runner: &Walker, reference: bool, recursive: bool) -> Walked {
        let mut node = trial.anchor.clone();
        let mut alternatives: Vec<Offer> = Vec::new();
        let mut previous: Option<BTreeSet<Card>> = None;
        let mut seen_cards = BTreeMap::new();
        let mut reached = node.actions.clone();
        let mut released_soft = BTreeSet::new();
        let mut reorganization = Vec::new();
        let physical_stop = if reference { self.limit.reference } else { self.limit.physical };
        let h = &trial.hypothesis;
        let exit = loop {
            if let Err(reason) = h.valid(&node.played, &node.actions, false) { break reason; }
            if self.counts.get("logic_nodes").copied().unwrap_or_default() >= self.limit.logical { break "logical_limit"; }
            tick(&mut self.counts, "logic_nodes", 1);
            let mut driver = (*node.driver).clone();
            let frame = driver.observe();
            let v = frame.view();
            let menu = Menu::new(&node.driver, v);
            let selected = if reference {
                self.prior(&node, v, runner).first().and_then(|&a| menu.find(a))
            } else {
                for &card in &menu.hand { seen_cards.entry(card).or_insert_with(|| node.clone()); }
                let (members, margins) = if let Some(plan) = &trial.plan {
                    let remaining = plan.members.iter().filter(|&&c| menu.hand.contains(&c) && !node.played.iter().any(|p| p.card == c)).copied().collect();
                    (remaining, BTreeMap::new())
                } else {
                    tick(&mut self.counts, "local_completions", 1);
                    let (mut current, margins) = self.actor.complete(&menu.hand, &menu.ready, &node.played, h, !node.actions.is_empty());
                    if node.actions.is_empty() && trial.changes.is_empty() { current = self.core.clone(); }
                    if let Some(earlier) = &previous {
                        let still_available = |c: &Card| menu.hand.contains(c) && !node.played.iter().any(|p| p.card == *c);
                        let added: Vec<_> = current.difference(earlier).filter(|c| still_available(c)).copied().collect();
                        let dropped: Vec<_> = earlier.difference(&current).filter(|c| still_available(c)).copied().collect();
                        tick(&mut self.counts, "dynamic_add",added.len());
                        tick(&mut self.counts, "dynamic_delete",dropped.len());
                        if self.detailed && (!added.is_empty() || !dropped.is_empty()) {
                            reorganization.push(json!({"prefix":&node.actions,"added":added,"deleted":dropped,
                                "before":earlier,"after":current,"ready":menu.ready,"energy":v.combat.unwrap().energy}));
                        }
                    }
                    previous = Some(current.clone());
                    (current, margins)
                };
                let default = if menu.pending || menu.end.is_none() {self.prior(&node,v,runner)} else {Vec::new()};
                let decision = pick(&self.actor, &menu, &node, h, &members, trial.plan.as_ref(), &mut released_soft,
                                    &mut self.counts, &default);
                if recursive {
                    let recent = offers(&self.actor, &menu, &node, &self.root, &seen_cards, h, &members, &margins, decision);
                    alternatives.extend(recent);
                    // Offer pools are sorted and capped per dimension before reaching the global queue.
                    alternatives.sort_by(|a, b| a.change.dimension().cmp(&b.change.dimension()).then(a.rank.total_cmp(&b.rank)));
                    let mut by_dimension = [0; 4];
                    let mut already = BTreeSet::new();
                    alternatives.retain(|offer| {
                        let bucket = &mut by_dimension[offer.change.dimension()];
                        if *bucket >= 3 || !already.insert((offer.change.clone(), offer.anchor.actions.clone())) { return false; }
                        *bucket += 1;
                        true
                    });
                }
                decision
            };
            let Some(action) = selected else { break "constraint_not_executable"; };
            let Some(local) = (0..v.menu.len()).find(|&i| frame.native_index(i) == Some(action.index)) else {
                self.transitions.illegal += 1;
                break "native_binding";
            };
            let mut history = node.played.clone();
            if let Some(p) = action.played { history.push(p); }
            // Verify explicit constraints before the native call as well as at settlement.
            let mut prospective = node.actions.clone();
            prospective.push(action.index);
            if let Err(reason) = h.valid(&history, &prospective, false) { break reason; }
            let (path, moved) = match self.mechanics(&node, action, local, driver, physical_stop) {
                Ok(next) => next,
                Err(reason) => break reason,
            };
            reached = path.clone();
            match moved {
                SavedStep::Next(driver) => node = Prefix { driver, actions: path, played: history },
                SavedStep::End(value) => {
                    let closed = if value["terminal"] == true { "terminal" } else { "boundary" };
                    let failed = h.valid(&history, &path, true).err();
                    if reference && failed.is_none() { self.reference = true; }
                    // Keep a certified physical terminal or C even when the originating hypothesis failed.
                    // A route kept this way is never counted as evidence that its explicit change succeeded.
                    if failed.is_some() { tick(&mut self.counts,"physical_closed_with_constraint_failure",1); }
                    self.record(&path, value, trial.id, reference, failed);
                    break failed.unwrap_or(closed);
                }
                SavedStep::Reveal(reason) => {
                    self.transitions.chance += 1;
                    self.transitions.draw += usize::from(reason == "rep12-draw");
                    self.frontiers.push(json!({"prefix": &node.actions, "reveal_action": action.index, "reference":reference,
                                               "reason":reason, "hypothesis":trial.id}));
                    break reason;
                }
                SavedStep::Error(reason) => { self.transitions.illegal += 1; break reason; }
            }
        };
        self.stat_exit(exit);
        Walked { exit, proposals: alternatives, path: reached, reorganization }
    }

    fn execute(&mut self, trial: &Trial, runner: &Walker, recursive: bool) -> Walked {
        tick(&mut self.counts, "hypotheses_attempted", 1);
        let initial = self.transitions.steps;
        let depth = trial.changes.len();
        self.counts.entry("max_depth").and_modify(|d| *d = (*d).max(depth)).or_insert(depth);
        let crossed = trial.changes.iter().map(Change::dimension).collect::<BTreeSet<_>>().len() >= 2;
        tick(&mut self.counts, "recursive_attempts", usize::from(depth >= 2));
        tick(&mut self.counts, "cross_dimension_attempts", usize::from(crossed));
        tick(&mut self.counts, "nonroot_anchors", usize::from(!trial.anchor.actions.is_empty()));
        let walked = self.walk(trial, runner, trial.dimension == "reference", recursive);
        let completed = matches!(walked.exit, "terminal" | "boundary");
        tick(&mut self.counts, "hypotheses_closed", usize::from(completed));
        tick(&mut self.counts, "recursive_closed", usize::from(completed && depth >= 2));
        tick(&mut self.counts, "cross_dimension_closed", usize::from(completed && crossed));
        if self.detailed {
            self.attempts.push(json!({"dimension":trial.dimension,"trial":trial.id,"parent":trial.parent,
                "steps":self.transitions.steps-initial,"exit":walked.exit,"path":&walked.path,"anchor":&trial.anchor.actions,
                "changes":trial.changes,"cross_dimension":crossed,"local_updates":walked.reorganization,"refreshed":false}));
        }
        walked
    }
}

pub(super) fn dispatch(d: &Driver, v: View, a: &Assets, f: &Features, r: &Rules, net: &Policy, p: &Packed,
                       logits: &[f32], job: &Value, steps: usize, queued: &mut VecDeque<usize>,
                       expected: &mut Value, logs: &mut Vec<Value>) {
    let started = Instant::now();
    let physical = job["limit"].as_u64().unwrap_or(40) as usize;
    let arm = job["rep12e"].as_str().unwrap();
    assert!(matches!(arm,"J"|"R"));
    let limit = Limits::new(physical);
    let shell = Rc::new(Driver::from_environment(d.environment().search_copy(129)));
    let root = Prefix { driver: shell, actions: Vec::new(), played: Vec::new() };
    let score_packet = revised_rpc(json!({"organize": full_obs(d,v,false), "mode":"12E", "limit":physical}));
    let actor = Actor::new(serde_json::from_value(score_packet).unwrap(), root.driver.environment().night_hand(),
                           root.driver.environment().night_enemies());
    let sets = actor.root_sets(7);
    let core = sets[0].clone();
    let runner = Walker { assets:a, features:f, rules:r, net };
    let mut search = Search { root: root.clone(), actor, core, limit, transitions: NightStats::default(), counts: Counts::new(),
        cache: BTreeMap::new(), priors: BTreeMap::from([(Vec::new(), ranked_actions(p, logits))]), candidates:Vec::new(),
        routes:BTreeMap::new(), first:BTreeSet::new(), frontiers:Vec::new(), exits:Counts::new(), attempts:Vec::new(),
        generated:Vec::new(), detailed:job["detail"]==true, reference:false };
    let reference = Trial { id:0, parent:None, changes:Vec::new(), hypothesis:Hypothesis::default(), anchor:root.clone(),
                            plan:None, dimension:"reference" };
    let ref_exit = search.execute(&reference,&runner,false).exit;
    if arm == "J" {
        let mut observer = (*root.driver).clone();
        let menu = Menu::new(&root.driver,observer.observe().view());
        for trial in static_menu(&mut search,&menu,sets) {
            if search.counts["hypotheses_attempted"] >= limit.attempted || search.counts["logic_nodes"] >= limit.logical { break; }
            search.execute(&trial,&runner,false);
        }
    } else {
        scheduling::recursive(&mut search,&runner);
    }
    let deploy = search.reference && search.candidates.len()>=2;
    let comparable = if deploy { search.candidates.len() } else { 0 };
    let generation = started.elapsed().as_nanos() as u64;
    let st = &search.transitions;
    let legal = v.menu.len()-usize::from(v.masked.is_some());
    tick(&mut search.counts, "actor_forwards", 1);
    tick(&mut search.counts, "candidate_C", search.candidates.iter().filter(|c| c["end"]["terminal"]!=true).count());
    tick(&mut search.counts, "candidate_terminal", search.candidates.iter().filter(|c| c["end"]["terminal"]==true).count());
    let mut stats = json!(search.counts);
    let inherited = json!({"legal":legal,"admitted":legal,"steps":st.steps,"logical":st.logical,"cache_hits":st.cache_hits,
        "attempts":search.counts["hypotheses_attempted"],"root_tried":search.first.len(),"invalid":st.illegal,"duplicates":st.repeated,
        "uncertain_kept":st.uncertain,"budget_frontiers":st.exhausted,"chance":st.chance,"unknown_draw":st.draw,"known_draws":st.known});
    stats.as_object_mut().unwrap().extend(inherited.as_object().unwrap().clone());
    let mut log = json!({"step":steps,"turn":v.combat.unwrap().round,"floor":v.run.floor,"deck_size":v.run.deck.len(),
        "limit":physical,"legal":legal,"count":search.candidates.len(),"has_reference":search.reference,"reference_exit":ref_exit,
        "fallback":!deploy,"comparable":comparable,"generation_ns":generation,"stats":stats,"exits":search.exits,
        "limits":{"physical":limit.physical,"logical":limit.logical,"generated":limit.generated,"attempted":limit.attempted,"actor":1},
        "trace":search.attempts,"hypotheses":search.generated,"prefixes":search.frontiers,"options":search.candidates});
    // Score the same menu for diagnostics. Only deploy with a certified U5313 reference C and a genuine choice.
    if log["count"].as_u64().unwrap() >= 2 {
        let chosen = revised_rpc(json!({"c_menu":log["options"],"deck":v.run.deck,"score_only":!deploy})).as_u64().unwrap() as usize;
        if deploy {
            let route = &log["options"][chosen];
            queued.extend(ints(&route["actions"]));
            *expected = route["end"].clone();
            log["chosen"] = json!(chosen);
        } else {
            log["score_only"] = json!(chosen);
        }
    }
    logs.push(log);
}
