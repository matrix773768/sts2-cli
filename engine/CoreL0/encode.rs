use spire_engine::public::{Board, CardFact, RunFacts};
use sts2_core::Action;

pub type Row = [f32; 32];
pub struct Input {
    pub rows: Vec<Row>,
    pub state_len: usize,
    pub actions: Vec<[usize; 3]>,
}
fn hash(s: &str) -> u32 {
    s.bytes()
        .fold(2166136261u32, |a, b| (a ^ b as u32).wrapping_mul(16777619))
}
fn row(zone: usize, id: &str) -> Row {
    let mut x = [0.; 32];
    x[0] = (hash(id) % 2048) as f32;
    x[1 + zone] = 1.;
    x
}
fn tag(x: &mut Row, label: &str) {
    let h = hash(label);
    x[26 + (h % 6) as usize] += if h & 128 == 0 { 1. } else { -1. };
}
fn card(c: &CardFact, zone: usize, pos: usize, count: usize) -> Row {
    let mut x = row(zone, &c.kind);
    x[15..25].copy_from_slice(&[
        c.level as f32,
        c.cost as f32 / 3.,
        c.damage as f32 / 10.,
        c.block as f32 / 10.,
        pos as f32 / 10.,
        count as f32,
        c.base_cost as f32 / 3.,
        c.replay as f32,
        c.cost_modifiers.len() as f32,
        c.variables.len() as f32,
    ]);
    for t in [&c.card_type, &c.target, &c.keywords, &c.tags, &c.affliction] {
        tag(&mut x, t);
    }
    for (k, v) in c.variables.iter().chain(&c.enchantments) {
        tag(&mut x, &format!("{k}/{v}"));
    }
    for m in &c.cost_modifiers {
        tag(&mut x, &format!("{m:?}"));
    }
    x
}
pub fn encode(b: &Board, r: &RunFacts, menu: &[Action]) -> Input {
    let mut ctx = row(0, "player");
    ctx[15..26].copy_from_slice(&[
        b.hp as f32 / 80.,
        b.max_hp as f32 / 80.,
        b.block as f32 / 20.,
        b.energy as f32 / 3.,
        b.turn as f32 / 10.,
        r.act as f32,
        r.floor as f32 / 50.,
        b.gold as f32 / 100.,
        b.max_energy as f32 / 3.,
        b.stars as f32,
        b.round as f32 / 10.,
    ]);
    let mut rows = vec![ctx, [0.; 32]];
    let hand = rows.len();
    for (z, pile) in [&b.hand, &b.top, &b.bottom, &b.discard, &b.exhaust, &b.play]
        .iter()
        .enumerate()
    {
        for (i, c) in pile.iter().enumerate() {
            rows.push(card(c, z + 1, i, 1));
        }
    }
    for (c, n) in &b.bag {
        rows.push(card(c, 7, 0, *n));
    }
    let enemy = rows.len();
    for e in &b.enemies {
        let mut x = row(8, &e.kind);
        let (d, h) = e.attack.unwrap_or_default();
        x[15..23].copy_from_slice(&[
            e.hp as f32 / 40.,
            e.max_hp as f32 / 40.,
            e.block as f32 / 10.,
            d as f32 / 10.,
            h as f32,
            e.attack.is_some() as u8 as f32,
            e.consecutive as f32,
            e.intent.is_some() as u8 as f32,
        ]);
        for t in e.visible_intents.iter().chain(&e.intent) {
            tag(&mut x, t);
        }
        if let Some(t) = &e.previous_intent {
            tag(&mut x, &format!("prev/{t}"));
        }
        for (k, v) in &e.powers {
            tag(&mut x, &format!("{k}/{v}"));
        }
        rows.push(x);
    }
    for (k, v) in &b.powers {
        let mut x = row(9, k);
        x[15] = *v as f32 / 5.;
        rows.push(x);
    }
    for (k, v) in &b.relics {
        let mut x = row(10, k);
        x[15] = v.unwrap_or_default() as f32 / 5.;
        x[16] = v.is_some() as u8 as f32;
        rows.push(x);
    }
    let belt = rows.len();
    for (i, p) in b.potions.iter().enumerate() {
        let mut x = row(11, p);
        x[15] = b.potion_slots.get(i).map_or(-1., |s| *s as f32);
        rows.push(x);
    }
    let choices = rows.len();
    if let Some(q) = &b.choice {
        for (i, (id, up, c, src)) in q.options.iter().enumerate() {
            let mut x = c
                .as_ref()
                .map_or_else(|| row(12, id), |c| card(c, 12, i, 1));
            x[15] = *up as u8 as f32;
            tag(&mut x, &q.kind);
            tag(&mut x, src.as_deref().unwrap_or("missing"));
            x[25] = q.picked.contains(&(i as u8)) as u8 as f32;
            rows.push(x);
        }
        let mut x = row(12, &q.kind);
        x[15..18].copy_from_slice(&[q.min as f32, q.max as f32, q.skip as u8 as f32]);
        rows.push(x);
    }
    let state_len = rows.len();
    let mut actions = vec![];
    for a in menu {
        let (x, source, target) = match a {
            Action::PlayCard { hand_index, target } => {
                (row(13, "play"), hand + *hand_index as usize, *target)
            }
            Action::EndTurn => (row(13, "end"), 1, None),
            Action::DrinkPotion {
                potion_slot,
                target,
            } => (row(13, "drink"), belt + *potion_slot as usize, *target),
            Action::UsePotion { slot, target } => {
                (row(13, "drink"), belt + *slot as usize, *target)
            }
            Action::ResolveChoice { selection } => {
                let mut x = row(13, "select");
                for &s in selection {
                    for j in 15..32 {
                        x[j] += rows[choices + s as usize][j];
                    }
                    tag(&mut x, &b.choice.as_ref().unwrap().options[s as usize].0);
                }
                (
                    x,
                    selection.first().map_or(1, |s| choices + *s as usize),
                    None,
                )
            }
            _ => panic!("unsupported solo legal action {a:?}"),
        };
        actions.push([rows.len(), source, target.map_or(1, |t| enemy + t as usize)]);
        rows.push(x);
    }
    for r in &mut rows {
        for x in &mut r[1..] {
            *x = x.clamp(-8., 8.);
        }
    }
    Input {
        rows,
        state_len,
        actions,
    }
}
