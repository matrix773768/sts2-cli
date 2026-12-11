use super::{perf21, tp6_actor};
use spire_engine::environment::Environment;
use std::{collections::BTreeMap, time::Instant};

/// Local to one first-action offer. The current root is borrowed from the
/// caller, and each candidate owns its copy of the conditioned environment.
pub struct Worlds<'a> {
    root: &'a Environment,
    saved: BTreeMap<u64, Environment>,
}

impl<'a> Worlds<'a> {
    pub fn new(root: &'a Environment) -> Self {
        Self { root, saved: BTreeMap::new() }
    }

    pub fn checkout(&mut self, root: &Environment, key: u64, last: bool, profile: bool)
        -> (Environment, u64, u64)
    {
        assert!(std::ptr::eq(root, self.root), "paired worlds cannot cross live roots");
        let start = Instant::now();
        let existing = if last { self.saved.remove(&key) } else { self.saved.get(&key).cloned() };
        if let Some(world) = existing {
            let cloned = start.elapsed().as_nanos() as u64;
            if tp6_actor::mode() == tp6_actor::Mode::Shadow {
                let fresh = root.paired_world(key);
                assert!(fresh.tp6_same_condition(&world), "reused paired world differs from fresh world");
            }
            if profile {
                perf21::external("tp6_condition_reuse", 1);
                perf21::external("tp6_condition_reuse_ns", cloned);
            }
            return (world, cloned, 0);
        }
        let (world, mut cloned, generated) = root.paired_world_profile(key);
        if !last {
            let start = Instant::now();
            self.saved.insert(key, world.clone());
            cloned += start.elapsed().as_nanos() as u64;
        }
        if profile {
            perf21::external("tp6_condition_construct", 1);
            perf21::external("tp6_condition_construct_ns", generated);
            perf21::external_maximum("tp6_condition_peak_worlds", self.saved.len() as u64);
        }
        (world, cloned, generated)
    }
}
