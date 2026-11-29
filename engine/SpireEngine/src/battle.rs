//! Detached true combat for experience generation. It retains true hidden streams and
//! is deliberately a different type from any public search node.
use crate::{
    environment::{Environment, Outcome},
    public::{board, Board, RunFacts},
};
use std::sync::Arc;
use sts2_core::{legal_actions, run_manager::Phase, Action, CombatState, StepResult};
#[derive(Clone)]
pub struct CombatEnvironment {
    state: CombatState,
    run: Arc<RunFacts>,
    history: Vec<String>,
}
impl Environment {
    pub fn combat_checkpoint(&self) -> Option<CombatEnvironment> {
        let s = self
            .rm
            .combat
            .as_ref()
            .filter(|_| self.rm.phase() == Phase::Combat)?;
        Some(CombatEnvironment {
            state: s.clone(),
            run: Arc::new(RunFacts::from_run(&self.rm)),
            history: self.history().to_vec(),
        })
    }
}
impl CombatEnvironment {
    pub fn observe(&self) -> Board {
        board(&self.state)
    }
    /// Local candidate bucket for physical diagnostics. Equality needs a checkpoint identity.
    pub fn bucket_hint(&self) -> u64 {
        sts2_core::hashing::state_hash(&self.state)
    }
    pub fn resources(&self) -> &RunFacts {
        &self.run
    }
    pub fn legal(&self) -> Vec<Action> {
        if self.state.is_over {
            vec![]
        } else {
            legal_actions(&self.state).into_vec()
        }
    }
    pub fn model_input(&self) -> crate::environment::Observation {
        crate::search_input::input(
            self.observe(),
            self.legal(),
            &self.history,
            Some(self.resources()),
        )
        .unwrap()
    }
    pub fn outcome(&self) -> Option<Outcome> {
        self.state.is_over.then(|| {
            if self.state.player_won {
                Outcome::Victory
            } else {
                Outcome::Death
            }
        })
    }
    pub fn step(&mut self, index: usize) -> Result<(), Outcome> {
        let a = self.legal().get(index).cloned().ok_or(Outcome::Illegal)?;
        self.history.push(format!("{a:?}"));
        match sts2_core::apply(&mut self.state, a) {
            StepResult::IllegalPlay | StepResult::InvalidTarget => Err(Outcome::Illegal),
            _ => Ok(()),
        }
    }
    pub fn restore(&mut self, checkpoint: &Self) {
        self.clone_from(checkpoint)
    }
}
