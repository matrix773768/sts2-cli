//! Four target-local slots. Poison pays before attacks, Doom checks a
//! threshold after the enemy side. Neither is Powdered Demise.
use crate::*;
pub const SNAKEBITE8: u8 = 200;
pub const VENOM8: u8 = 201;
pub const BLIGHT8: u8 = 202;
pub const DEBILITATE8: u8 = 203;
pub const POISON_T: usize = 356;
pub const DOOM_T: usize = 360;
pub const DEBIL_T: usize = 364;
pub(crate) fn afflict(g: &Game, s: &mut State, j: usize, slot: usize, n: u8) {
    if n == 0 || s.x[loc(HP, j)] == 0 {
        return;
    }
    assert!(j < 4);
    if matches!(g.enemy, 0 | 18) && s.x[GATE] > 0 {
        s.x[GATE] -= 1
    } else {
        if slot == DOOM_T {
            s.x[DID_DOOM] = 1
        }
        s.x[slot + j] += n
    }
}
pub(crate) fn tick_poison(g: &Game, s: &mut State) {
    let before = *s;
    for j in 0..4 {
        let hp = loc(HP, j);
        let n = s.x[POISON_T + j];
        if s.x[hp] != 0 && n != 0 {
            s.x[POISON_T + j] -= 1;
            let defend = loc(SHIELD, j);
            let guard = core::mem::take(&mut s.x[defend]);
            s.hit(j, n);
            if s.x[hp] != 0 {
                s.x[defend] = guard
            }
        }
    }
    finish_damage(g, before, s)
}
pub(crate) fn doom_end(g: &Game, s: &mut State) {
    let before = *s;
    for j in 0..4 {
        let hp = loc(HP, j);
        if s.x[hp] != 0 && s.x[hp] <= s.x[DOOM_T + j] {
            s.x[loc(SHIELD, j)] = 0;
            s.hit(j, 255)
        }
    }
    finish_damage(g, before, s)
}
pub(crate) fn vulnerability(s: &State, j: usize) -> u32 {
    if s.x[loc(VUL, j)] == 0 {
        return 4;
    }
    let delta = 2 + s.x[PAPER_PHROG] as u32 + s.x[CRUEL] as u32;
    4 + delta * if j < 4 && s.x[DEBIL_T + j] != 0 { 2 } else { 1 }
}
