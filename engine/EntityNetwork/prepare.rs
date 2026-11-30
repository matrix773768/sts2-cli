use crate::entity_input::{atom_text, Assets, Kind as K, Sample, Zone as Z, M};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

pub const MECH: u16 = 14000;
pub const TOKENS: usize = 14512;
pub const PREVIEW: u16 = 13990;
pub type StaticRow = (Vec<(u16, f32)>, [u32; 5]);
#[derive(Deserialize)]
struct AssetFile {
    version: String,
    source: String,
    vocab: Vec<String>,
    owners: BTreeMap<String, [StaticRow; 2]>,
}
pub struct Features {
    pub rows: Vec<StaticRow>,
    card: Vec<i32>,
    power: Vec<i32>,
}
impl Features {
    pub const ASSET_KEY: &'static str = include_str!("mechanism.sha256");
    pub fn frozen(a: &Assets) -> Self {
        let bytes = include_bytes!("mechanisms.json");
        let file: AssetFile = serde_json::from_slice(bytes).unwrap();
        assert_eq!(file.version, "rep/network-mechanisms-1");
        assert_eq!(
            file.source,
            "71b9ed5d22783694eb3e43a8b7dcde2e31f8c2db2558d7d577ec01745914d793"
        );
        assert!(file.vocab.len() + usize::from(MECH) <= TOKENS);
        let mut result = Self {
            rows: vec![(vec![], [0; 5])],
            card: vec![0; a.symbols.len()],
            power: vec![0; a.symbols.len()],
        };
        for (owner, forms) in file.owners {
            let id = owner.strip_prefix("power/").unwrap_or(&owner);
            let slot = a.symbols.binary_search_by(|s| s.as_str().cmp(id)).unwrap();
            let index = result.rows.len() as i32;
            if owner.starts_with("power/") {
                result.power[slot] = index
            } else {
                result.card[slot] = index
            }
            for (mut features, mask) in forms {
                for (t, w) in &mut features {
                    let label = &file.vocab[*t as usize];
                    if label.starts_with("operand/") {
                        *w /= 8.0
                    }
                    *w *= 0.2;
                    *t += MECH;
                }
                result.rows.push((features, mask));
            }
        }
        result
    }
}
#[derive(Default, Serialize, Clone, PartialEq)]
pub struct Packed {
    pub ids: Vec<u16>,
    pub weights: Vec<f32>,
    pub ends: Vec<u32>,
    pub groups: Vec<u8>,
    pub static_rows: Vec<u16>,
    pub links: Vec<[u32; 2]>,
    pub focus: Vec<u32>,
    pub actions: Vec<[i32; 3]>,
}
impl Packed {
    fn add(&mut self, id: u16, v: f32) {
        self.ids.push(id);
        self.weights.push(v)
    }
    fn done(&mut self) {
        self.ends.push(self.ids.len() as u32)
    }
    pub fn bytes(&self) -> usize {
        6 * self.ids.len()
            + 4 * self.ends.len()
            + 3 * self.groups.len()
            + 8 * self.links.len()
            + 4 * self.focus.len()
            + 12 * self.actions.len()
    }
}
fn hash(bytes: &[u8]) -> u32 {
    bytes.iter().fold(2166136261u32, |h, &b| {
        (h ^ u32::from(b)).wrapping_mul(16777619)
    })
}
fn category(atom: i32, a: &Assets, s: &Sample) -> u16 {
    if atom == M {
        return 6656;
    }
    if atom >= 0 {
        return atom.try_into().unwrap();
    }
    4608 + (hash(atom_text(atom, a, &s.text).unwrap().as_bytes()) % 2048) as u16
}
fn mix(field: u32, v: u32) -> u16 {
    10000
        + ((field.wrapping_mul(0x85ebca6b) ^ v.wrapping_mul(0x9e3779b9)).rotate_left(11) % 3980)
            as u16
}
fn group(z: i32, k: i32, par: Option<u8>) -> u8 {
    if z == Z::Other as i32 {
        return par.unwrap_or(0);
    }
    if z == Z::Deck as i32 {
        return 1;
    }
    if [Z::Map, Z::Route, Z::History]
        .iter()
        .any(|v| *v as i32 == z)
    {
        return 2;
    }
    if [Z::Enemy, Z::EnemyPower].iter().any(|v| *v as i32 == z) {
        return 4;
    }
    if z == Z::Hand as i32 || z == Z::PlayerPower as i32 || k == K::Player as i32 {
        return 3;
    }
    if [Z::Bag, Z::Top, Z::Bottom, Z::Discard, Z::Exhaust, Z::Play]
        .iter()
        .any(|v| *v as i32 == z)
    {
        return 5;
    }
    if z == Z::Run as i32
        || [Z::RunRelic, Z::RunPotion, Z::CombatRelic, Z::CombatPotion]
            .iter()
            .any(|v| *v as i32 == z)
    {
        return 0;
    }
    6
}
pub fn prepare(s: &Sample, a: &Assets, features: &Features) -> Packed {
    let mut p = Packed::default();
    prepare_into(&mut p, s, a, features);
    p
}
pub fn prepare_into(p: &mut Packed, s: &Sample, a: &Assets, features: &Features) {
    p.ids.clear();
    p.weights.clear();
    p.ends.clear();
    p.groups.clear();
    p.static_rows.clear();
    p.links.clear();
    p.focus.clear();
    p.actions.clear();
    let es = &s.entities;
    let map_start = es
        .iter()
        .position(|e| e.kind == K::MapNode as i32)
        .unwrap_or(0);
    for (i, e) in es.iter().enumerate() {
        let k = e.kind;
        let z = e.zone;
        let vals = &s.values[e.value_offset as usize..(e.value_offset + e.value_count) as usize];
        let parent = usize::try_from(e.parent).ok();
        let gr = group(z, k, parent.map(|j| p.groups[j]));
        p.groups.push(gr);
        if gr == 3 || gr == 4 || gr == 6 {
            p.focus.push(i as u32)
        }
        p.add(7000 + k as u16, 1.);
        p.add(7040 + z as u16, 1.);
        p.add(category(e.identity, a, s), 1.);
        if z != Z::Bag as i32 {
            p.add(mix(900 + z as u32, e.position as u32), 0.4)
        }
        if let Some(j) = parent {
            if es[j].kind != K::Run as i32 && es[j].kind != K::Player as i32 {
                p.links.push([i as u32, j as u32]);
                p.links.push([j as u32, i as u32]);
            }
        }
        let mut st = 0;
        if k == K::Card as i32 || k == K::Power as i32 {
            if e.identity >= 0 {
                st = if k == K::Power as i32 {
                    features.power[e.identity as usize]
                } else if vals[2] != M {
                    features.card[e.identity as usize]
                } else {
                    0
                };
                if st > 0 && k == K::Card as i32 && vals[2] > 0 {
                    st += 1
                }
            }
        }
        p.static_rows.push(st as u16);
        if st == 0 && (k == K::Card as i32 || k == K::Power as i32) {
            p.add(PREVIEW + 4, 1.);
        }
        // Enrich candidates and instances identically with the frozen printed form.
        if k == K::Card as i32 && vals[0] >= 0 && vals[2] != M {
            if let Some(Some(form)) = a.forms[vals[0] as usize].get(usize::from(vals[2] > 0)) {
                for (j, &v) in form.iter().enumerate() {
                    if j < 3 {
                        p.add(8100 + j as u16, v as f32 / 8.)
                    } else {
                        p.add(mix(1200 + j as u32, v as u32), 0.5)
                    }
                }
            }
        }
        for (j, &v) in vals.iter().enumerate() {
            if k == K::MapNode as i32 && j >= 2 {
                p.links.push([(map_start + v as usize) as u32, i as u32]);
                continue;
            }
            if k == K::Card as i32 && j == 0 {
                continue;
            }
            let field = k as u32 * 20 + j as u32;
            if k == K::Card as i32 && j >= 13 {
                let base = PREVIEW + (j as u16 - 13) * 2;
                if v != M {
                    p.add(base, 1.);
                    p.add(base + 1, v as f32 / 16.)
                }
                continue;
            }
            let ref_field =
                (k == K::Option as i32 && j == 2) || k == K::Selected as i32 || k == K::Pick as i32;
            if ref_field {
                if v != M {
                    p.links.push([v as u32, i as u32])
                }
                continue;
            }
            if v == M {
                p.add(9000 + field as u16, 1.);
                continue;
            }
            let atom = (k == K::Card as i32 && (8..=11).contains(&j))
                || (k == K::Enemy as i32 && (3..=4).contains(&j))
                || (k == K::Option as i32 && j == 1)
                || (k == K::EventOption as i32 && j == 0);
            let discrete = (k == K::Card as i32 && j == 12)
                || (k == K::Modifier as i32 && j == 1)
                || k == K::Potion as i32
                || (k == K::Reward as i32 && j == 0)
                || k == K::MapNode as i32
                || k == K::Route as i32;
            if atom || discrete {
                let code = if atom {
                    u32::from(category(v, a, s))
                } else {
                    v as u32
                };
                p.add(mix(field, code), 1.);
            } else {
                let abs = (v as f32).abs();
                let value = if abs <= 32. {
                    v as f32 / 8.
                } else {
                    (v as f32).signum() * (4. + (abs / 32.).ln())
                };
                p.add(7200 + field as u16, value);
            }
        }
        p.done();
    }
    for ac in &s.actions {
        p.add(7100 + ac.kind as u16, 1.);
        for (j, v) in [ac.arg0, ac.arg1].into_iter().enumerate() {
            p.add(mix(1450 + 2 * ac.kind as u32 + j as u32, v as u32), 0.5)
        }
        p.actions.push([ac.source, ac.target, ac.native_menu_index]);
        p.done();
    }
}
pub fn bias(a: [u32; 5], b: [u32; 5]) -> usize {
    usize::from(a[0] & b[1] != 0 || a[1] & b[0] != 0)
        | (usize::from(a[2] & b[3] != 0 || a[3] & b[2] != 0) << 1)
        | (usize::from((a[4] != 0 || b[4] != 0) && a[1] & b[1] != 0) << 2)
}
