//! Two interruptible hand operations. The selected copies are reserved until
//! confirm, with no intervening draw or legal card play.
use crate::*;
pub const REDRAW: u8 = 19;
pub const INSANITY: u8 = 20;
pub const SOURCE_ID: usize = 280;
pub const FREE_COPY: usize = 281;
pub const CHOSEN: usize = 282;
pub const TRIPLE_HIT: usize = 283;
pub const POST_PICK: usize = 284;
pub(crate) const DRINK_WAIT: usize = 354;
pub(crate) fn after_pick(s: &mut State) {
    if s.x[CHOICE] == 0 && core::mem::take(&mut s.x[DRINK_WAIT]) != 0 {
        s.x[TRINKET_END] += 3;
        s.x[STR] += 3
    }
}
pub(crate) fn touchable(g: &Game, s: &State, k: usize) -> bool {
    let c = g.cards[k];
    count(s.h, k) > 0
        && c.energy > 0
        && !matches!(
            c.kind,
            WIND | CASCADE | VOLLEY | INJURY | 3 | 33 | 36 | 53 | INFECTION
        )
}
pub(crate) fn change_price(g: &Game, z: &mut State, j: usize) {
    assert!(g.n < TYPES && z.x[SOURCE_ID] == 0);
    take(&mut z.h, j);
    add(&mut z.h, g.n);
    if has_strike(*z, j) {
        z.x[STRIKE_MASK + g.n / 8] |= 1 << (g.n % 8)
    }
    z.x[GLYPH + g.n] = z.x[GLYPH + j];
    z.x[SOURCE_ID] = j as u8 + 1;
    z.x[FREE_COPY] = g.n as u8 + 1;
    z.x[CHOICE] = 0
}
pub(crate) fn begin_touch(g: &Game, z: &mut State) {
    let mut width = 0;
    let mut item = 0;
    for k in 0..g.n {
        if touchable(g, z, k) {
            width += count(z.h, k);
            item = k
        }
    }
    if width == 1 {
        change_price(g, z, item)
    } else if width > 1 {
        z.x[CHOICE] = INSANITY
    }
}
pub(crate) fn replace_hand(o: &mut Move, act: u8) {
    let s = &mut o.state;
    if act != 81 {
        let j = act as usize - 65;
        take(&mut s.h, j);
        add(&mut s.r, j);
        s.x[CHOSEN] += 1
    }
    if act == 81 || s.h == 0 {
        s.x[CHOICE] = 0;
        let dmg = core::mem::take(&mut s.x[POST_PICK]);
        if dmg != 0 {
            for j in 0..5 {
                s.hit(j, dmg)
            }
        }
        let n = core::mem::take(&mut s.x[CHOSEN]);
        if s.x[NO_DRAW] == 0 {
            o.draw = n
        }
    }
}
