use crate::{
    belief::PublicRoot,
    encoding,
    public::{self, Board, RunFacts},
};
use serde::Serialize;
use std::sync::atomic::{AtomicU64, Ordering};
use sts2_core::run_manager::{ActionResult, Phase, RunAction, RunManager};

static SNAPSHOT: AtomicU64 = AtomicU64::new(1);
pub(crate) fn identity() -> u64 {
    SNAPSHOT.fetch_add(1, Ordering::Relaxed)
}
#[derive(Clone, Debug, Serialize, PartialEq, Eq)]
pub enum Outcome {
    Victory,
    Death,
    Truncated,
    Illegal,
    Unresolved(String),
}
#[derive(Clone)]
pub struct Environment {
    pub(crate) rm: RunManager,
    opening: bool,
    history: Vec<String>,
    revision: u64,
}
#[derive(Clone, Debug)]
pub enum Menu {
    Run(Vec<RunAction>),
    Combat(Vec<sts2_core::Action>),
}
#[derive(Clone, Serialize)]
pub struct Observation {
    #[serde(skip)]
    pub bindings: Menu,
    pub history: Vec<String>,
    pub run: RunFacts,
    pub combat: Option<Board>,
    pub menu: Vec<String>,
    pub rows: Vec<encoding::Row>,
    #[serde(skip)]
    pub(crate) revision: u64,
}
#[derive(Clone, Copy, Hash, Eq, PartialEq)]
pub struct PhysicalKey(u64);
impl Environment {
    pub fn new(seed: u32) -> Self {
        let mut rm = crate::setup::new_run(seed);
        rm.bind_pending_event();
        Self {
            rm,
            opening: false,
            history: vec![],
            revision: identity(),
        }
    }
    pub fn history(&self) -> &[String] {
        &self.history
    }
    pub fn checkpoint(&self) -> Self {
        self.clone()
    }
    pub fn restore(&mut self, other: &Self) {
        self.clone_from(other)
    }
    pub fn physical_key(&self) -> PhysicalKey {
        PhysicalKey(self.revision)
    }
    pub fn outcome(&self) -> Option<Outcome> {
        self.rm.is_over().then(|| {
            if self.rm.run_state.player_won {
                Outcome::Victory
            } else {
                Outcome::Death
            }
        })
    }
    pub fn observe(&self) -> Observation {
        let r = &self.rm;
        let actions = r.get_available_actions();
        let run = RunFacts::from_run(r);
        let combat = r
            .combat
            .as_ref()
            .filter(|_| r.phase() == Phase::Combat)
            .map(public::board);
        let rows = encoding::rows(&run, combat.as_ref(), &actions);
        Observation {
            bindings: Menu::Run(actions.clone()),
            history: self.history.clone(),
            run,
            combat,
            menu: actions.iter().map(|a| format!("{a:?}")).collect(),
            rows,
            revision: self.revision,
        }
    }
    pub fn public_root(&self) -> Result<PublicRoot, &'static str> {
        if !self.opening {
            return Err("requires fresh combat deal");
        }
        let s = self
            .rm
            .combat
            .as_ref()
            .filter(|_| self.rm.phase() == Phase::Combat)
            .ok_or("outside combat")?;
        PublicRoot::opening(s, RunFacts::from_run(&self.rm))
    }
    pub fn step(&mut self, obs: &Observation, index: usize) -> Result<(), Outcome> {
        if obs.revision != self.revision {
            return Err(Outcome::Illegal);
        }
        let actions = self.rm.get_available_actions();
        let action = *actions.get(index).ok_or(Outcome::Illegal)?;
        if obs.menu.get(index) != Some(&format!("{action:?}")) {
            return Err(Outcome::Illegal);
        }
        if self.rm.phase() == Phase::Event
            && self.rm.run_state.current_event == Some(sts2_core::events::EventId::CrystalSphere)
            && matches!(action, RunAction::EventChoice { .. })
        {
            return Err(Outcome::Unresolved("CrystalSphereDigMenu".into()));
        }
        let before = self.rm.phase();
        self.revision = identity();
        match self.rm.take_action(action) {
            ActionResult::Advanced | ActionResult::RunOver => {
                self.rm.bind_pending_event();
                self.opening = before != Phase::Combat && self.rm.phase() == Phase::Combat;
                if self.opening {
                    self.history.clear()
                } else if before == Phase::Combat {
                    self.history.push(match action {
                        RunAction::PlayCard { hand_idx, .. } => format!(
                            "{action:?} {:?}",
                            obs.combat
                                .as_ref()
                                .and_then(|b| b.hand.get(hand_idx))
                                .map(|c| (&c.kind, c.level))
                        ),
                        _ => format!("{action:?}"),
                    });
                }
                Ok(())
            }
            _ => Err(Outcome::Illegal),
        }
    }
}
