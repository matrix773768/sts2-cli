use crate::{
    entity_input::Driver,
    public::{board, Board},
};
use serde_json::{json, Value};
use std::{
    collections::{HashMap, HashSet},
    fs,
    io::{BufWriter, Write},
    time::Instant,
};
use sts2_core::{legal_actions, run_manager::RunAction, Action, CombatState, StepResult};

#[derive(Clone, Debug)]
enum Move {
    Core(Action),
    Discard(usize),
}
impl Move {
    fn binding(&self) -> RunAction {
        match self {
            Self::Discard(i) => RunAction::DiscardPotion { potion_slot: *i },
            Self::Core(Action::PlayCard { hand_index, target }) => RunAction::PlayCard {
                hand_idx: *hand_index as usize,
                target: target.map(u32::from),
            },
            Self::Core(Action::DrinkPotion {
                potion_slot,
                target,
            }) => RunAction::DrinkPotion {
                potion_slot: *potion_slot as usize,
                target: target.map(u32::from),
            },
            Self::Core(Action::ResolveChoice { selection }) => {
                assert!(selection.len() <= 1);
                RunAction::CombatResolveChoice {
                    option: selection.first().map(|i| *i as usize),
                }
            }
            Self::Core(Action::EndTurn) => RunAction::EndTurn,
            _ => panic!("unsupported native binding"),
        }
    }
    fn end(&self) -> bool {
        matches!(self, Self::Core(Action::EndTurn))
    }
    fn active(&self) -> bool {
        !self.end() && !matches!(self, Self::Discard(_))
    }
}
fn menu(s: &CombatState, belt: bool) -> Vec<Move> {
    if s.is_over {
        return vec![];
    }
    let mut m: Vec<_> = legal_actions(s).into_iter().map(Move::Core).collect();
    if belt && s.pending_choice.is_none() && !m.is_empty() {
        m.extend((0..s.player.potions.len()).map(Move::Discard));
    }
    m
}
fn species(kind: &str) -> &str {
    kind.strip_prefix("MonsterId(\"")
        .and_then(|x| x.strip_suffix("\")"))
        .unwrap_or("")
}
fn ordinary(k: &str) -> bool {
    matches!(
        species(k),
        "TwigSlimeS"
            | "LeafSlimeS"
            | "Nibbit"
            | "FuzzyWurmCrawler"
            | "BruteRubyRaider"
            | "CrossbowRubyRaider"
            | "TrackerRubyRaider"
            | "AssassinRubyRaider"
            | "AxeRubyRaider"
            | "SpinyToad"
            | "ShrinkerBeetle"
            | "Seapunk"
            | "CubexConstruct"
            | "Mawler"
            | "BygoneEffigy"
            | "BowlbugSilk"
    )
}
fn threat(b: &Board) -> Option<i32> {
    b.enemies
        .iter()
        .filter(|e| e.hp > 0)
        .map(|e| match e.attack {
            Some((n, h)) => Some(n.max(0) * i32::from(h)),
            None if !e.visible_intents.is_empty()
                && !e
                    .visible_intents
                    .iter()
                    .any(|i| i.contains("Attack") || i.contains("DeathBlow")) =>
            {
                Some(0)
            }
            _ => None,
        })
        .sum()
}
// Unknown hooks and card-specific pile inspections remain open, even after a queue drains.
fn guard(b: &Board, m: &Move) -> bool {
    if !b.relics.iter().all(|(k, _)| {
        matches!(
            k.as_str(),
            "BurningBlood"
                | "LeadPaperweight"
                | "LostCoffer"
                | "ScrollBoxes"
                | "FishingRod"
                | "PhialHolster"
                | "Anchor"
                | "Vajra"
                | "OddlySmoothStone"
                | "LastingCandy"
                | "SwordOfStone"
                | "Strawberry"
                | "Pear"
                | "Mango"
                | "BloodVial"
                | "BagOfPreparation"
                | "Lantern"
                | "OldCoin"
                | "RegalPillow"
                | "PreservedInsect"
                | "HappyFlower"
                | "PenNib"
                | "Nunchaku"
                | "InkBottle"
                | "WarPaint"
                | "Whetstone"
                | "WingedBoots"
                | "PotionBelt"
                | "BagOfMarbles"
                | "AncientTeaSet"
                | "StoneHumidifier"
                | "NeowsTorment"
                | "MembershipCard"
                | "MealTicket"
                | "QuestionCard"
                | "CeramicFish"
                | "DreamCatcher"
                | "Matryoshka"
                | "Ectoplasm"
                | "Kaleidoscope"
                | "NewLeaf"
                | "ArcaneScroll"
                | "GoldenPearl"
                | "BoomingConch"
                | "Pomander"
                | "PreciseScissors"
                | "SmallCapsule"
                | "AmethystAubergine"
                | "RedMask"
                | "StrikeDummy"
                | "BronzeScales"
        )
    }) {
        return false;
    }
    if b.enemies.iter().any(|e| {
        e.hp > 0
            && e.powers.iter().any(|(k, _)| {
                !matches!(
                    k.as_str(),
                    "Strength"
                        | "Weak"
                        | "Vulnerable"
                        | "Frail"
                        | "Thorns"
                        | "Plating"
                        | "Artifact"
                        | "Ritual"
                        | "Slow"
                        | "CurlUp"
                )
            })
    }) {
        return false;
    }
    if !b.powers.iter().all(|(k, _)| {
        matches!(
            k.as_str(),
            "Strength"
                | "Dexterity"
                | "Frail"
                | "Weak"
                | "Vulnerable"
                | "Thorns"
                | "Shrink"
                | "Rage"
                | "Vigor"
                | "Plating"
                | "NoDraw"
                | "RetainHand"
                | "Ritual"
                | "Regen"
                | "SetupStrike"
        )
    }) {
        return false;
    }
    match m {
        Move::Core(Action::PlayCard { hand_index, .. }) => {
            let c = &b.hand[*hand_index as usize];
            c.enchantments.is_empty()
                && c.affliction == "None"
                && matches!(
                    c.kind.as_str(),
                    "StrikeIronclad"
                        | "DefendIronclad"
                        | "Bash"
                        | "BodySlam"
                        | "Bloodletting"
                        | "Impervious"
                        | "Headbutt"
                        | "ShrugItOff"
                        | "PommelStrike"
                        | "Anger"
                        | "Cleave"
                        | "IronWave"
                        | "TwinStrike"
                        | "HeavyBlade"
                        | "Thunderclap"
                        | "RageCard"
                        | "Inflame"
                        | "Flex"
                        | "SwordBoomerang"
                        | "Armaments"
                        | "Uppercut"
                        | "Carnage"
                        | "Hemokinesis"
                        | "Pummel"
                        | "Bludgeon"
                        | "PerfectedStrike"
                        | "Clothesline"
                        | "SeeingRed"
                        | "Offering"
                        | "BloodWall"
                )
        }
        Move::Core(Action::EndTurn) => b.enemies.iter().filter(|e| e.hp > 0).all(|e| {
            matches!(
                species(&e.kind),
                "TwigSlimeS"
                    | "LeafSlimeS"
                    | "Nibbit"
                    | "FuzzyWurmCrawler"
                    | "BruteRubyRaider"
                    | "CrossbowRubyRaider"
            )
        }),
        Move::Core(Action::ResolveChoice { .. }) => b
            .choice
            .as_ref()
            .is_some_and(|c| c.options.iter().all(|o| o.3.as_deref() != Some("Draw"))),
        Move::Discard(_) => true,
        _ => false,
    }
}
fn apply(s: &mut CombatState, m: &Move) -> bool {
    if m.end() {
        for phase in 0..5 {
            let result = sts2_core::combat_loop::end_turn_phase(s, phase);
            if !matches!(result, StepResult::Advanced) {
                return s.is_over;
            }
        }
        return s.pending_choice.is_none();
    }
    match m {
        Move::Core(a) => !matches!(
            sts2_core::apply(s, a.clone()),
            StepResult::IllegalPlay | StepResult::InvalidTarget
        ),
        Move::Discard(i) => {
            s.discard_potion(*i);
            true
        }
    }
}
fn signature(b: &Board, m: &Move) -> String {
    match m {
        Move::Core(Action::PlayCard { hand_index, target }) => {
            format!("{:?}/{target:?}", b.hand[*hand_index as usize])
        }
        _ => format!("{m:?}"),
    }
}
struct Node {
    state: CombatState,
    board: Board,
    menu: Vec<Move>,
    choices: usize,
}
impl Node {
    fn new(state: CombatState, belt: bool) -> Self {
        let board = board(&state);
        let menu = menu(&state, belt);
        let choices = menu
            .iter()
            .filter(|m| m.active())
            .map(|m| signature(&board, m))
            .collect::<HashSet<_>>()
            .len();
        Self {
            state,
            board,
            menu,
            choices,
        }
    }
}
fn facts(root: &Node, n: &Node) -> Value {
    let stable = root.state.enemy_uids == n.state.enemy_uids
        && root
            .board
            .enemies
            .iter()
            .map(|e| &e.kind)
            .eq(n.board.enemies.iter().map(|e| &e.kind));
    json!([
        n.board.hp,
        n.board.block,
        threat(&n.board),
        if stable {
            Some(
                n.board
                    .enemies
                    .iter()
                    .map(|e| e.hp.max(0))
                    .collect::<Vec<_>>(),
            )
        } else {
            None
        },
        n.board.terminal,
        n.state.combat_log.unblocked_damage_received_this_combat
    ])
}
#[derive(Clone, Copy)]
enum Edge {
    Open,
    Chance,
    Child(usize),
}
fn expand(
    nodes: &mut Vec<Node>,
    buckets: &mut HashMap<u64, Vec<usize>>,
    p: usize,
    i: usize,
    belt: bool,
) -> Edge {
    let parent = &nodes[p];
    let m = &parent.menu[i];
    if !guard(&parent.board, m) {
        return Edge::Open;
    }
    let mut s = parent.state.clone();
    let ok = apply(&mut s, m);
    if s.run_rng.combat_counter_fingerprint() != parent.state.run_rng.combat_counter_fingerprint()
        || s.rng.counter() != parent.state.rng.counter()
    {
        return Edge::Chance;
    }
    if !ok {
        return Edge::Open;
    }
    let key = sts2_core::hashing::state_hash(&s);
    let ids = buckets.entry(key).or_default();
    for &id in ids.iter() {
        if nodes[id].state == s {
            return Edge::Child(id);
        }
    }
    let id = nodes.len();
    ids.push(id);
    nodes.push(Node::new(s, belt));
    Edge::Child(id)
}
fn search(
    truth: &CombatState,
    belt: bool,
    limit: usize,
    verify: bool,
    perturb: bool,
    reverse: bool,
) -> Value {
    let start = Instant::now();
    let mut s = truth.clone();
    if perturb {
        sts2_core::blindfold::blindfold_root(&mut s, 394785);
    }
    sts2_core::blindfold::belief_root(&mut s, 122901);
    let mut nodes = vec![Node::new(s, belt)];
    let mut buckets = HashMap::new();
    let mut cache = HashMap::new();
    let mut front = vec![(Vec::<usize>::new(), 0)];
    let mut records = vec![];
    let mut ticks = vec![];
    let mut used = 0;
    let mut replayed = 0;
    'depth: for depth in 1..=5 {
        let mut next = vec![];
        // Interleave parents across first actions, retaining native menu order within each.
        front.sort_by_key(|(path, _)| {
            (path.get(1..).unwrap_or(&[]).to_vec(), path.first().copied())
        });
        if reverse {
            front.reverse()
        }
        for (prefix, p) in front {
            for j in 0..nodes[p].menu.len() {
                let i = if reverse {
                    nodes[p].menu.len() - 1 - j
                } else {
                    j
                };
                let mut path = prefix.clone();
                path.push(i);
                let m = nodes[p].menu[i].clone();
                let mut cost = 0;
                let edge = *cache.entry((p, i)).or_insert_with(|| {
                    cost = usize::from(guard(&nodes[p].board, &m));
                    expand(&mut nodes, &mut buckets, p, i, belt)
                });
                used += cost;
                let (status, values, children, choices) = match edge {
                    Edge::Open => ("open", Value::Null, 0, 0),
                    Edge::Chance => ("chance", Value::Null, 0, 0),
                    Edge::Child(c) => {
                        let leaf = m.end() || nodes[c].state.is_over;
                        if verify {
                            let mut real = truth.clone();
                            for &idx in &path {
                                let mv = menu(&real, belt)[idx].clone();
                                assert!(apply(&mut real, &mv));
                            }
                            assert_eq!(board(&real), nodes[c].board, "replay {path:?}");
                            replayed += 1;
                        }
                        if !leaf && depth < 5 {
                            next.push((path.clone(), c));
                        }
                        (
                            if m.end() { "settle" } else { "ok" },
                            facts(&nodes[0], &nodes[c]),
                            if leaf { 0 } else { nodes[c].menu.len() },
                            if leaf { 0 } else { nodes[c].choices },
                        )
                    }
                };
                records.push(json!([
                    path,
                    status,
                    values,
                    children,
                    choices,
                    cost,
                    m.active(),
                    m.end()
                ]));
                if cost > 0 && [32, 128, 512].contains(&used) {
                    ticks.push(json!([
                        used,
                        records.len(),
                        start.elapsed().as_nanos() as u64
                    ]));
                }
                if used >= limit {
                    break 'depth;
                }
            }
        }
        front = next;
    }
    json!({"edges":records,"ticks":ticks,"ns":start.elapsed().as_nanos() as u64,"used":used,"replayed":replayed,
        "root":facts(&nodes[0],&nodes[0]),"menu":nodes[0].menu.iter().map(|m|format!("{:?}",m.binding())).collect::<Vec<_>>(),
        "ordinary":nodes[0].board.enemies.iter().map(|e|ordinary(&e.kind)).collect::<Vec<_>>()})
}
/// Independent depth-first oracle. No state interning, transition cache, or production frontier.
fn oracle(truth: &CombatState, belt: bool, limit: usize) -> Value {
    fn visit(
        root: &Node,
        parent: &Node,
        belt: bool,
        path: &mut Vec<usize>,
        edges: &mut Vec<Value>,
        used: &mut usize,
        limit: usize,
    ) {
        for (i, m) in parent.menu.iter().enumerate().rev() {
            path.push(i);
            let mut status = "open";
            let mut data = Value::Null;
            let mut n = 0;
            let mut choices = 0;
            let cost = usize::from(guard(&parent.board, m));
            *used += cost;
            assert!(*used < limit, "oracle ceiling");
            if cost > 0 {
                let mut s = parent.state.clone();
                let ok = apply(&mut s, m);
                if s.rng.counter() != parent.state.rng.counter()
                    || s.run_rng.combat_counter_fingerprint()
                        != parent.state.run_rng.combat_counter_fingerprint()
                {
                    status = "chance";
                } else if ok {
                    let child = Node::new(s, belt);
                    status = if m.end() { "settle" } else { "ok" };
                    data = facts(root, &child);
                    if !m.end() && !child.state.is_over {
                        n = child.menu.len();
                        choices = child.choices;
                        if path.len() < 5 {
                            visit(root, &child, belt, path, edges, used, limit);
                        }
                    }
                }
            }
            edges.push(json!([
                path,
                status,
                data,
                n,
                choices,
                cost,
                m.active(),
                m.end()
            ]));
            path.pop();
        }
    }
    let mut s = truth.clone();
    sts2_core::blindfold::belief_root(&mut s, 122901);
    let root = Node::new(s, belt);
    let mut edges = vec![];
    let mut used = 0;
    visit(
        &root,
        &root,
        belt,
        &mut vec![],
        &mut edges,
        &mut used,
        limit,
    );
    json!({"edges":edges,"ticks":[],"ns":0,"used":used,"root":facts(&root,&root),
           "menu":root.menu.iter().map(|m|format!("{:?}",m.binding())).collect::<Vec<_>>(),
           "ordinary":root.board.enemies.iter().map(|e|ordinary(&e.kind)).collect::<Vec<_>>()})
}
pub fn main() {
    let args: Vec<_> = std::env::args().collect();
    let jobs: Vec<Value> = serde_json::from_slice(&fs::read(&args[1]).unwrap()).unwrap();
    let mut out = BufWriter::new(fs::File::create_new(&args[2]).unwrap());
    for job in jobs {
        let mut d = Driver::new(job["seed"].as_u64().unwrap() as u32);
        let mut f = d.observe();
        let step = |d: &mut Driver, f: &crate::entity_input::Frame, i: usize| {
            let local = (0..f.view().menu.len())
                .find(|j| f.native_index(*j) == Some(i))
                .unwrap();
            d.step(f, local).unwrap()
        };
        for i in job["prefix"].as_array().unwrap() {
            f = step(&mut d, &f, i.as_u64().unwrap() as usize);
        }
        assert_eq!(
            d.environment().encounter().unwrap().0,
            job["enc"].as_str().unwrap()
        );
        let mut prefix = job["prefix"].as_array().unwrap().clone();
        for i in job["walk"].as_array().unwrap() {
            let mut trial = d.clone();
            let nf = step(&mut trial, &f, i.as_u64().unwrap() as usize);
            if nf.view().combat.is_none() {
                break;
            }
            d = trial;
            f = nf;
            prefix.push(i.clone());
        }
        let mut env = d.environment().clone();
        if job["fixture"] == true {
            crate::rep3_witness::rep6_five(&mut env);
        }
        let truth = env.rm.combat.as_ref().unwrap();
        let belt = env.rm.run_state.ooc_potion_actions;
        assert_eq!(
            menu(truth, belt)
                .iter()
                .map(Move::binding)
                .collect::<Vec<_>>(),
            env.rm.get_available_actions()
        );
        let snapshot = truth.clone();
        let verify = job["verify"] == true;
        let mut r = if job["reverse"] == true {
            oracle(truth, belt, 20000)
        } else {
            search(
                truth,
                belt,
                job["budget"].as_u64().unwrap_or(512) as usize,
                verify,
                job["perturb"] == true,
                false,
            )
        };
        if let Some(route) = job["prescribed"].as_array() {
            let mut s = truth.clone();
            sts2_core::blindfold::belief_root(&mut s, 122901);
            let mut line = vec![];
            for x in route {
                let idx = x.as_u64().unwrap() as usize;
                let b = board(&s);
                let m = menu(&s, belt)[idx].clone();
                if !guard(&b, &m) {
                    line.push(json!("open"));
                    break;
                }
                let fp = s.run_rng.combat_counter_fingerprint();
                let legacy = s.rng.counter();
                let ok = apply(&mut s, &m);
                if fp != s.run_rng.combat_counter_fingerprint() || legacy != s.rng.counter() {
                    line.push(json!("chance"));
                    break;
                }
                assert!(ok);
                let b = board(&s);
                line.push(json!([
                    format!("{:?}", m.binding()),
                    b.hp,
                    b.block,
                    b.energy,
                    b.enemies.iter().map(|e| e.hp).collect::<Vec<_>>()
                ]));
            }
            r["prescribed"] = json!(line);
        }
        assert_eq!(&snapshot, truth);
        r["job"] = job;
        r["prefix"] = json!(prefix);
        r["board"] = json!(board(truth));
        r["deck"] = json!(f.view().run.deck);
        serde_json::to_writer(&mut out, &r).unwrap();
        writeln!(out).unwrap();
    }
}
