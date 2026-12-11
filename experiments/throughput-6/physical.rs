use super::{perf21, View};
use serde_json::Value;
use spire_engine::environment::Environment;
use std::collections::HashMap;

type Hint = (u32, i32, usize, usize);

fn hint(view: View<'_>) -> Hint {
    let board = view.combat.unwrap();
    (board.round, super::hp(view), view.menu.len(), board.hand.len())
}

struct Visit {
    physical: Environment,
    next: usize,
    path: Vec<usize>,
    remaining: usize,
}

#[derive(Default)]
pub struct Audit {
    current: HashMap<Hint, Vec<Visit>>,
    previous: HashMap<Hint, Vec<Visit>>,
    endpoints: Vec<Value>,
    first: Option<usize>,
    step: Option<usize>,
}

impl Audit {
    pub fn root(&mut self, env: &Environment, view: View<'_>, step: usize, action: Option<usize>) {
        let _timer = perf21::span("tp6_physical_audit_ns");
        self.previous = std::mem::take(&mut self.current);
        self.first = self.step.filter(|old| old + 1 == step).and(action);
        self.step = Some(step);
        perf21::count("tp6_actual_roots", 1);
        if let Some(near) = self.previous.get(&hint(view)) {
            if near.iter().any(|old| old.physical.tp6_physical_equal(env)) {
                perf21::count("tp6_actual_matches_blind", 1);
            }
        }
    }

    pub fn visit(&mut self, env: &Environment, view: View<'_>, next: usize, path: &[usize], remaining: usize) {
        let _timer = perf21::span("tp6_physical_audit_ns");
        let key = hint(view);
        let states = self.current.entry(key).or_default();
        let mut same = false;
        let mut same_action = false;
        for entry in states.iter().filter(|v| v.physical.tp6_physical_equal(env)) {
            same = true;
            same_action |= entry.next == next;
        }
        perf21::count("tp6_physics_visits", 1);
        perf21::count("tp6_same_state", u64::from(same));
        perf21::count("tp6_same_step", u64::from(same_action));
        if let Some(previous) = self.previous.get(&key) {
            let mut cross = false;
            let mut cross_action = false;
            let mut rebased_step = false;
            let mut different_budget = false;
            for v in previous.iter().filter(|v| v.physical.tp6_physical_equal(env)) {
                cross = true;
                if v.next == next {
                    cross_action = true;
                    different_budget |= v.remaining != remaining;
                    rebased_step |= v.path.split_first()
                        .is_some_and(|(&first, suffix)| Some(first) == self.first && suffix == path);
                }
            }
            perf21::count("tp6_cross_state", u64::from(cross));
            perf21::count("tp6_cross_step", u64::from(cross_action));
            perf21::count("tp6_cross_rebased_step", u64::from(rebased_step));
            perf21::count("tp6_cross_different_budget", u64::from(different_budget));
        }
        states.push(Visit { physical: env.clone(), next, path: path.to_vec(), remaining });
    }

    pub fn endpoints(&mut self, endpoints: &[Value]) {
        let _timer = perf21::span("tp6_physical_audit_ns");
        perf21::count("tp6_endpoints", endpoints.len() as u64);
        if let Some(first) = self.first {
            for end in endpoints {
                let actions = end["actions"].as_array().unwrap();
                if self.endpoints.iter().any(|previous| {
                    let old_actions = previous["actions"].as_array().unwrap();
                    old_actions.split_first().is_some_and(|(a, tail)| a.as_u64() == Some(first as u64)
                        && actions == tail && previous["end"] == end["end"])
                }) {
                    perf21::count("tp6_endpoint_path_projection_matches", 1);
                }
            }
        }
        self.endpoints = endpoints.to_vec();
    }
}
