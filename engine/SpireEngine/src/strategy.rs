use crate::{environment::Observation, inference::Evaluation};
pub trait Strategy {
    fn id(&self) -> &str;
    fn select(&self, observation: &Observation, evaluation: &Evaluation) -> Option<usize>;
}
pub struct Greedy;
impl Strategy for Greedy {
    fn id(&self) -> &str {
        "legal-argmax/1"
    }
    fn select(&self, _observation: &Observation, evaluation: &Evaluation) -> Option<usize> {
        evaluation.best()
    }
}
