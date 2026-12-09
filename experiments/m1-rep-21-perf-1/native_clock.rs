use serde_json::{json, Value};
use std::{cell::{Cell, RefCell}, collections::HashSet, time::Instant};
use crate::environment::Environment;
use sts2_core::{CombatState, runstate::RunState};

#[derive(Default)]
struct DuplicateAudit {
    actor_inputs: HashSet<Vec<u8>>,
    physical: Vec<(CombatState, RunState, Vec<usize>)>,
}

thread_local! {
    static ACTIVE: Cell<bool> = const { Cell::new(false) };
    static COUNTS: RefCell<Value> = RefCell::new(json!({}));
    static DUPLICATES: RefCell<Option<DuplicateAudit>> = const { RefCell::new(None) };
}

pub fn set_active(active: bool) { ACTIVE.set(active); }

pub fn count(key: &'static str, amount: u64) {
    if ACTIVE.get() {
        COUNTS.with_borrow_mut(|c| c[key] = json!(c[key].as_u64().unwrap_or(0) + amount));
    }
}

pub fn tick() -> Option<Instant> { ACTIVE.get().then(Instant::now) }

pub fn take() -> Value { COUNTS.with_borrow_mut(|c| std::mem::replace(c, json!({}))) }

pub struct Span(&'static str, Instant);

pub fn span(key: &'static str) -> Option<Span> {
    tick().map(|when| Span(key, when))
}

impl Drop for Span {
    fn drop(&mut self) { count(self.0, self.1.elapsed().as_nanos() as u64); }
}

pub fn duplicate_root(enabled: bool) {
    DUPLICATES.with_borrow_mut(|slot| *slot = enabled.then(DuplicateAudit::default));
}

pub fn actor_input<P: serde::Serialize, G: serde::Serialize>(packed: &P, graph: &G, finite: bool) {
    DUPLICATES.with_borrow_mut(|slot| {
        if let Some(audit) = slot {
            let _cost = span("duplicate_audit_ns");
            if finite {
                count("actor_inputs_checked",1);
                let input = serde_json::to_vec(&(packed,graph)).unwrap();
                if !audit.actor_inputs.insert(input) { count("actor_inputs_repeated",1); }
            } else { count("actor_inputs_nonfinite",1); }
        }
    });
}

pub fn physical_root(env: &Environment, next: usize) {
    DUPLICATES.with_borrow_mut(|slot| {
        if let (Some(audit),Some(combat)) = (slot,&env.rm.combat) {
            let _cost = span("duplicate_audit_ns");
            count("physics_states_checked",1);
            if let Some((_,_,actions)) = audit.physical.iter_mut().find(|(old,run,_)| old==combat && run==&env.rm.run_state) {
                count("physics_states_repeated",1);
                if actions.contains(&next) { count("same_physics_and_action",1); }
                else { actions.push(next); }
            } else {
                audit.physical.push((combat.clone(),env.rm.run_state.clone(),vec![next]));
            }
        }
    });
}
