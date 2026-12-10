//! Only unconditioned, independently replayed Driver snapshots enter this LRU.
use serde_json::Value;
use spire_engine::{entity_input::Driver, environment::PhysicalKey, outer_build, perf21_clock};
use std::cell::RefCell;
use std::collections::VecDeque;
use std::sync::atomic::Ordering;
use sts2_core::run_rng_set::RunRngSet;

#[derive(PartialEq, Eq)]
struct SourceKey {
    seed: u32,
    act: u8,
    tape: Vec<u64>,
}

struct Snapshot {
    key: SourceKey,
    driver: Driver,
    physical: PhysicalKey,
    rng: RunRngSet,
    clone_heap: u64,
}

thread_local! {
    static SOURCES: RefCell<VecDeque<Snapshot>> = const { RefCell::new(VecDeque::new()) };
}

pub fn bounded(window: usize) {
    SOURCES.with_borrow_mut(|items| {
        while items.len() > window { items.pop_front(); }
    });
}

pub fn recover(seed: u32, query: &Value, window: usize)
    -> Result<(Driver, spire_engine::entity_input::Frame), &'static str> {
    let source = query["prefix"].as_array().ok_or("source_prefix")?;
    let (last, prefix) = source.split_last().ok_or("empty_source_prefix")?;
    let key = SourceKey {
        seed,
        act: if query["act2_standard"] == true { 2 } else { 1 },
        tape: prefix.iter().map(|v| v.as_u64().ok_or("native_index")).collect::<Result<_, _>>()?,
    };
    SOURCES.with_borrow_mut(|items| {
        let driver = if let Some(index) = items.iter().position(|item| item.key == key) {
            perf21_clock::count("ancestor_hits", 1);
            perf21_clock::count("ancestor_steps_saved", prefix.len() as u64);
            let item = items.remove(index).unwrap();
            let _span = perf21_clock::span("ancestor_copy_ns");
            let copied = item.driver.clone();
            assert!(copied.environment().physical_key() == item.physical, "cached physical revision");
            assert_eq!(outer_build::tp1_rng(&copied), &item.rng, "cached original RNG state");
            items.push_back(item);
            copied
        } else {
            perf21_clock::count("ancestor_misses", 1);
            let fresh = {
                let _span = perf21_clock::span("new_driver_ns");
                Driver::new(seed)
            };
            let ancestral = outer_build::tp1_replay_source(fresh, prefix)?.0;
            let physical = ancestral.environment().physical_key();
            let rng = outer_build::tp1_rng(&ancestral).clone();
            if items.len() == window { items.pop_front(); }
            let _span = perf21_clock::span("ancestor_copy_ns");
            let before = crate::LIVE.load(Ordering::Relaxed);
            let snapshot = ancestral.clone();
            let clone_heap = crate::LIVE.load(Ordering::Relaxed).saturating_sub(before) as u64;
            // Advance only the owned working copy. The retained Driver and RNG state remain private.
            assert!(ancestral.environment().physical_key() == physical);
            items.push_back(Snapshot { key, driver: snapshot, physical, rng, clone_heap });
            ancestral
        };
        perf21_clock::count("ancestor_cache_entries_sample", items.len() as u64);
        perf21_clock::count("ancestor_owned_heap_sample", items.iter().map(|item| item.clone_heap).sum());
        outer_build::tp1_replay_source(driver, std::slice::from_ref(last))
    })
}
