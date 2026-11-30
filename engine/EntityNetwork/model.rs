use super::prepare::{bias, Features, Packed, PREVIEW, TOKENS};
use std::{fs, path::Path};
pub const H: usize = 32;
pub const GROUPS: usize = 7;
#[path="reuse.rs"]
pub mod reuse;
type Row = [f32; H];
fn add(dst: &mut Row, src: &Row, scale: f32) {
    for j in 0..H {
        dst[j] += src[j] * scale
    }
}
fn dot(a: &[f32], b: &[f32]) -> f32 {
    a.iter().zip(b).map(|(x, y)| x * y).sum()
}
fn linear(x: &Row, w: &[Row], b: &Row) -> Row {
    let mut y = *b;
    for j in 0..H {
        add(&mut y, &w[j], x[j])
    }
    y.map(|v| v.tanh())
}
pub struct Model {
    mode: u8,
    emb: Vec<Row>,
    cache: Vec<Row>,
    enc: Vec<Row>,
    eb: Row,
    parent: Row,
    groups: Vec<Row>,
    actor: Vec<Row>,
    ab: Row,
    src: Row,
    tgt: Row,
    ctx: Row,
    menu: Row,
    heads: Vec<Row>,
    out: [f32; 5],
    att: [f32; 5],
}
pub struct Hidden {
    pub rows: Vec<Row>,
    pub context: Row,
}
pub struct Prediction {
    pub logits: Vec<f32>,
    pub prob: Vec<f32>,
    pub values: [f32; 2],
    pub aux: Vec<[f32; 2]>,
}
impl Model {
    /// File header identifies architecture, input schema revision and SHA-256 of its feature asset.
    pub fn load(path: &Path, f: &Features) -> Self {
        let bytes = fs::read(path).unwrap();
        assert_eq!(&bytes[..8], b"REP3A001");
        let mode = bytes[8];
        assert!(mode < 3);
        assert_eq!(&bytes[9..73], Features::ASSET_KEY.as_bytes());
        let raw = &bytes[73..];
        assert_eq!(raw.len() % 4, 0);
        let mut iter = raw
            .chunks_exact(4)
            .map(|b| f32::from_le_bytes(b.try_into().unwrap()));
        let mut row = || std::array::from_fn(|_| iter.next().expect("truncated weights"));
        let emb = (0..TOKENS).map(|_| row()).collect::<Vec<Row>>();
        let enc = (0..H).map(|_| row()).collect();
        let eb = row();
        let parent = row();
        let groups = (0..GROUPS).map(|_| row()).collect();
        let actor = (0..H).map(|_| row()).collect();
        let ab = row();
        let src = row();
        let tgt = row();
        let ctx = row();
        let menu = row();
        let heads = (0..5).map(|_| row()).collect();
        let out = std::array::from_fn(|_| iter.next().unwrap());
        let att = std::array::from_fn(|_| iter.next().unwrap());
        assert!(iter.next().is_none());
        let mut m = Self {
            mode,
            emb,
            cache: vec![],
            enc,
            eb,
            parent,
            groups,
            actor,
            ab,
            src,
            tgt,
            ctx,
            menu,
            heads,
            out,
            att,
        };
        m.rebuild(f);
        m
    }
    pub fn rebuild(&mut self, f: &Features) {
        self.cache.clear();
        if self.mode != 0 {
            self.cache.extend(f.rows.iter().map(|(tokens, _)| {
                let mut x = [0.; H];
                for &(id, w) in tokens {
                    add(&mut x, &self.emb[id as usize], w)
                }
                x
            }));
        }
    }
    pub fn encode(&self, p: &Packed, f: &Features) -> Hidden {
        self.encode_with(p, f, |_| {})
    }
    pub fn encode_with(&self, p: &Packed, f: &Features, interact: impl FnOnce(&mut [[f32; H]])) -> Hidden {
        let n = p.groups.len();
        let mut rows = Vec::with_capacity(p.ends.len());
        let mut start = 0;
        for (i, &end) in p.ends.iter().enumerate() {
            let mut x = if self.mode != 0 && i < n {
                self.cache[p.static_rows[i] as usize]
            } else {
                [0.; H]
            };
            for t in start..end as usize {
                let id = p.ids[t];
                if self.mode != 0 || id < PREVIEW {
                    add(&mut x, &self.emb[id as usize], p.weights[t])
                }
            }
            start = end as usize;
            rows.push(x)
        }
        let mut messages = vec![[0.; H]; n];
        let mut degree = vec![0u32; n];
        for &[src, dst] in &p.links {
            add(&mut messages[dst as usize], &rows[src as usize], 1.);
            degree[dst as usize] += 1
        }
        for i in 0..n {
            let norm = 1. / degree[i].max(1) as f32;
            let mut x = rows[i];
            for j in 0..H {
                x[j] += messages[i][j] * self.parent[j] * norm
            }
            rows[i] = linear(&x, &self.enc, &self.eb);
        }
        if self.mode == 2 {
            let mut updates = vec![[0.; H]; p.focus.len()];
            let mut scores = vec![0.; p.focus.len()];
            for (i, &r) in p.focus.iter().enumerate() {
                for head in 0..2 {
                    let h = head * 16;
                    let mut max = f32::NEG_INFINITY;
                    for (j, &s) in p.focus.iter().enumerate() {
                        let mask = bias(
                            f.rows[p.static_rows[r as usize] as usize].1,
                            f.rows[p.static_rows[s as usize] as usize].1,
                        );
                        let mut score =
                            dot(&rows[r as usize][h..h + 16], &rows[s as usize][h..h + 16])
                                * self.att[head]
                                * 0.25;
                        if head == 1 {
                            for bit in 0..3 {
                                if mask & (1 << bit) != 0 {
                                    score += self.att[2 + bit]
                                }
                            }
                        }
                        scores[j] = score;
                        max = max.max(score)
                    }
                    let mut denom = 0.;
                    for v in &mut scores {
                        *v = (*v - max).exp();
                        denom += *v
                    }
                    for (j, &s) in p.focus.iter().enumerate() {
                        let weight = 0.5 * scores[j] / denom;
                        for k in h..h + 16 {
                            updates[i][k] += weight * rows[s as usize][k]
                        }
                    }
                }
            }
            for (i, &r) in p.focus.iter().enumerate() {
                add(&mut rows[r as usize], &updates[i], 1.)
            }
        }
        interact(&mut rows[..n]);
        let mut pool = [[0.; H]; GROUPS];
        let mut counts = [0usize; GROUPS];
        for (i, &g) in p.groups.iter().enumerate() {
            add(&mut pool[g as usize], &rows[i], 1.);
            counts[g as usize] += 1
        }
        let mut context = [0.; H];
        for g in 0..GROUPS {
            let norm = 1. / (counts[g].max(1) as f32).sqrt();
            for j in 0..H {
                context[j] += pool[g][j] * self.groups[g][j] * norm
            }
        }
        Hidden {
            rows,
            context: context.map(|v| v.tanh()),
        }
    }
    pub fn score(&self, p: &Packed, h: &Hidden) -> Prediction {
        let mut pooled = [0.; H];
        let mut logits = Vec::with_capacity(p.actions.len());
        let mut aux = Vec::with_capacity(p.actions.len());
        for (i, &[s, t, _]) in p.actions.iter().enumerate() {
            let mut x = h.rows[p.groups.len() + i];
            for j in 0..H {
                x[j] += self.ctx[j] * h.context[j];
                if s >= 0 {
                    x[j] += self.src[j] * h.rows[s as usize][j]
                }
                if t >= 0 {
                    x[j] += self.tgt[j] * h.rows[t as usize][j]
                }
            }
            let a = linear(&x, &self.actor, &self.ab);
            add(&mut pooled, &a, 1.);
            logits.push(dot(&a, &self.heads[0]) + self.out[0]);
            aux.push(std::array::from_fn(|j| {
                dot(&a, &self.heads[j + 3]) + self.out[j + 3]
            }));
        }
        let norm = 1. / p.actions.len().max(1) as f32;
        let v: Row =
            std::array::from_fn(|j| (h.context[j] + pooled[j] * norm * self.menu[j]).tanh());
        let values = std::array::from_fn(|j| dot(&v, &self.heads[1 + j]) + self.out[1 + j]);
        let mut prob = logits.clone();
        let max = prob.iter().copied().fold(f32::NEG_INFINITY, f32::max);
        let mut total = 0.;
        for v in &mut prob {
            *v = (*v - max).exp();
            total += *v
        }
        for v in &mut prob {
            *v /= total
        }
        Prediction {
            logits,
            prob,
            values,
            aux,
        }
    }
    pub fn forward(&self, p: &Packed, f: &Features) -> Prediction {
        self.score(p, &self.encode(p, f))
    }
}
