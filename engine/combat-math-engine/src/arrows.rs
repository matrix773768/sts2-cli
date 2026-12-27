//! One-shot belt supplied by at least one Shoot-tagged card. Only an
//! effective attack from the player counts toward the three-hit return.
use crate::*;
pub const HOBBLE8: u8 = 204;
pub const BLOSSOM8: u8 = 205;
pub const HEAVY8: u8 = 206;
pub const RAIN8: u8 = 207;
pub const OMNI8: u8 = 208;
pub const LODGED: usize = 368;
pub const ARROW_TTL: usize = 369;
pub const STRETCH8: usize = 370;
pub(crate) fn retrieve(s: &mut State, j: usize) {
    if s.x[LODGED] == j as u8 + 1 {
        s.x[LODGED] = 0;
        s.x[ARROW_TTL] = 0
    }
}
pub(crate) fn hit_counter(s: &mut State, j: usize) {
    if s.x[LODGED] == j as u8 + 1 {
        s.x[ARROW_TTL] -= 1;
        if s.x[ARROW_TTL] == 0 {
            retrieve(s, j)
        }
    }
}
pub(crate) fn splash_and_stick(s: &mut State, j: usize, id: u8, hit: u8) {
    // Already includes the primary target's modifiers. Apply caps only on
    // the others. Their own armor still absorbs this damage.
    if matches!(id, OMNI8 | RAIN8) {
        for a in 0..4 {
            if a != j && s.x[loc(HP, a)] != 0 {
                s.hit(a, hit);
                hit_counter(s, a);
            }
        }
    }
    if id == BLOSSOM8 {
        s.x[STRETCH8] += hit
    }
    if id != OMNI8 && s.x[loc(HP, j)] != 0 {
        s.x[LODGED] = j as u8 + 1;
        s.x[ARROW_TTL] = 3;
    }
}
