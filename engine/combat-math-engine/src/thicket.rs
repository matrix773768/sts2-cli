//! Product of a Strangler and one or two slimes. Slots for two leaves
//! hold distinct action bits even when their printed stats coincide.
use crate::*;
pub const SMALL_MIX: u8 = 141;
pub const MEDIUM_TWIG: u8 = 142;
pub const MEDIUM_LEAF: u8 = 143;
pub const LEAF_BITE: usize = 278;
pub const LEAF_SLOTS: usize = 279;
pub(crate) fn grip_dead(g: &Game, t: &State) -> bool {
    match g.enemy {
        115 | SMALL_MIX => t.x[2] == 0,
        116 | MEDIUM_TWIG | MEDIUM_LEAF => t.x[1] == 0,
        _ => false,
    }
}
pub(crate) fn thicket_attack(i: u8, s: &State, j: usize) -> (u8, u8) {
    let phase = s.x[PH];
    let amount = if j == if i == SMALL_MIX { 2 } else { 1 } {
        [0, 8, 13][(phase % 3) as usize]
    } else if i == SMALL_MIX {
        if s.x[LEAF_SLOTS] & (1 << j) == 0 {
            5
        } else if s.x[LEAF_BITE] & (1 << j) == 0 {
            0
        } else {
            4
        }
    } else if phase < 3 {
        0
    } else if i == MEDIUM_LEAF {
        9
    } else {
        12
    };
    (amount, u8::from(amount > 0))
}
pub(crate) fn thicket_turn(g: &Game, s: &mut State, m: u8) -> u8 {
    let j = if g.enemy == SMALL_MIX { 2 } else { 1 };
    let x = &mut s.x;
    let mut strangler = 1;
    if x[j] != 0 {
        if m % 3 == 0 {
            x[GRIP] += 3;
            strangler = 6
        }
        if m % 3 == 1 {
            x[SHIELD + j] = 5
        }
    }
    let mut add_status = 0;
    let mut mask = strangler;
    if g.enemy == SMALL_MIX {
        for i in 0..2 {
            let bit = 1 << i;
            if x[i] != 0 && x[LEAF_SLOTS] & bit != 0 {
                if x[LEAF_BITE] & bit == 0 {
                    add_status += 1
                }
                x[LEAF_BITE] ^= bit
            }
        }
    } else if x[0] != 0 {
        if m < 3 {
            add_status = if g.enemy == MEDIUM_LEAF { 2 } else { 1 };
            mask = strangler << 3;
        } else if g.enemy == MEDIUM_TWIG && x[LEAF_M] == 0 {
            mask |= strangler << 3
        }
        x[LEAF_M] = m / 3;
    }
    x[PH] = 0;
    if add_status != 0 {
        let k = (0..g.n).find(|&a| g.cards[a].kind == 25).unwrap();
        for _ in 0..add_status {
            add(&mut s.r, k)
        }
    }
    mask
}
