use super::input::{Input, NUM};
use crate::{
    cross_zone::graph::{Graph, Rules},
    entity_network::{
        model::Prediction,
        prepare::{Features, Packed},
    },
};
use serde_json::Value;
use std::{fs, path::Path, time::Instant};
const H: usize = 64;
const M: usize = 16;
const RAW: usize = NUM + M;
const ROLE: usize = H + RAW;
const CTX: usize = 7 * (H + 1);
type Row = [f32; H];
// Valid for a single immutable model. All keys use values in the current
// observation, including the aggregate of the current parent/child inputs.
struct BaseSlot {
    id: u16,
    form: u16,
    cat: [f32; 32],
    num: [f32; NUM],
    independent: Row,
    residual_input: Option<Row>,
    correction: Row,
}
impl Default for BaseSlot {
    fn default() -> Self {
        Self {
            id: u16::MAX,
            form: 0,
            cat: [0.; 32],
            num: [0.; NUM],
            independent: [0.; H],
            residual_input: None,
            correction: [0.; H],
        }
    }
}
pub struct Session<'a> {
    net: &'a Net,
    slots: Vec<BaseSlot>,
}
impl<'a> Session<'a> {
    pub fn new(net: &'a Net) -> Self {
        Self { net, slots: vec![] }
    }
    pub fn profile(&mut self, p: &Packed, g: &Graph) -> (Prediction, Vec<Row>, [u64; 6]) {
        self.net.evaluate(p, g, Some(&mut self.slots))
    }
}
struct Weights {
    doc: Value,
    values: Vec<f32>,
}
impl Weights {
    fn get(&self, name: &str, shape: &[usize]) -> &[f32] {
        let desc = self.doc["tensors"][name].as_array().expect(name);
        assert!(
            desc[1..]
                .iter()
                .zip(shape)
                .all(|(d, &s)| d.as_u64() == Some(s as u64))
                && desc.len() == shape.len() + 1,
            "{name}"
        );
        let start = desc[0].as_u64().unwrap() as usize;
        &self.values[start..start + shape.iter().product::<usize>()]
    }
    fn rows<const N: usize>(&self, name: &str, n: usize) -> Vec<[f32; N]> {
        self.get(name, &[n, N])
            .chunks_exact(N)
            .map(|s| s.try_into().unwrap())
            .collect()
    }
}
struct Linear<const I: usize, const O: usize> {
    weight: Vec<[f32; O]>,
    bias: [f32; O],
}
impl<const I: usize, const O: usize> Linear<I, O> {
    fn load(w: &Weights, k: &str, bias: bool) -> Self {
        Self {
            weight: w.rows(&format!("{k}.weight"), I),
            bias: if bias {
                w.get(&format!("{k}.bias"), &[O]).try_into().unwrap()
            } else {
                [0.; O]
            },
        }
    }
    fn run(&self, x: &[f32; I]) -> [f32; O] {
        let mut y = self.bias;
        for (row, &v) in self.weight.iter().zip(x) {
            if v != 0. {
                for j in 0..O {
                    y[j] += row[j] * v
                }
            }
        }
        y
    }
}
fn concat<const O: usize>(parts: &[&[f32]]) -> [f32; O] {
    let mut v = [0.; O];
    let mut pos = 0;
    for p in parts {
        v[pos..pos + p.len()].copy_from_slice(p);
        pos += p.len()
    }
    assert_eq!(pos, O);
    v
}
fn add<const N: usize>(a: &mut [f32; N], b: &[f32; N], w: f32) {
    for j in 0..N {
        a[j] += b[j] * w
    }
}
pub struct Net {
    pub mode: String,
    pub rounds: usize,
    emb: Vec<[f32; 32]>,
    identity: Vec<Row>,
    mech: Vec<[f32; M]>,
    static_proj: Vec<Row>,
    cat: Linear<32, H>,
    num: Linear<NUM, H>,
    res: Linear<H, H>,
    parent: Row,
    ac0: Linear<CTX, 96>,
    ac1: Linear<96, H>,
    vc0: Linear<CTX, 96>,
    vc1: Linear<96, H>,
    action: Linear<32, 96>,
    src: Linear<ROLE, 96>,
    tgt: Linear<ROLE, 96>,
    global: Linear<H, 96>,
    actor: Linear<96, H>,
    logit: Linear<H, 1>,
    critic: Linear<{ 2 * H + RAW }, H>,
    value: Linear<H, 2>,
    gain: Vec<Row>,
    offset: Vec<Row>,
    scale: f32,
    port: Option<Linear<RAW, H>>,
    pub forms: Vec<[Option<f32>; 5]>,
    pub static_ns: u64,
}
impl Net {
    pub fn load(dir: &Path, f: &Features, r: &Rules) -> Self {
        let doc: Value =
            serde_json::from_slice(&fs::read(dir.join("capacity.json")).unwrap()).unwrap();
        assert_eq!(doc["version"], "rep/capacity-1");
        assert_eq!(doc["base"], Features::ASSET_KEY);
        assert_eq!(doc["graph"], Rules::KEY);
        assert_eq!(doc["input"], include_str!("input.sha256"));
        let bytes = fs::read(dir.join("capacity.bin")).unwrap();
        let mut crc = !0u32;
        for &b in &bytes {
            crc ^= b as u32;
            for _ in 0..8 {
                crc = (crc >> 1) ^ (0xedb88320 & 0u32.wrapping_sub(crc & 1))
            }
        }
        assert_eq!(doc["crc32"].as_u64(), Some((!crc) as u64));
        let mode = doc["mode"].as_str().unwrap().to_owned();
        assert!(["A2", "B2", "C+2"].contains(&mode.as_str()));
        let rounds = doc["rounds"].as_u64().unwrap() as usize;
        assert!((1..=2).contains(&rounds));
        let w = Weights {
            doc,
            values: bytes
                .chunks_exact(4)
                .map(|v| f32::from_le_bytes(v.try_into().unwrap()))
                .collect(),
        };
        let emb = w.rows("emb.weight", 13995);
        let id = Linear::<32, H>::load(&w, "ident", true);
        let mechanism = Linear::<M, H>::load(&w, "mechanism", false);
        let start = Instant::now();
        let identity = emb[..6657]
            .iter()
            .map(|v| id.run(v).map(f32::tanh))
            .collect();
        let mut mech = vec![[0.; M]; f.rows.len()];
        if mode != "A2" {
            let m = w.rows::<M>("memb.weight", 512);
            for (i, (feats, _)) in f.rows.iter().enumerate() {
                for &(t, w) in feats {
                    add(&mut mech[i], &m[t as usize - 14000], w)
                }
            }
        }
        let static_proj = mech.iter().map(|v| mechanism.run(v)).collect();
        let static_ns = start.elapsed().as_nanos() as u64;
        let plus = mode == "C+2";
        let k = 2 * r.names.len();
        macro_rules! l {
            ($n:literal,$b:expr) => {
                Linear::load(&w, $n, $b)
            };
        }
        Self {
            mode,
            rounds,
            emb,
            identity,
            mech,
            static_proj,
            static_ns,
            cat: l!("cat", false),
            num: l!("numerical", false),
            res: l!("residual", true),
            parent: w.get("parent", &[H]).try_into().unwrap(),
            ac0: l!("actor_ctx.0", true),
            ac1: l!("actor_ctx.2", true),
            vc0: l!("value_ctx.0", true),
            vc1: l!("value_ctx.2", true),
            action: l!("action", true),
            src: l!("source", false),
            tgt: l!("target", false),
            global: l!("global_action", false),
            actor: l!("actor", true),
            logit: l!("logit", true),
            critic: l!("critic", true),
            value: l!("value", true),
            gain: if plus { w.rows("gain", k) } else { vec![] },
            offset: if plus { w.rows("offset", k) } else { vec![] },
            scale: if plus {
                w.get("free_scale", &[1])[0]
            } else {
                0.
            },
            port: if plus { Some(l!("port", false)) } else { None },
            forms: serde_json::from_slice(include_bytes!("operands.json")).unwrap(),
        }
    }
    fn interact(&self, x: &mut [Row], raw: &[[f32; RAW]], p: &Packed, g: &Graph) {
        let Some(port) = &self.port else { return };
        let mut free = vec![[0.; 16]; p.focus.len()];
        let mut scores = vec![0.; p.focus.len()];
        for (i, &q) in p.focus.iter().enumerate() {
            for (j, &k) in p.focus.iter().enumerate() {
                scores[j] = (0..16)
                    .map(|h| x[q as usize][h] * x[k as usize][h])
                    .sum::<f32>()
                    * self.scale
                    * 0.25
            }
            let max = scores.iter().copied().fold(f32::NEG_INFINITY, f32::max);
            let mut sum = 0.;
            for s in &mut scores {
                *s = (*s - max).exp();
                sum += *s
            }
            for (j, &k) in p.focus.iter().enumerate() {
                for h in 0..16 {
                    free[i][h] += scores[j] / sum * x[k as usize][h]
                }
            }
        }
        for (i, &q) in p.focus.iter().enumerate() {
            for h in 0..16 {
                x[q as usize][h] += 0.5 * free[i][h]
            }
        }
        if g.kinds.is_empty() {
            return;
        }
        let direct: Vec<_> = raw.iter().map(|v| port.run(v)).collect();
        let mut hubs = vec![[0.; H]; g.kinds.len()];
        let mut mass = vec![0.; hubs.len()];
        let mut msgs = vec![[0.; H]; x.len()];
        let mut degree = vec![0usize; x.len()];
        for &[_, h, c] in &g.send {
            mass[h as usize] += c as f32
        }
        for &[e, _] in &g.recv {
            degree[e as usize] += 1
        }
        for _ in 0..self.rounds {
            hubs.fill([0.; H]);
            msgs.fill([0.; H]);
            for &[s, h, c] in &g.send {
                for j in 0..H {
                    hubs[h as usize][j] += (x[s as usize][j] + direct[s as usize][j]) * c as f32
                }
            }
            for (i, &k) in g.kinds.iter().enumerate() {
                for j in 0..H {
                    hubs[i][j] = (hubs[i][j] / mass[i] * self.gain[k as usize][j]
                        + self.offset[k as usize][j])
                        .tanh()
                }
            }
            for &[e, h] in &g.recv {
                add(&mut msgs[e as usize], &hubs[h as usize], 1.)
            }
            for (i, &d) in degree.iter().enumerate() {
                if d > 0 {
                    add(&mut x[i], &msgs[i], 0.5 / (d as f32).sqrt())
                }
            }
        }
    }
    pub fn forward(&self, p: &Packed, g: &Graph) -> Prediction {
        self.profile(p, g).0
    }
    pub fn profile(&self, p: &Packed, g: &Graph) -> (Prediction, Vec<Row>, [u64; 6]) {
        self.evaluate(p, g, None)
    }
    fn evaluate(
        &self,
        p: &Packed,
        g: &Graph,
        mut reuse: Option<&mut Vec<BaseSlot>>,
    ) -> (Prediction, Vec<Row>, [u64; 6]) {
        let mut ns = [0; 6];
        let mut t = Instant::now();
        let mut tick = |n: &mut u64| {
            *n = t.elapsed().as_nanos() as u64;
            t = Instant::now()
        };
        let input = Input::build(p, &self.forms, self.mode != "A2");
        tick(&mut ns[0]);
        let n = p.groups.len();
        let mut start = 0;
        let mut cats = Vec::with_capacity(p.ends.len());
        for &end in &input.ends {
            let mut cat = [0.; 32];
            for j in start..end {
                add(&mut cat, &self.emb[input.ids[j] as usize], input.weights[j])
            }
            start = end;
            cats.push(cat)
        }
        let mut x = Vec::with_capacity(n);
        let mut raw = Vec::with_capacity(n);
        let mut avg = [0.; RAW];
        if let Some(slots) = reuse.as_mut() {
            slots.resize_with(n, BaseSlot::default)
        }
        for i in 0..n {
            let form = p.static_rows[i] as usize;
            let project = || {
                let mut z = self.identity[input.id[i] as usize];
                add(&mut z, &self.cat.run(&cats[i]), 1.);
                add(&mut z, &self.num.run(&input.num[i]), 1.);
                add(&mut z, &self.static_proj[form], 1.);
                z.map(f32::tanh)
            };
            x.push(if let Some(slots) = reuse.as_mut() {
                let slot = &mut slots[i];
                if slot.id != input.id[i]
                    || slot.form != p.static_rows[i]
                    || slot.cat != cats[i]
                    || slot.num != input.num[i]
                {
                    slot.id = input.id[i];
                    slot.form = p.static_rows[i];
                    slot.cat = cats[i];
                    slot.num = input.num[i];
                    slot.independent = project();
                }
                slot.independent
            } else {
                project()
            });
            let v = concat(&[&input.num[i], &self.mech[form]]);
            add(&mut avg, &v, 1.);
            raw.push(v)
        }
        let mut msg = vec![[0.; H]; n];
        let mut deg = vec![0usize; n];
        for &[s, d] in &p.links {
            add(&mut msg[d as usize], &x[s as usize], 1.);
            deg[d as usize] += 1
        }
        for i in 0..n {
            let z = std::array::from_fn(|j| {
                x[i][j] + self.parent[j] * msg[i][j] / deg[i].max(1) as f32
            });
            let correction = if let Some(slots) = reuse.as_mut() {
                let slot = &mut slots[i];
                if slot.residual_input != Some(z) {
                    slot.correction = self.res.run(&z).map(f32::tanh);
                    slot.residual_input = Some(z)
                }
                slot.correction
            } else {
                self.res.run(&z).map(f32::tanh)
            };
            add(&mut x[i], &correction, 0.5)
        }
        tick(&mut ns[1]);
        self.interact(&mut x, &raw, p, g);
        tick(&mut ns[2]);
        let mut pooled = [0.; CTX];
        let mut counts = [0usize; 7];
        for (i, &g) in p.groups.iter().enumerate() {
            let g = g as usize;
            counts[g] += 1;
            for j in 0..H {
                pooled[g * (H + 1) + j] += x[i][j]
            }
        }
        for (g, &ct) in counts.iter().enumerate() {
            for j in 0..H {
                pooled[g * (H + 1) + j] /= (ct.max(1) as f32).sqrt()
            }
            pooled[g * (H + 1) + H] = (ct as f32).ln_1p()
        }
        let ac = self.global.run(
            &self
                .ac1
                .run(&self.ac0.run(&pooled).map(f32::tanh))
                .map(f32::tanh),
        );
        let vc = self
            .vc1
            .run(&self.vc0.run(&pooled).map(f32::tanh))
            .map(f32::tanh);
        tick(&mut ns[3]);
        let role = |i: usize| concat(&[&x[i], &raw[i]]);
        // Distinct menu roles are much fewer than all map, deck and combat rows.
        let mut sr = Roles::new(n);
        let mut tr = Roles::new(n);
        let mut menu = [0.; H];
        let mut logits = vec![];
        for (i, &[s, d, _]) in p.actions.iter().enumerate() {
            let mut z = self.action.run(&cats[n + i]);
            if let Ok(i) = usize::try_from(s) {
                add(&mut z, sr.get(i, || self.src.run(&role(i))), 1.)
            }
            if let Ok(i) = usize::try_from(d) {
                add(&mut z, tr.get(i, || self.tgt.run(&role(i))), 1.)
            }
            add(&mut z, &ac, 1.);
            let a = self.actor.run(&z.map(f32::tanh)).map(f32::tanh);
            add(&mut menu, &a, 1.);
            logits.push(self.logit.run(&a)[0]);
        }
        let max = logits.iter().copied().fold(f32::NEG_INFINITY, f32::max);
        let mut prob: Vec<_> = logits.iter().map(|v| (v - max).exp()).collect();
        let sum = prob.iter().sum::<f32>();
        for v in &mut prob {
            *v /= sum
        }
        tick(&mut ns[4]);
        for z in &mut menu {
            *z /= logits.len().max(1) as f32
        }
        for z in &mut avg {
            *z /= n.max(1) as f32
        }
        let values = self
            .value
            .run(&self.critic.run(&concat(&[&vc, &menu, &avg])).map(f32::tanh));
        tick(&mut ns[5]);
        (
            Prediction {
                logits,
                prob,
                values,
                aux: vec![],
            },
            x,
            ns,
        )
    }
}
struct Roles {
    indices: Vec<usize>,
    rows: Vec<[f32; 96]>,
}
impl Roles {
    fn new(n: usize) -> Self {
        Self {
            indices: vec![usize::MAX; n],
            rows: vec![],
        }
    }
    fn get(&mut self, i: usize, project: impl FnOnce() -> [f32; 96]) -> &[f32; 96] {
        if self.indices[i] == usize::MAX {
            self.indices[i] = self.rows.len();
            self.rows.push(project())
        }
        &self.rows[self.indices[i]]
    }
}
