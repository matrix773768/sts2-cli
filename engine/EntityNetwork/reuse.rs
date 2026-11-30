//! Exact inference reuse for frozen B, including the base encoder of C+.
use super::*;
use std::collections::HashMap;

#[derive(Default)]
struct Slot {
    ids: Vec<u16>,
    weights: Vec<f32>,
    form: u16,
    raw: Row,
    input: Option<Row>,
    output: Row,
}
#[derive(Default)]
struct Pool {
    rows: Vec<Row>,
    sum: Row,
}
#[derive(Default, Clone, Copy)]
pub struct Counts {
    pub raw: usize,
    pub dense: usize,
    pub total: usize,
    pub groups: usize,
    pub prefixes: usize,
}
pub struct Reuse<'a> {
    model: &'a Model,
    slots: Vec<Slot>,
    prefixes: HashMap<(u16, [u16; 3]), Row>,
    messages: Vec<Row>,
    degree: Vec<usize>,
    hidden: Hidden,
    pools: [Pool; 2],
    pub hits: Counts,
    pub time_pools: bool,
    pub pool_measurements: [Option<(bool, u64)>; 2],
}
impl<'a> Reuse<'a> {
    pub fn new(model: &'a Model) -> Self {
        assert_eq!(model.mode, 1, "requires B or the B encoder of C+");
        Self {
            model,
            slots: vec![],
            prefixes: HashMap::new(),
            messages: vec![],
            degree: vec![],
            hidden: Hidden {
                rows: vec![],
                context: [0.; H],
            },
            pools: Default::default(),
            hits: Counts::default(),
            time_pools: false,
            pool_measurements: [None; 2],
        }
    }
    pub fn encode(
        &mut self,
        p: &Packed,
        deck_receives: bool,
        interact: impl FnOnce(&mut [Row]),
    ) -> &Hidden {
        let n = p.groups.len();
        let m = self.model;
        self.hits = Counts {
            total: n,
            ..Counts::default()
        };
        self.slots.resize_with(p.ends.len(), Slot::default);
        self.hidden.rows.clear();
        let mut start = 0;
        for (i, &end) in p.ends.iter().enumerate() {
            let ids = &p.ids[start..end as usize];
            let w = &p.weights[start..end as usize];
            start = end as usize;
            let form = p.static_rows.get(i).copied().unwrap_or(0);
            let slot = &mut self.slots[i];
            if slot.form == form && ids == slot.ids && w == slot.weights {
                self.hits.raw += usize::from(i < n);
            } else {
                let (mut x, offset) = if i < n {
                    let key = (form, [ids[0], ids[1], ids[2]]);
                    if self.prefixes.len() > 8192 {
                        self.prefixes.clear()
                    }
                    let cached = self.prefixes.entry(key);
                    self.hits.prefixes += usize::from(matches!(
                        &cached,
                        std::collections::hash_map::Entry::Occupied(_)
                    ));
                    let cached = cached.or_insert_with(|| {
                        let mut r = m.cache[form as usize];
                        for &id in &ids[..3] {
                            add(&mut r, &m.emb[id as usize], 1.)
                        }
                        r
                    });
                    (*cached, 3)
                } else {
                    ([0.; H], 0)
                };
                for j in offset..ids.len() {
                    add(&mut x, &m.emb[ids[j] as usize], w[j])
                }
                slot.ids.clear();
                slot.ids.extend_from_slice(ids);
                slot.weights.clear();
                slot.weights.extend_from_slice(w);
                slot.raw = x;
                slot.form = form;
            }
            self.hidden.rows.push(slot.raw);
        }
        self.messages.clear();
        self.messages.resize(n, [0.; H]);
        self.degree.clear();
        self.degree.resize(n, 0);
        for &[s, d] in &p.links {
            add(
                &mut self.messages[d as usize],
                &self.hidden.rows[s as usize],
                1.,
            );
            self.degree[d as usize] += 1;
        }
        for i in 0..n {
            let slot = &mut self.slots[i];
            let mut x = slot.raw;
            let norm = 1. / self.degree[i].max(1) as f32;
            for j in 0..H {
                x[j] += self.messages[i][j] * m.parent[j] * norm
            }
            if slot.input.as_ref() == Some(&x) {
                self.hits.dense += 1
            } else {
                slot.output = linear(&x, &m.enc, &m.eb);
                slot.input = Some(x)
            }
            self.hidden.rows[i] = slot.output;
        }
        interact(&mut self.hidden.rows[..n]);
        let mut sums = [[0.; H]; GROUPS];
        let mut counts = [0usize; GROUPS];
        for (i, &group) in p.groups.iter().enumerate() {
            let g = group as usize;
            counts[g] += 1;
            if (g != 1 && g != 2) || (g == 1 && deck_receives) {
                add(&mut sums[g], &self.hidden.rows[i], 1.)
            }
        }
        for g in [1usize, 2] {
            self.pool_measurements[g - 1] = None;
            // Free attention excludes both groups. A reward/shop graph can write to deck rows.
            if g == 1 && deck_receives {
                continue;
            }
            let pool = &mut self.pools[g - 1];
            let start = self.time_pools.then(std::time::Instant::now);
            let current = || {
                p.groups
                    .iter()
                    .zip(&self.hidden.rows)
                    .filter_map(|(&k, v)| (k as usize == g).then_some(v))
            };
            let hit = pool.rows.len() == counts[g] && pool.rows.iter().eq(current());
            if hit {
                self.hits.groups += 1
            } else {
                pool.rows.clear();
                pool.sum = [0.; H];
                for row in current() {
                    pool.rows.push(*row);
                    add(&mut pool.sum, row, 1.)
                }
            }
            sums[g] = pool.sum;
            if let Some(t) = start {
                self.pool_measurements[g - 1] = Some((hit, t.elapsed().as_nanos() as u64))
            }
        }
        let mut ctx = [0.; H];
        for g in 0..GROUPS {
            let norm = 1. / (counts[g].max(1) as f32).sqrt();
            for j in 0..H {
                ctx[j] += sums[g][j] * m.groups[g][j] * norm
            }
        }
        self.hidden.context = ctx.map(f32::tanh);
        &self.hidden
    }
}
