//! Public counters measured at the current player decision, never at a future draw.
use crate::*;
pub const INJURY: u8 = 130;
pub const WUPPY: usize = 168;
pub const CANDLE: usize = 169;
pub const CHANDELIER: usize = 170;
pub const WHEEL: usize = 171;
pub const WAR: usize = 172;
pub const ABACUS: usize = 349;
pub const FLAGON: usize = 350;
pub const CHEMICAL: usize = 346;
pub const LIGHTER: usize = 347;
pub const STICKS: usize = 348;
pub const SKILL_COUNT: usize = 173;
pub const NUNCHAKU: usize = 174;
pub const INIT_HELMET: usize = 175;
pub const WATCH: usize = 176;
pub const ICE: usize = 177;
pub const SHURIKEN: usize = 178;
pub const KUNAI: usize = 179;
pub const HOURGLASS: usize = 180;
pub const KUSA: usize = 181;
pub const PARRY: usize = 182;
pub const CALENDAR: usize = 183;
pub const NIB: usize = 184;
pub const BREAD: usize = 185;
pub const WAIT_RELIC: usize = 186;
// Per-class additive and once-only enchantment tags. A single modifier is
// admitted only when all instances of the class agree; single-use tags also
// require a unique live instance. Tags are part of every state key.
pub const GLYPH: usize = 196;
pub const ROD: usize = 220;
pub const REMNANT: usize = 221; // 1 + lost this round
pub const CLAY: usize = 222;
pub const CLAY_SHIELD: usize = 223;
pub const CLAMP: usize = 224;
pub const CLOAK: usize = 225;
pub const PIECE: usize = 226;
pub const RING: usize = 227; // 8 | attack | skill<<1 | power<<2
pub const SPINNER: usize = 228;
pub const TONGUE: usize = 229;
pub const RUINED: usize = 230;
pub const ASHES: usize = 231;
pub const EXPOSED_FIELDS: usize = KEYS;

fn tick(slot: &mut u8, period: u8) -> bool {
    if *slot == 0 {
        return false;
    }
    *slot = 1 + *slot % period;
    *slot == 1
}
fn due(slot: &mut u8) -> bool {
    if *slot == 0 {
        return false;
    }
    *slot -= 1;
    *slot == 0
}
pub(crate) fn prepare_relics(z: &mut State, c: Card, paid: u8) {
    if c.hit != 0 {
        tick(&mut z.x[NIB], 10);
    }
    if paid >= 2 && z.x[INIT_HELMET] != 0 {
        grant_block(z, 4, false, 1)
    }
    if z.x[WATCH] != 0 {
        z.x[WATCH] = (z.x[WATCH] + 1).min(5)
    }
    if c.hit > 0 && z.x[WAR] != 0 {
        z.x[WAR] = 2
    }
}
pub(crate) fn apply_glyph(m: &mut Move, k: usize) {
    let t = m.state.x[GLYPH + k];
    match t >> 4 {
        3 => {
            m.state.x[E] += t & 15;
            m.state.x[GLYPH + k] = 0
        }
        4 => {
            assert_eq!(m.state.x[FORK], 0);
            if m.state.x[NO_DRAW] == 0 {
                m.draw += t & 15
            }
            m.state.x[GLYPH + k] = 0
        }
        _ => (),
    }
}
pub(crate) fn glyph(s: &State, k: usize, kind: u8) -> u8 {
    let t = s.x[GLYPH + k];
    if t >> 4 == kind {
        t & 15
    } else {
        0
    }
}
pub(crate) fn finish_relics(z: &mut State, c: Card) {
    if z.x[RING] >= 8 && z.x[RING] != 15 {
        z.x[RING] |= if c.hit > 0 {
            1
        } else if skill(c) {
            2
        } else if persistent(c.kind) {
            4
        } else {
            0
        };
        if z.x[RING] == 15 {
            z.x[STR] += 1;
            z.x[DEX] += 1
        }
    }
    if skill(c) && tick(&mut z.x[SKILL_COUNT], 10) {
        grant_block(z, 7, false, 1)
    }
    if c.hit == 0 {
        return;
    }
    if tick(&mut z.x[NUNCHAKU], 10) {
        z.x[E] += 1
    }
    if tick(&mut z.x[KUNAI], 3) {
        z.x[DEX] += 1
    }
    if tick(&mut z.x[SHURIKEN], 3) {
        z.x[STR] += 1
    }
    if tick(&mut z.x[KUSA], 3) && !z.won() {
        let mut alive = (0..4).filter(|&j| z.x[loc(HP, j)] > 0);
        if let Some(j) = alive.next() {
            if alive.next().is_some() || z.x[FORK] != 0 {
                z.x[KUSA_WAIT] = 1
            } else {
                z.hit(j, 6)
            }
        }
    }
}
pub(crate) fn early_end(s: &mut State) {
    // In the pinned version this is a recyclable skill, and each live
    // counter detonates independently. The table admits one printed level.
    for _ in 0..s.x[BOMB_ONE] {
        for j in 0..5 {
            s.hit(j, s.x[BOMB_DAMAGE])
        }
    }
    s.x[BOMB_ONE] = s.x[BOMB_TWO];
    s.x[BOMB_TWO] = core::mem::take(&mut s.x[BOMB_TURNS]);
    if s.x[BOMB_ONE] == 0 && s.x[BOMB_TWO] == 0 {
        s.x[BOMB_DAMAGE] = 0
    }
    if s.x[FLAGON] != 0 && s.h == 0 {
        for j in 0..5 {
            s.hit(j, 20)
        }
    }
    healing_tick(s);
    if due(&mut s.x[CALENDAR]) {
        for j in 0..5 {
            s.hit(j, 52)
        }
    }
}
pub const KUSA_WAIT: usize = 286;
pub const SHIELD_FORK: u8 = 208;
fn living(s: &State, reverse: bool) -> Vec<usize> {
    let mut targets: Vec<_> = (0..4).filter(|&j| s.x[loc(HP, j)] > 0).collect();
    if reverse {
        targets.reverse()
    }
    targets
}
// The body may draw, exhaust or finish a volley first. Resolve the passive
// against the surviving targets of each of those outcomes, never a prior list.
pub(crate) fn after_third(g: &Game, mut m: Move, reverse: bool) -> (u64, Mass) {
    m.draw = core::mem::take(&mut m.state.x[KUSA_WAIT]) - 1;
    let (d, base) = branches(g, m, reverse);
    let mut parts = Vec::with_capacity(base.len());
    for (s, n) in base {
        let js = living(&s, reverse);
        if js.is_empty() || defeated(&s.x) {
            parts.push((n, 1, vec![(s, 1)]));
            continue;
        }
        let mut opts = vec![];
        for j in js {
            let mut z = s;
            z.hit(j, 6);
            finish_damage(g, s, &mut z);
            opts.push((z, 1))
        }
        parts.push((n, opts.len() as u64, opts));
    }
    assert_eq!(parts.iter().map(|x| x.0).sum::<u64>(), d);
    conditional(parts)
}
pub(crate) fn shield_branches(g: &Game, s: State, reverse: bool) -> (u64, Mass) {
    let mut parts = vec![];
    for j in living(&s, reverse) {
        let mut z = s;
        z.hit(j, 6);
        finish_damage(g, s, &mut z);
        let m = after_shield(g, z);
        let (d, mut rows) = branches(g, m, reverse);
        for (y, _) in &mut rows {
            assert_eq!(y.x[REFLECTED], 0);
            y.x[REFLECTED] = m.cost;
        }
        parts.push((1, d, rows));
    }
    conditional(parts)
}
pub(crate) fn enemy_boundary(s: &mut State) {
    if s.x[PARRY] != 0 && armor(&s.x) >= 10 {
        assert!((0..4).filter(|&j| s.x[loc(HP, j)] > 0).count() <= 1);
        if let Some(j) = (0..4).find(|&j| s.x[loc(HP, j)] > 0) {
            s.hit(j, 6)
        }
    }
}
pub(crate) fn retain_energy(y: &mut [u8; KEYS], draw: &mut u8) {
    y[E] = 3 + y[BREAD] + if y[ICE] != 0 { y[E] } else { 0 };
    if due(&mut y[CANDLE]) {
        y[E] += 2
    }
    if due(&mut y[CHANDELIER]) {
        y[E] += 3
    }
    if y[WAR] == 1 {
        y[E] += 1
    }
    y[WAR] = y[WAR].min(1);
    if y[WATCH] > 0 {
        if y[WATCH] <= 4 {
            *draw += 3
        }
        y[WATCH] = 1;
    }
    for k in [KUNAI, SHURIKEN, KUSA] {
        y[k] = y[k].min(1)
    }
}
pub(crate) fn before_hand(g: &Game, t: &mut State) {
    return_hatchet(t);
    t.x[RING] &= 8;
    t.x[REMNANT] = t.x[REMNANT].min(1);
    t.x[TONGUE] = t.x[TONGUE].min(1);
    let amount = core::mem::take(&mut t.x[CLAY_SHIELD]);
    if amount != 0 {
        grant_block(t, amount, false, 1)
    }
    if due(&mut t.x[WHEEL]) {
        grant_block(t, 18, false, 1)
    }
    if t.x[HOURGLASS] != 0 {
        if t.x[ROLL_PENDING] != 0 {
            t.x[LATE_PULSE] += 3;
            return;
        }
        for j in 0..5 {
            t.hit(j, 3)
        }
        collapse(g, t)
    }
}
