//! Only split a stack when the played copy's persistent damage changes.
//! Equal level, cost, marker and damage are observable-equivalent inside the
//! restricted domain. Counted draws retain the original physical weights.
use crate::*;
pub(crate) const BONUS: usize = 320;
pub(crate) const STACKS: usize = 336;
pub(crate) fn growth(s: &State, k: usize) -> u8 {
    s.x[if s.x[STACKS] != 0 { BONUS + k } else { RAMP }]
}
pub(crate) fn advance_instance(g: &Game, z: &mut State, k: usize, up: u8) -> usize {
    let gain = 5 + 5 * up;
    if z.x[STACKS] == 0 {
        z.x[RAMP] = z.x[RAMP].saturating_add(gain);
        return k;
    }
    let new = z.x[BONUS + k].saturating_add(gain);
    let busy = z.b | z.r | z.h;
    let mut vacant = None;
    let mut same = None;
    for i in 0..g.n {
        if g.cards[i].kind != 17 || g.cards[i].up != up {
            continue;
        }
        if count(busy, i) == 0 {
            z.x[BONUS + i] = 0;
            if vacant.is_none() {
                vacant = Some(i)
            }
        } else if z.x[BONUS + i] == new {
            same = Some(i)
        }
    }
    let j = same.or(vacant).expect("one slot for each physical copy");
    z.x[BONUS + j] = new;
    j
}
pub(crate) fn theft(y: &mut [u8; KEYS]) {
    if y[0] == 0 {
        return;
    }
    let mut purse = u16::from_le_bytes([y[WALLET], y[318]]);
    let mut taken = u16::from_le_bytes([y[TAKEN], y[319]]);
    let payment = purse.min(20);
    purse -= payment;
    taken += payment;
    [y[WALLET], y[318]] = purse.to_le_bytes();
    [y[TAKEN], y[319]] = taken.to_le_bytes();
}
#[test]
fn split_grow_and_coalesce() {
    let mut g = Game {
        n: 2,
        ..Game::default()
    };
    g.cards[0].kind = 17;
    g.cards[1] = g.cards[0];
    let mut z = State::default();
    z.x[STACKS] = 1;
    z.h = one(0);
    let k = advance_instance(&g, &mut z, 0, 0);
    assert_eq!(k, 1);
    assert_eq!((growth(&z, 0), growth(&z, 1)), (0, 5));
    z.h = 0;
    z.r = one(1);
    assert_eq!(advance_instance(&g, &mut z, 0, 0), 1);
    z.x[0] = 1;
    z.x[318] = 1;
    z.x[WALLET] = 8;
    for _ in 0..20 {
        theft(&mut z.x)
    }
    assert_eq!((z.x[WALLET], z.x[318], z.x[TAKEN], z.x[319]), (0, 0, 8, 1));
}

// Reserve a zero-growth class for a naturally generated copy or a full-hand
// grant returning from the temporary overflow slot. No private uid in the key.
pub(crate) fn fresh_growth(g: &Game, z: &mut State, limit: usize) -> usize {
    let busy = z.h | z.b | z.r;
    let mut empty = None;
    for i in 0..limit {
        if g.cards[i].kind != 17 || g.cards[i].up != 0 {
            continue;
        }
        if count(busy, i) == 0 {
            empty = Some(i)
        } else if z.x[BONUS + i] == 0 {
            return i;
        }
    }
    let i = empty.expect("preallocated generation growth slot");
    z.x[BONUS + i] = 0;
    i
}
