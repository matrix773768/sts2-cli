#[path = "fw4_features.inc"]
mod fw5;
#[path = "fw4_rest.inc"]
mod rest;
#[path = "split.inc"]
mod split;
use serde_json::{json, Value};
use spire_engine::{
    environment::{Environment, Menu, Observation},
    public::CardFact,
};
use std::{
    alloc::{GlobalAlloc, Layout, System},
    collections::HashMap,
    fs,
    hint::black_box,
    path::PathBuf,
    sync::atomic::{AtomicBool, AtomicU64, Ordering::Relaxed},
    time::Instant,
};
use sts2_core::run_manager::RunAction;

struct Meter;
static COUNT: AtomicBool = AtomicBool::new(false);
static ALLOC: AtomicU64 = AtomicU64::new(0);
static BYTES: AtomicU64 = AtomicU64::new(0);
unsafe impl GlobalAlloc for Meter {
    unsafe fn alloc(&self, l: Layout) -> *mut u8 {
        if COUNT.load(Relaxed) {
            ALLOC.fetch_add(1, Relaxed);
            BYTES.fetch_add(l.size() as u64, Relaxed);
        }
        System.alloc(l)
    }
    unsafe fn dealloc(&self, p: *mut u8, l: Layout) {
        System.dealloc(p, l)
    }
}
#[global_allocator]
static M: Meter = Meter;

struct Table {
    index: HashMap<String, u32>,
    rows: Vec<[u32; 4]>,
}
impl Table {
    fn get(&self, key: &str) -> Option<&[u32; 4]> {
        self.index.get(key).map(|i| &self.rows[*i as usize])
    }
    fn len(&self) -> usize {
        self.rows.len()
    }
}
fn load(bytes: &[u8]) -> Table {
    let doc: Value = serde_json::from_slice(bytes).unwrap();
    assert_eq!(doc["schema"], "rep/0.1");
    let mut table = Table {
        index: HashMap::new(),
        rows: vec![],
    };
    let mut keys: Vec<_> = doc["cards"].as_object().unwrap().keys().collect();
    keys.sort_unstable();
    for key in keys {
        let row = &doc["cards"][key];
        table.index.insert(key.clone(), table.rows.len() as u32);
        table
            .rows
            .push(std::array::from_fn(|i| row[i].as_i64().unwrap() as u32));
    }
    table
}
fn card_row(c: &CardFact, zone: i32, n: usize, tab: &Table) -> [i32; 8] {
    // The slot refers to the pinned static table. Stable IDs live in column zero there.
    [
        tab.index[c.kind.as_str()] as i32,
        zone,
        n as i32,
        c.level.into(),
        c.cost,
        c.damage,
        c.block,
        c.replay,
    ]
}
fn state(o: &Observation, tab: &Table) -> Vec<[i32; 8]> {
    let mut v = vec![[
        -1,
        0,
        o.run.floor,
        o.run.act.into(),
        o.run.hp,
        o.run.max_hp,
        o.run.gold,
        0,
    ]];
    for c in &o.run.deck {
        v.push(card_row(c, 1, 1, tab));
    }
    if let Some(b) = &o.combat {
        v.push([-1, 10, b.hp, b.max_hp, b.block, b.energy, b.turn as i32, 0]);
        for (zone, pile) in [&b.hand, &b.discard, &b.exhaust, &b.play, &b.top, &b.bottom]
            .iter()
            .enumerate()
        {
            for c in *pile {
                v.push(card_row(c, zone as i32 + 2, 1, tab));
            }
        }
        for (c, n) in &b.bag {
            v.push(card_row(c, 8, *n, tab));
        }
        for e in &b.enemies {
            v.push([-1, 9, e.hp, e.max_hp, e.block, 0, 0, 0]);
        }
    }
    v
}
// Raw action retains every parameter. References live for a single observation.
#[allow(dead_code)]
#[derive(Debug)]
struct ActionRow {
    native: RunAction,
    menu_index: usize,
    source: Option<(u8, usize)>,
    enemy: Option<usize>,
    static_id: Option<u32>,
}
fn action(o: &Observation, targets: &[Option<usize>], i: usize, tab: &Table) -> ActionRow {
    let Menu::Run(menu) = &o.bindings else {
        unreachable!()
    };
    let a = menu[i];
    let mut row = ActionRow {
        native: a,
        menu_index: i,
        source: targets[i].map(|j| (1, j)),
        enemy: None,
        static_id: None,
    };
    match a {
        RunAction::PlayCard { hand_idx, target } => {
            let b = o.combat.as_ref().unwrap();
            row.source = Some((2, hand_idx));
            row.static_id = Some(tab.get(&b.hand[hand_idx].kind).unwrap()[0]);
            row.enemy = target.map(|t| t as usize);
        }
        RunAction::DrinkPotion {
            potion_slot,
            target,
        } => {
            row.source = Some((10, potion_slot));
            row.enemy = target.map(|t| t as usize);
        }
        RunAction::CombatResolveChoice { option } => {
            row.source = option.map(|j| (11, j));
        }
        _ => {}
    }
    if let Some(t) = row.enemy {
        assert!(t < o.combat.as_ref().unwrap().enemies.len());
    }
    row
}

fn timed<T>(f: impl FnOnce() -> T) -> (u64, T) {
    let t = Instant::now();
    let v = black_box(f());
    (t.elapsed().as_nanos() as u64, v)
}
fn measure(f: impl Fn() -> usize) -> (u64, u64, u64, u64) {
    COUNT.store(true, Relaxed);
    let a = ALLOC.load(Relaxed);
    let b = BYTES.load(Relaxed);
    let size = f();
    COUNT.store(false, Relaxed);
    let (ns, _) = timed(|| {
        for _ in 0..16 {
            black_box(f());
        }
    });
    (
        ns / 16,
        ALLOC.load(Relaxed) - a,
        BYTES.load(Relaxed) - b,
        size as u64,
    )
}
fn stats(mut data: Vec<(u64, u64, u64, u64)>) -> Value {
    data.sort_by_key(|v| v.0);
    let n = data.len();
    json!({"n":n,"p50_ns":data[(n-1)/2].0,"p95_ns":data[(95*n).div_ceil(100)-1].0,
        "mean_allocations":data.iter().map(|x|x.1).sum::<u64>() as f64/n as f64,
        "mean_allocated_bytes":data.iter().map(|x|x.2).sum::<u64>() as f64/n as f64,
        "mean_payload_bytes":data.iter().map(|x|x.3).sum::<u64>() as f64/n as f64})
}
fn main() {
    let out = PathBuf::from(std::env::args().nth(2).unwrap());
    let (io_ns, bytes) = timed(|| fs::read(out.join("static.json")).unwrap());
    let (load_ns, tab) = timed(|| load(&bytes));
    let identity: Value = serde_json::from_slice(&bytes).unwrap();
    let catalog: Value =
        serde_json::from_slice(&fs::read(out.join("catalog.json")).unwrap()).unwrap();
    assert_eq!(identity["source"], catalog["source"]);
    assert_eq!(catalog["rules"], spire_engine::RULES);
    let seed = 84400448;
    let mut env = Environment::new(seed);
    let mut panel = vec![];
    let mut prefix = vec![];
    let mut navigation = rest::Navigation::default();
    let mut observations = Vec::new();
    for _ in 0..160 {
        let o = env.observe();
        let Menu::Run(menu) = &o.bindings else {
            unreachable!()
        };
        if menu.is_empty() || env.outcome().is_some() {
            break;
        }
        let targets: Vec<_> = menu.iter().map(|a| env.offered_deck_index(a)).collect();
        assert!(
            !navigation.mask_cancel(&o),
            "this panel requires a filtered FW4A menu"
        );
        let public = serde_json::to_vec(&(&o, &targets)).unwrap();
        let fingerprint = public.iter().fold(14695981039346656037u64, |h, b| {
            (h ^ u64::from(*b)).wrapping_mul(1099511628211)
        });
        observations.push(json!([
            o.run.phase,
            o.menu.len(),
            format!("{fingerprint:016x}")
        ]));
        let index = menu
            .iter()
            .position(|a| matches!(a, RunAction::PlayCard { .. }))
            .unwrap_or(0);
        let ok = env.step(&o, index).is_ok();
        if ok {
            navigation.observe(&o, menu[index], &env.observe(), env.empty_rest_cancel());
        }
        panel.push((o, targets));
        if !ok {
            break;
        }
        prefix.push(index);
    }
    let manifest = json!({"schema":"rep/0.1","source":identity["source"],"seed":seed,"prefix":prefix,"observations":observations});
    let panel_path = out.join("panel.json");
    if panel_path.exists() {
        assert_eq!(
            serde_json::from_slice::<Value>(&fs::read(&panel_path).unwrap()).unwrap(),
            manifest
        );
    } else {
        fs::write(panel_path, serde_json::to_vec_pretty(&manifest).unwrap()).unwrap();
    }
    let mut ledger = json!({"schema":"rep/0.1","rules":spire_engine::RULES,"source":identity["source"],"seed":seed,"prefix":prefix,
        "table_bytes":bytes.len(),"fw5_catalog_load_ns":0,"static_read_ns":io_ns,"static_parse_ns":load_ns,
        "table_lookup":stats((0..64).map(|_|measure(||black_box(tab.get(black_box("StrikeIronclad")).unwrap()).len()*4)).collect()),
        "reload":stats((0..16).map(|_|measure(||black_box(load(&bytes)).len()*16)).collect())});
    for combat in [false, true] {
        let batch: Vec<_> = panel
            .iter()
            .filter(|(o, _)| o.combat.is_some() == combat)
            .collect();
        assert!(!batch.is_empty());
        for compact in [false, true] {
            let mut states = vec![];
            let mut actions = vec![];
            for (o, targets) in &batch {
                let (s, acts) = fw5::encode(o, Some(targets));
                assert_eq!(s, split::state(o));
                assert_eq!(acts.len(), o.menu.len());
                states.push(measure(|| {
                    if compact {
                        black_box(state(o, &tab)).len() * 32
                    } else {
                        black_box(split::state(o)).len() * 2
                    }
                }));
                for (i, old) in acts.iter().enumerate() {
                    assert_eq!(old, &split::action(o, targets, i));
                    actions.push(measure(|| {
                        if compact {
                            std::mem::size_of_val(&black_box(action(o, targets, i, &tab)))
                        } else {
                            black_box(split::action(o, targets, i)).len() * 2
                        }
                    }));
                }
            }
            let (elapsed, _) = timed(|| {
                for _ in 0..32 {
                    for (o, t) in &batch {
                        if compact {
                            black_box(state(o, &tab));
                            black_box(
                                (0..o.menu.len())
                                    .map(|i| action(o, t, i, &tab))
                                    .collect::<Vec<_>>(),
                            );
                        } else {
                            black_box(fw5::encode(o, Some(t)));
                        }
                    }
                }
            });
            ledger[if combat { "combat" } else { "noncombat" }]
                [if compact { "compact" } else { "FW5" }] = json!({
                "state":stats(states),"action":stats(actions),"states_with_menu_per_second":batch.len() as f64*32e9/elapsed as f64});
        }
    }
    fs::write(
        out.join("performance.json"),
        serde_json::to_vec_pretty(&ledger).unwrap(),
    )
    .unwrap();
}
