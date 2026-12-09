use serde_json::{json, Value};
use spire_engine::{entity_input::{Driver, Frame}, outer_build};
use std::{cell::RefCell, time::Instant};

type Root = (Driver, Frame, Value);

struct Entrance {
    seed: u32,
    query: Value,
    initial: Driver,
    evidence: Value,
    latest: Option<(Vec<Value>, Driver)>,
}

thread_local! {
    static ENTRANCE: RefCell<Option<Entrance>> = const { RefCell::new(None) };
    static COUNTS: RefCell<Value> = RefCell::new(json!({}));
}

pub fn record(key: &str, amount: u64) {
    COUNTS.with_borrow_mut(|c| c[key] = json!(c[key].as_u64().unwrap_or(0) + amount));
}

pub fn take_counts() -> Value {
    COUNTS.with_borrow_mut(|c| std::mem::replace(c, json!({})))
}

pub fn eligible(job: &Value, unforked: bool) -> bool {
    unforked && job["perf21_cache"] == true && job["task"] == "C" && job["eval"] == true
        && job["sample"] == false && job["assist"] == false && job["search"] != true
        && job["paired_audit"].is_array() && job.get("prefix").is_none()
        && job["paired_scramble_first"].is_null() && job["future_history"] != true
        && job["outer_query"].is_object() && job["outer_query"]["terminal"] != true
}

pub fn invalidate_if_needed(job: &Value, unforked: bool) {
    if !eligible(job, unforked) {
        ENTRANCE.with_borrow_mut(|slot| *slot = None);
    }
}

pub fn prepare(driver: Driver, seed: u32, job: &Value, prefix: &[Value], unforked: bool)
    -> Result<Root, &'static str> {
    let query = &job["outer_query"];
    let profile = job["perf21_profile"] == true;
    if !eligible(job, unforked) && !profile {
        return outer_build::prepare(driver, query, prefix);
    }
    let tick = profile.then(Instant::now);
    let make_entrance = |driver| {
        if profile { record("entrance_rebuilds", 1); }
        outer_build::prepare(driver, query, &[])
    };
    let result = if eligible(job, unforked) {
        ENTRANCE.with_borrow_mut(|slot| {
            if !slot.as_ref().is_some_and(|entry| entry.seed == seed && entry.query == *query) {
                *slot = None;
                let (initial, _, evidence) = make_entrance(driver)?;
                *slot = Some(Entrance { seed, query: query.clone(), initial, evidence, latest: None });
            } else if profile { record("entrance_hits", 1); }
            let entry = slot.as_mut().unwrap();
            let (origin, offset) = match &entry.latest {
                Some((known, state)) if prefix.starts_with(known) => (state, known.len()),
                _ => (&entry.initial, 0),
            };
            let copy = profile.then(Instant::now);
            let fresh = origin.clone();
            if let Some(t) = copy {
                record("snapshot_copy_ns", t.elapsed().as_nanos() as u64);
                record("snapshot_copies", 1);
                record("prefix_steps_reused", offset as u64);
            }
            let (driver, frame) = outer_build::perf21_replay_battle(fresh, &prefix[offset..])?;
            if !prefix.is_empty() && !entry.latest.as_ref().is_some_and(|(known, _)| known == prefix) {
                let copy = profile.then(Instant::now);
                entry.latest = Some((prefix.to_vec(), driver.clone()));
                if let Some(t) = copy {
                    record("snapshot_copy_ns", t.elapsed().as_nanos() as u64);
                    record("snapshot_copies", 1);
                }
            }
            Ok((driver, frame, entry.evidence.clone()))
        })
    } else {
        if profile { record("entrance_rebuilds", 1); }
        outer_build::prepare(driver, query, prefix)
    };
    if let Some(t) = tick { record("total_prepare_ns", t.elapsed().as_nanos() as u64); }
    result
}
