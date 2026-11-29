use crate::environment::Observation;
use serde::Serialize;
pub const ENCODER: &str = "legal-row10/1";
pub const MODEL: &str = "owned-relu4/1";
pub const POLICY: &str = "affordable-pair/1";
#[derive(Clone, Debug, Serialize)]
pub struct Evaluation {
    pub logits: Vec<f32>,
    pub value: f32,
}
impl Evaluation {
    pub fn best(&self) -> Option<usize> {
        (0..self.logits.len()).reduce(|i, j| {
            if self.logits[j] > self.logits[i] {
                j
            } else {
                i
            }
        })
    }
}
pub trait Model {
    fn id(&self) -> &str;
    fn batch(&self, observations: &[&Observation]) -> Vec<Evaluation>;
}
#[derive(Clone, PartialEq, Eq, Hash)]
pub struct FeatureKey {
    model: String,
    encoder: &'static str,
    rows: Vec<[u32; 10]>,
    hp: i32,
    max_hp: i32,
}
pub struct Lightweight;
impl Lightweight {
    pub fn feature_key(o: &Observation) -> FeatureKey {
        let (hp, max_hp) = health(o);
        FeatureKey {
            model: MODEL.into(),
            encoder: ENCODER,
            rows: o.rows.iter().map(|r| r.map(f32::to_bits)).collect(),
            hp,
            max_hp,
        }
    }
}
fn health(o: &Observation) -> (i32, i32) {
    o.combat
        .as_ref()
        .map_or((o.run.hp, o.run.max_hp), |b| (b.hp, b.max_hp))
}
fn forward(x: &[f32; 10]) -> f32 {
    const W: [[f32; 5]; 4] = [
        [1., 1., 1.35, -0.5, 1.],
        [0., 0.4, 0., -0.7, 0.],
        [0., 0., 1., -1., 0.],
        [0., 0., 0., 0., 1.],
    ];
    W.iter()
        .zip([1., 0.18, 0.16, 0.2])
        .map(|(w, v)| v * w.iter().zip(x).map(|(a, b)| a * b).sum::<f32>().max(0.))
        .sum::<f32>()
        + x[5]
        + x[0].min(0.)
}
impl Model for Lightweight {
    fn id(&self) -> &str {
        MODEL
    }
    fn batch(&self, observations: &[&Observation]) -> Vec<Evaluation> {
        observations
            .iter()
            .map(|o| {
                let first: Vec<_> = o.rows.iter().map(forward).collect();
                let mut logits = first.clone();
                for (i, a) in o.rows.iter().enumerate().filter(|(_, r)| r[6] > 0.) {
                    let next = o
                        .rows
                        .iter()
                        .enumerate()
                        .filter(|(_, b)| b[6] > 0. && a[6] != b[6] && a[3] + b[3] <= a[7])
                        .map(|(j, _)| first[j])
                        .fold(0f32, f32::max);
                    logits[i] += 0.35 * next;
                }
                let (hp, max_hp) = health(o);
                Evaluation {
                    logits,
                    value: hp as f32 / max_hp.max(1) as f32,
                }
            })
            .collect()
    }
}
