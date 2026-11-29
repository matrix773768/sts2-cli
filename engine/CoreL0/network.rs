use super::encode::Input;
const H: usize = 24;
pub struct Net {
    w: Vec<f32>,
}
fn linear(w: &[f32], x: &[f32], n: usize, relu: bool) -> Vec<f32> {
    let (m, b) = w.split_at(n * x.len());
    m.chunks_exact(x.len())
        .zip(b)
        .map(|(r, b)| {
            let y = r.iter().zip(x).fold(*b, |s, (a, v)| s + a * v);
            if relu {
                y.max(0.)
            } else {
                y
            }
        })
        .collect()
}
impl Net {
    pub fn load(path: &str) -> Self {
        let bytes = std::fs::read(path).unwrap();
        let w = bytes
            .chunks_exact(4)
            .map(|x| f32::from_le_bytes(x.try_into().unwrap()))
            .collect::<Vec<_>>();
        assert_eq!(
            w.len(),
            2048 * H + (H + 32) * H + (2 * H + 1) * H + (4 * H + 1) * H + 2 * (H + 1)
        );
        Self { w }
    }
    pub fn forward(&self, i: &Input) -> (Vec<f32>, f32) {
        let (emb, w) = self.w.split_at(2048 * H);
        let (enc, w) = w.split_at((H + 32) * H);
        let (state, w) = w.split_at((2 * H + 1) * H);
        let (policy, w) = w.split_at((4 * H + 1) * H);
        let (logit, value) = w.split_at(H + 1);
        let ents: Vec<_> = i
            .rows
            .iter()
            .map(|r| {
                let k = r[0] as usize * H;
                linear(enc, &[&emb[k..k + H], &r[1..]].concat(), H, true)
            })
            .collect();
        let mut pool = [0.; H];
        for e in &ents[..i.state_len] {
            for (p, v) in pool.iter_mut().zip(e) {
                *p += v;
            }
        }
        for p in &mut pool {
            *p /= i.state_len as f32;
        }
        let s = linear(state, &[ents[0].as_slice(), &pool].concat(), H, true);
        let logits = i
            .actions
            .iter()
            .map(|[a, c, t]| {
                let h = linear(
                    policy,
                    &[s.as_slice(), &ents[*a], &ents[*c], &ents[*t]].concat(),
                    H,
                    true,
                );
                linear(logit, &h, 1, false)[0]
            })
            .collect();
        (logits, linear(value, &s, 1, false)[0])
    }
}
