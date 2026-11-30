use crate::entity_input::{Kind, Sample, Zone};
use crate::entity_network::prepare::{Features, Packed};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

#[derive(Deserialize)]
pub struct Ports {
    send: Vec<u16>,
    receive: Vec<u16>,
    enemy: bool,
}
#[derive(Deserialize)]
struct Document {
    base: String,
    names: Vec<String>,
    forms: BTreeMap<String, [Ports; 2]>,
}
pub struct Rules {
    pub names: Vec<String>,
    forms: Vec<Option<Ports>>,
    damage: Vec<bool>,
    apply: Vec<bool>,
    access: Vec<Option<u16>>,
    acquire: u16,
    next: u16,
    current: u16,
    potential: u16,
}
impl Rules {
    pub const KEY: &'static str = include_str!("relations.sha256");
    pub fn load() -> Self {
        let doc: Document = serde_json::from_slice(include_bytes!("relations.json")).unwrap();
        assert_eq!(doc.base, Features::ASSET_KEY);
        let index = |name: &str| doc.names.iter().position(|s| s == name).unwrap() as u16;
        let mut access = vec![None; Zone::Other as usize + 1];
        for (z, name) in [
            (Zone::Hand, "hand"),
            (Zone::Discard, "discard"),
            (Zone::Top, "top"),
            (Zone::Bottom, "bottom"),
            (Zone::Bag, "bag"),
            (Zone::Exhaust, "exhaust"),
            (Zone::Play, "play"),
        ] {
            access[z as usize] = Some(index(&format!("access/{name}")));
        }
        let mut forms = vec![None];
        for pair in doc.forms.into_values() {
            forms.extend(pair.into_iter().map(Some));
        }
        Self {
            acquire: index("acquire/deck"),
            next: index("access/next_top"),
            current: index("availability/current"),
            potential: index("availability/potential"),
            damage: doc
                .names
                .iter()
                .map(|n| n.ends_with("/damage_pipeline"))
                .collect(),
            apply: doc.names.iter().map(|n| n.starts_with("apply/")).collect(),
            names: doc.names,
            forms,
            access,
        }
    }
}
#[derive(Default, Serialize, Clone, PartialEq)]
pub struct Graph {
    pub kinds: Vec<u16>,
    // [entity, local hub, multiplicity]. No hidden pile positions.
    pub send: Vec<[u32; 3]>,
    pub recv: Vec<[u32; 2]>,
}
#[derive(Default)]
struct Channel {
    send: Vec<(u32, u32)>,
    recv: Vec<u32>,
}
impl Graph {
    pub fn build(s: &Sample, p: &Packed, r: &Rules) -> Self {
        let mut channels: BTreeMap<(u16, i32), Channel> = BTreeMap::new();
        let combat = s.entities.iter().any(|e| e.kind == Kind::Player as i32);
        let enemies: Vec<_> = s
            .entities
            .iter()
            .enumerate()
            .filter(|(_, e)| e.kind == Kind::Enemy as i32)
            .map(|(i, _)| i as i32)
            .collect();
        for (i, e) in s.entities.iter().enumerate() {
            if e.kind == Kind::Player as i32 {
                channels
                    .entry((r.current, -1))
                    .or_default()
                    .send
                    .push((i as u32, 1));
            }
            let power = e.kind == Kind::Power as i32;
            if !power && e.kind != Kind::Card as i32 {
                continue;
            }
            let deck = e.zone == Zone::Deck as i32;
            if deck && combat {
                continue;
            }
            let i32id = i as u32;
            let count = if e.zone == Zone::Bag as i32 {
                s.values[e.value_offset as usize + 1].max(1) as u32
            } else {
                1
            };
            let scope = if e.zone == Zone::EnemyPower as i32 {
                e.parent
            } else {
                -1
            };
            if let Some(key) = r.access[e.zone as usize] {
                channels
                    .entry((key, -1))
                    .or_default()
                    .send
                    .push((i32id, count));
            }
            if e.zone == Zone::Top as i32 && e.position == 0 {
                channels
                    .entry((r.next, -1))
                    .or_default()
                    .send
                    .push((i32id, 1));
            }
            if e.zone == Zone::Hand as i32
                && s.actions.iter().any(|a| {
                    a.kind == crate::entity_input::Verb::PlayCard as i32 && a.source == i as i32
                })
            {
                channels
                    .entry((r.current, -1))
                    .or_default()
                    .recv
                    .push(i32id);
            }
            if [Zone::Bag, Zone::Top, Zone::Bottom]
                .iter()
                .any(|z| e.zone == *z as i32)
            {
                channels
                    .entry((r.potential, -1))
                    .or_default()
                    .recv
                    .push(i32id);
            }
            if deck {
                channels
                    .entry((r.acquire, -1))
                    .or_default()
                    .send
                    .push((i32id, 1));
            }
            if !combat && !deck && !power {
                channels
                    .entry((r.acquire, -1))
                    .or_default()
                    .recv
                    .push(i32id);
            }
            let Some(port) = &r.forms[p.static_rows[i] as usize] else {
                continue;
            };
            let mut targets = None;
            for (produce, keys) in [(true, &port.send), (false, &port.receive)] {
                for &key in keys {
                    let damage = r.damage[key as usize];
                    let mut add = |owner| {
                        let ch = channels.entry((key, owner)).or_default();
                        if produce {
                            ch.send.push((i32id, count))
                        } else {
                            ch.recv.push(i32id)
                        }
                    };
                    // Damage modifiers and enemy-targeted applications bind only to the
                    // corresponding enemy, using exact menu targets for actionable sources.
                    let targeted =
                        !power && combat && ((port.enemy && r.apply[key as usize]) || damage);
                    if targeted {
                        let targeted_enemies = targets.get_or_insert_with(|| {
                            enemies
                                .iter()
                                .copied()
                                .filter(|&j| {
                                    s.actions
                                        .iter()
                                        .any(|a| a.source == i as i32 && a.target == j)
                                })
                                .collect::<Vec<_>>()
                        });
                        for &j in if targeted_enemies.is_empty() {
                            &enemies
                        } else {
                            targeted_enemies.as_slice()
                        } {
                            add(j)
                        }
                    }
                    if !targeted || damage {
                        add(scope)
                    }
                }
            }
        }
        let mut g = Self::default();
        for ((key, _owner), mut ch) in channels {
            ch.recv.sort_unstable();
            ch.recv.dedup();
            if ch.send.is_empty() || ch.recv.is_empty() {
                continue;
            }
            // Two separately typed directions: effect flow and context at the source.
            for reverse in [false, true] {
                let h = g.kinds.len() as u32;
                g.kinds.push(2 * key + u16::from(reverse));
                if reverse {
                    g.send.extend(ch.recv.iter().map(|&x| [x, h, 1]));
                    g.recv.extend(ch.send.iter().map(|&(x, _)| [x, h]));
                } else {
                    g.send.extend(ch.send.iter().map(|&(x, c)| [x, h, c]));
                    g.recv.extend(ch.recv.iter().map(|&x| [x, h]));
                }
            }
        }
        g
    }
}
