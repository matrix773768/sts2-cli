use crate::entity_network::prepare::Packed;
pub const FIELDS: usize = 24;
pub const NUM: usize = 3 * FIELDS;
pub struct Input {
    pub ids: Vec<u16>,
    pub weights: Vec<f32>,
    pub ends: Vec<usize>,
    pub id: Vec<u16>,
    pub num: Vec<[f32; NUM]>,
}
fn discrete(k: u16, j: usize) -> bool {
    (k == 2 && (8..=12).contains(&j))
        || (k == 6 && (j == 3 || j == 4))
        || (k == 9 && (j == 1 || j == 2))
        || (k == 10 && j == 1)
        || [5, 13, 14, 21, 27].contains(&k)
        || ([16, 17].contains(&k) && j == 0)
}
impl Input {
    pub fn build(p: &Packed, forms: &[[Option<f32>; 5]], enhanced: bool) -> Self {
        let n = p.groups.len();
        let mut x = Self {
            ids: Vec::with_capacity(p.ids.len()),
            weights: Vec::with_capacity(p.ids.len()),
            ends: vec![],
            id: vec![],
            num: vec![[0.; NUM]; n],
        };
        let mut start = 0;
        let exhaust =
            10000 + ((1211u32.wrapping_mul(0x85ebca6b) ^ 0x9e3779b9).rotate_left(11) % 3980) as u16;
        for (i, &end) in p.ends.iter().enumerate() {
            let k = p.ids[start] - 7000;
            if i < n {
                x.id.push(p.ids[start + 2]);
                if k == 2 {
                    let v = &mut x.num[i];
                    for j in [15, 16, 17, 23] {
                        v[3 * j + 2] = 1.
                    }
                    if enhanced {
                        for j in 13..=22 {
                            v[j * 3 + 2] = 1.
                        }
                        for (j, amt) in forms[p.static_rows[i] as usize].iter().enumerate() {
                            if let Some(a) = amt {
                                let j = (j + 18) * 3;
                                v[j] = *a;
                                v[j + 1] = 1.
                            }
                        }
                    }
                }
            }
            for pos in start..end as usize {
                let t = p.ids[pos];
                let w = p.weights[pos];
                if i < n {
                    let v = &mut x.num[i];
                    if pos == start + 2 {
                        continue;
                    }
                    let value = match t {
                        7200..=7799 => Some(((t as usize - 7200) % 20, w)),
                        9000..=9599 => {
                            let j = (t as usize - 9000) % 20;
                            if !discrete(k, j) && j < 13 {
                                v[3 * j + 2] = 1.;
                                continue;
                            }
                            None
                        }
                        8100..=8102 => {
                            if t == 8100 {
                                v[69] = u8::from(p.ids[pos + 11] == exhaust) as f32;
                                v[70] = 1.
                            }
                            Some((15 + t as usize - 8100, w))
                        }
                        13990..=13993 => {
                            if enhanced && t % 2 == 1 {
                                Some((13 + (t as usize - 13990) / 2, w))
                            } else {
                                continue;
                            }
                        }
                        13994.. if !enhanced => continue,
                        _ => None,
                    };
                    if let Some((j, a)) = value {
                        if k == 2 && [3, 4, 15].contains(&j) && a < 0. {
                            let offset = if j == 15 { 16 } else { (j - 3) * 8 };
                            x.ids.push(6800 + offset as u16 + ((-a * 8.) as u16).min(7));
                            x.weights.push(1.);
                            v[j * 3 + 2] = 1.;
                        } else {
                            v[3 * j..3 * j + 3].copy_from_slice(&[a, 1., 1.])
                        }
                        continue;
                    }
                }
                x.ids.push(t);
                x.weights.push(w);
            }
            x.ends.push(x.ids.len());
            start = end as usize;
        }
        x
    }
}
