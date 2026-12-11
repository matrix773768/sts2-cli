use spire_engine::{capacity::model::tp2_equal_packed, cross_zone::graph::Graph, entity_network::prepare::Packed};
use std::{
    collections::{hash_map::DefaultHasher, HashMap, VecDeque},
    hash::{Hash, Hasher},
    sync::OnceLock,
};

use super::perf21;

const MAX_ENTRIES: usize = 128;
const MAX_INPUT_BYTES: usize = 768 * 1024;

#[derive(Clone, Copy, PartialEq, Eq)]
pub enum Mode {
    Reference,
    Audit,
    Shadow,
    Actor,
    Condition,
    Combined,
}

pub fn mode() -> Mode {
    static MODE: OnceLock<Mode> = OnceLock::new();
    *MODE.get_or_init(|| match std::env::var("TP6_MODE").as_deref() {
        Ok("audit") => Mode::Audit,
        Ok("shadow") => Mode::Shadow,
        Ok("actor") => Mode::Actor,
        Ok("condition") => Mode::Condition,
        Ok("x") => Mode::Combined,
        _ => Mode::Reference,
    })
}

impl Mode {
    pub fn actor(self) -> bool {
        matches!(self, Self::Audit | Self::Shadow | Self::Actor | Self::Combined)
    }

    pub fn conditions(self) -> bool {
        matches!(self, Self::Shadow | Self::Condition | Self::Combined)
    }
}

struct Entry {
    packed: Packed,
    graph: Graph,
    logits: Vec<f32>,
    first_root: u64,
    last_root: u64,
    bytes: usize,
}

/// Owns Actor values for one physical battle. A hit cannot supply a Driver, RNG,
/// branch, condition, or native action; ranking still uses the current frame.
#[derive(Default)]
pub struct BattleMemo {
    entries: HashMap<u64, VecDeque<Entry>>,
    eviction: VecDeque<u64>,
    payload: usize,
    turn: Option<u32>,
    root: u64,
}

impl BattleMemo {
    pub fn root(&mut self, turn: u32) {
        self.root += 1;
        if self.turn == Some(turn) {
            return;
        }
        let _cost = perf21::span("tp6_memo_ns");
        perf21::count("tp6_turn_resets", u64::from(self.turn.is_some()));
        perf21::count("tp6_turn_evictions", self.eviction.len() as u64);
        self.turn = Some(turn);
        self.clear();
    }

    pub fn clear(&mut self) {
        self.entries.clear();
        self.eviction.clear();
        self.payload = 0;
    }

    pub fn logits(&mut self, packed: &Packed, graph: &Graph, evaluate: impl FnOnce() -> Vec<f32>) -> Vec<f32> {
        let lookup = perf21::span("tp6_memo_ns");
        let mut hash = DefaultHasher::new();
        packed.ids.hash(&mut hash);
        packed.actions.hash(&mut hash);
        let digest = hash.finish();
        let matched = self.entries.get_mut(&digest).and_then(|bucket| {
            bucket.iter_mut().rev().find(|entry| entry.graph == *graph && tp2_equal_packed(&entry.packed, packed))
        });
        if let Some(entry) = matched {
            if entry.first_root != self.root {
                perf21::count("tp6_cross_root_matches", 1);
            }
            if entry.last_root == self.root {
                perf21::count("tp6_same_root_matches", 1);
            } else {
                perf21::count("tp6_first_use_after_root_change", 1);
            }
            entry.last_root = self.root;
            let cached = (mode() != Mode::Audit).then(|| entry.logits.clone());
            drop(lookup);
            if mode() == Mode::Audit {
                return evaluate();
            }
            let cached = cached.unwrap();
            if mode() == Mode::Shadow {
                let actual = evaluate();
                assert!(
                    cached.iter().map(|x| x.to_bits()).eq(actual.iter().map(|x| x.to_bits())),
                    "TP6 Actor scores differ on a fully matched input"
                );
                perf21::count("tp6_shadow_values", actual.len() as u64);
            } else {
                perf21::count("tp6_forward_avoided", 1);
            }
            return cached;
        }
        drop(lookup);
        let logits = evaluate();
        let _store = perf21::span("tp6_memo_ns");
        let bytes = packed.bytes() + 2 * graph.kinds.len() + 12 * graph.send.len()
            + 8 * graph.recv.len() + 4 * logits.len();
        perf21::count("tp6_insert_attempts", 1);
        if bytes > MAX_INPUT_BYTES {
            perf21::count("tp6_oversize", 1);
            return logits;
        }
        while self.eviction.len() >= MAX_ENTRIES || self.payload + bytes > MAX_INPUT_BYTES {
            let old = self.eviction.pop_front().unwrap();
            let bucket = self.entries.get_mut(&old).unwrap();
            self.payload -= bucket.pop_front().unwrap().bytes;
            if bucket.is_empty() {
                self.entries.remove(&old);
            }
            perf21::count("tp6_capacity_evictions", 1);
        }
        self.entries.entry(digest).or_default().push_back(Entry {
            packed: packed.clone(), graph: graph.clone(), logits: logits.clone(),
            first_root: self.root, last_root: self.root, bytes,
        });
        self.eviction.push_back(digest);
        self.payload += bytes;
        perf21::maximum("tp6_max_payload", self.payload as u64);
        perf21::maximum("tp6_max_entries", self.eviction.len() as u64);
        logits
    }
}
