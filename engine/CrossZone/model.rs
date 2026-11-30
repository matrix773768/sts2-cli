use super::graph::{Graph, Rules};
use crate::entity_network::{
    model::{Model, Prediction, H},
    prepare::{Features, Packed},
};
use std::{fs, path::Path};
type Row = [f32; H];
#[derive(Default)]
pub struct Scratch {
    result: Vec<[f32; 16]>,
    logits: Vec<f32>,
    hub: Vec<Row>,
    count: Vec<f32>,
    sum: Vec<Row>,
    degree: Vec<usize>,
}
pub struct Cross {
    base: Model,
    gain: Vec<Row>,
    bias: Vec<Row>,
    scale: f32,
}
impl Cross {
    pub fn load(base: &Path, extra: &Path, f: &Features, r: &Rules) -> Self {
        let bytes = fs::read(extra).unwrap();
        assert_eq!(&bytes[..8], b"REP3B001");
        assert_eq!(&bytes[8..72], Rules::KEY.as_bytes());
        let mut iter = bytes[72..]
            .chunks_exact(4)
            .map(|x| f32::from_le_bytes(x.try_into().unwrap()));
        let mut rows = || {
            (0..2 * r.names.len())
                .map(|_| std::array::from_fn(|_| iter.next().unwrap()))
                .collect()
        };
        let gain = rows();
        let bias = rows();
        let scale = iter.next().unwrap();
        assert!(iter.next().is_none());
        Self {
            base: Model::load(base, f),
            gain,
            bias,
            scale,
        }
    }
    fn free(&self, x: &mut [Row], focus: &[u32]) {
        self.free_into(x, focus, &mut Scratch::default())
    }
    fn free_into(&self, x: &mut [Row], focus: &[u32], scratch: &mut Scratch) {
        let result = &mut scratch.result;
        result.clear();
        result.resize(focus.len(), [0.; 16]);
        let logits = &mut scratch.logits;
        logits.resize(focus.len(), 0.);
        for (i, &q) in focus.iter().enumerate() {
            for (j, &k) in focus.iter().enumerate() {
                logits[j] = (0..16)
                    .map(|h| x[q as usize][h] * x[k as usize][h])
                    .sum::<f32>()
                    * self.scale
                    * 0.25;
            }
            let max = logits.iter().copied().fold(f32::NEG_INFINITY, f32::max);
            let mut sum = 0.;
            for l in logits.iter_mut() {
                *l = (*l - max).exp();
                sum += *l
            }
            for (j, &k) in focus.iter().enumerate() {
                for h in 0..16 {
                    result[i][h] += logits[j] / sum * x[k as usize][h]
                }
            }
        }
        for (i, &q) in focus.iter().enumerate() {
            for h in 0..16 {
                x[q as usize][h] += 0.5 * result[i][h]
            }
        }
    }
    pub fn propagate(&self, x: &mut [Row], g: &Graph) {
        self.propagate_into(x, g, &mut Scratch::default())
    }
    fn propagate_into(&self, x: &mut [Row], g: &Graph, scratch: &mut Scratch) {
        let hub = &mut scratch.hub;
        hub.clear();
        hub.resize(g.kinds.len(), [0.; H]);
        let count = &mut scratch.count;
        count.clear();
        count.resize(hub.len(), 0.);
        for &[s, k, c] in &g.send {
            let k = k as usize;
            count[k] += c as f32;
            for h in 0..H {
                hub[k][h] += c as f32 * x[s as usize][h]
            }
        }
        for (i, &kind) in g.kinds.iter().enumerate() {
            for h in 0..H {
                hub[i][h] = (hub[i][h] / count[i] * self.gain[kind as usize][h]
                    + self.bias[kind as usize][h])
                    .tanh();
            }
        }
        let sum = &mut scratch.sum;
        sum.clear();
        sum.resize(x.len(), [0.; H]);
        let degree = &mut scratch.degree;
        degree.clear();
        degree.resize(x.len(), 0);
        for &[d, k] in &g.recv {
            degree[d as usize] += 1;
            for h in 0..H {
                sum[d as usize][h] += hub[k as usize][h]
            }
        }
        for (i, &d) in degree.iter().enumerate() {
            if d > 0 {
                for h in 0..H {
                    x[i][h] += 0.5 * sum[i][h] / (d as f32).sqrt()
                }
            }
        }
    }
    pub fn forward(&self, p: &Packed, f: &Features, g: &Graph, rounds: usize) -> Prediction {
        let hidden = self.base.encode_with(p, f, |rows| {
            self.free(rows, &p.focus);
            for _ in 0..rounds {
                self.propagate(rows, g)
            }
        });
        self.base.score(p, &hidden)
    }
    pub fn base(&self) -> &Model {
        &self.base
    }
    pub fn interact_into(
        &self,
        rows: &mut [Row],
        p: &Packed,
        g: &Graph,
        rounds: usize,
        s: &mut Scratch,
    ) {
        self.free_into(rows, &p.focus, s);
        for _ in 0..rounds {
            self.propagate_into(rows, g, s)
        }
    }
}
