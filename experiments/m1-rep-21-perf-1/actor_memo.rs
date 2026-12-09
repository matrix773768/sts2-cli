use spire_engine::{cross_zone::graph::Graph, entity_network::prepare::Packed};
use std::{collections::{HashMap, hash_map::DefaultHasher}, hash::{Hash, Hasher}};

struct Entry {
    packed: Packed,
    graph: Graph,
    logits: Vec<f32>,
}

/// Entries live inside a single open_plan, with one immutable Actor and graph recipe.
pub struct ActorMemo {
    buckets: HashMap<u64, Vec<Entry>>,
    shadow: bool,
}

impl ActorMemo {
    pub fn new(shadow: bool) -> Self { Self { buckets: HashMap::new(), shadow } }

    pub fn logits(&mut self, packed: &Packed, graph: &Graph, evaluate: impl FnOnce() -> Vec<f32>)
        -> Vec<f32> {
        let lookup = super::perf21::span("actor_cache_ns");
        // The digest only selects a bucket. Full tensor and graph equality authorizes reuse.
        let mut hash = DefaultHasher::new();
        packed.ids.hash(&mut hash);
        packed.ends.hash(&mut hash);
        packed.actions.hash(&mut hash);
        let bits = packed.weights.iter().fold(0u64, |h, x| {
            h.rotate_left(5).wrapping_add(u64::from(x.to_bits()))
        });
        bits.hash(&mut hash);
        let bucket = self.buckets.entry(hash.finish()).or_default();
        let found = bucket.iter().find(|entry| {
            entry.packed == *packed && entry.graph == *graph && entry.packed.weights.iter()
                .zip(&packed.weights).all(|(a,b)| a.to_bits()==b.to_bits())
        }).map(|entry| entry.logits.clone());
        drop(lookup);

        if let Some(cached) = found {
            super::perf21::count("actor_cache_hits",1);
            if self.shadow {
                let fresh = evaluate();
                assert!(fresh.iter().map(|x|x.to_bits()).eq(cached.iter().map(|x|x.to_bits())),
                        "root-local Actor cache differs from fresh forward");
                super::perf21::count("actor_cache_bitwise_checks",cached.len() as u64);
            }
            return cached;
        }
        let computed = evaluate();
        let _store = super::perf21::span("actor_cache_ns");
        bucket.push(Entry {packed:packed.clone(),graph:graph.clone(),logits:computed.clone()});
        computed
    }
}
