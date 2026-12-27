use crate::*;
pub(crate) fn shockwave(g: &Game, z: &mut State, n: u8) {
    for j in 0..5 {
        if z.x[loc(HP, j)] == 0 {
            continue;
        }
        for idx in [WEAK, VUL] {
            if matches!(g.enemy, 0 | 18) && z.x[GATE] > 0 {
                z.x[GATE] -= 1
            } else {
                z.x[loc(idx, j)] += n
            }
        }
    }
}

// Typed consumables, player effects and card-local pricing. Turning a physical
// entity free is a tag, not a global discount for the equivalence class.
pub(crate) const THORNS: usize = 31;
pub(crate) const DEX: usize = 32;
pub(crate) const SPEED: usize = 33;
pub(crate) const RITUAL: usize = 34;
pub(crate) const RAGE: usize = 35;
pub(crate) const SETUP: usize = 36;
pub(crate) const STOMP: usize = 37;
pub(crate) const CHEAP: usize = 38;
pub(crate) const VIGOR: usize = 39;
pub(crate) const LETTER: usize = 40;
pub(crate) const DUMMY: usize = 41;
pub(crate) const STRIKE_MASK: usize = 42;
pub(crate) const MEMORY_CHOICE: u8 = 10;
pub(crate) const ASH_CHOICE: u8 = 11;
pub(crate) const FIRE: u8 = 2;
pub(crate) fn has_strike(s: State, k: usize) -> bool {
    (s.x[STRIKE_MASK + k / 8] >> (k % 8)) & 1 != 0
}
pub(crate) fn price(c: Card, s: State, k: usize) -> u8 {
    if s.x[FREE_COPY] == k as u8 + 1
        || s.x[SKILL_GRANT] == k as u8 + 1
        || s.x[POWER_GRANT] == k as u8 + 1
    {
        return 0;
    }
    if c.kind == MOMENTUM && s.x[PAID_ONCE] != 0 {
        return s.x[TANGLED];
    }
    if matches!(c.kind, WIND | CASCADE | VOLLEY) {
        return s.x[E];
    }
    if s.x[NEXT_FREE] > 0 && c.hit != 0 {
        return 0;
    }
    let base = if c.kind == 27 {
        c.energy.saturating_sub(s.x[STOMP].saturating_sub(1))
    } else {
        c.energy
    };
    if matches!(c.kind, EXTRA_SALE | ANGER_SALE) {
        return 0;
    }
    (base + if c.hit != 0 { s.x[TANGLED] } else { 0 }).saturating_sub(s.x[MARK + k])
}
pub(crate) fn memory(z: &mut State, k: usize) {
    if size(z.h) < 10 {
        take(&mut z.r, k);
        add(&mut z.h, k);
        z.x[CHEAP] = 1 + k as u8;
    }
    z.x[CHOICE] = 0
}
/// The auxiliary slot is part of State equality. Legacy pair codes stay
/// decodable. A live auxiliary slot only contains a primitive item code.
pub const SECOND_POTION: usize = 158;
fn targeted(k: u8) -> bool {
    matches!(k, FIRE | 25 | 26 | 37 | 39 | 48)
}
pub fn bind_potions(s: &mut State, first: u8, second: u8) -> Result<(), Fault> {
    let active = |k| matches!(k,1..=11|14..=19|21|24..=26|ATTACK_POTION|POWER_POTION|30..=50);
    if !active(first) || !active(second) || s.x[SECOND_POTION] != 0 {
        return Err(Fault::Unsupported);
    }
    s.x[POT] = first;
    s.x[SECOND_POTION] = second;
    Ok(())
}
pub(crate) fn consume(g: &Game, z: &mut Move, a: u8) {
    let s = &mut z.state;
    let mut kind = s.x[POT];
    assert!(kind > 0);
    s.x[POT] = 0;
    let mut a = a;
    if s.x[SECOND_POTION] != 0 {
        let second = core::mem::take(&mut s.x[SECOND_POTION]);
        if a == 87 || a == 91 || (94..=97).contains(&a) {
            s.x[POT] = kind;
            kind = second;
            if a >= 94 {
                a = if a == 97 { 92 } else { a - 10 };
            }
        } else {
            s.x[POT] = second;
        }
    } else if let Some((a0, a1)) = pair(kind) {
        if a == 87 || a == 91 {
            kind = a1;
            s.x[POT] = a0
        } else {
            kind = a0;
            s.x[POT] = a1
        }
    }
    if s.x[BUCKLE] > 0 && s.x[POT] == 0 {
        s.x[DEX] += 2;
        s.x[BUCKLE] = 0
    }
    if a == 83 || a == 91 {
        return;
    }
    match kind {
        30 => {
            s.x[STR] += 5;
            s.x[FLEX_END] += 5
        }
        31 => {
            s.x[STR] += 1;
            s.x[DEX] += 1
        }
        32 => s.x[PLATE] += 7,
        33 => s.x[KEEP] += 2,
        34 => {
            let prior = s.x;
            shockwave(g, s, 1);
            if s.x[NO_DRAW] == 0 {
                for j in 0..5 {
                    if s.x[loc(VUL, j)] > prior[loc(VUL, j)] {
                        z.draw += s.x[VICIOUS]
                    }
                }
            }
        }
        35 => {
            let d = armor(&s.x);
            if d > 0 {
                grant_block(s, 1, false, 1);
                set_guard(&mut s.x, d * 3)
            }
        }
        36 => {
            let amount = s.x[MAX_LIFE] / 5;
            restore(&mut s.x, amount)
        }
        37 => s.hit(if a == 92 { 3 } else { (a - 84) as usize }, 15),
        38 => s.x[REGEN] += 5,
        39 => {
            let j = if a == 92 { 3 } else { (a - 84) as usize };
            if matches!(g.enemy, 0 | 18) && s.x[GATE] > 0 {
                s.x[GATE] -= 1
            } else {
                s.x[DOOMED + j] += 9
            }
        }
        44 => {
            if s.h != 0 {
                s.x[CHOICE] = REDRAW
            }
        }
        45 => begin_touch(g, s),
        46 => s.x[TRIPLE_HIT] += 1,
        47 => {
            for j in 0..4 {
                if s.x[loc(HP, j)] == 0 {
                    continue;
                }
                if matches!(g.enemy, 0 | 18) && s.x[GATE] > 0 {
                    s.x[GATE] -= 1
                } else {
                    s.x[drain_lane(j)] += 7;
                    s.x[SHACKLED] |= 1 << j
                }
            }
        }
        48 => {
            let j = if a == 92 { 3 } else { (a - 84) as usize };
            if matches!(g.enemy, 0 | 18) && s.x[GATE] > 0 {
                s.x[GATE] -= 1
            } else {
                s.x[SHRINK8 + j] += 4
            }
        }
        49 => {
            s.b += s.h + s.r;
            s.h = 0;
            s.r = 0;
            while s.x[TOP] != 0 {
                pop_top(s);
            }
            if s.x[NO_DRAW] == 0 {
                z.draw = 5
            }
        }
        50 => {
            s.x[MAX_LIFE] += 5;
            restore(&mut s.x, 5)
        }
        43 => {
            s.x[ORDER_N] = 3;
            s.x[FORK] = CASCADE;
            z.after = TYPES;
            z.draw = 1;
        }
        42 => forge(g, s, 0, true),
        40 => s.x[BARRIER] += 1,
        41 => {
            let count = size(s.h);
            s.h = 0;
            s.x[CHEAP] = 0;
            s.x[POWER_GRANT] = 0;
            s.x[SKILL_GRANT] = 0;
            for _ in 0..count {
                s.x[USED] = 1;
                let _ = exhaust_draw(s);
            }
            if s.x[NO_DRAW] == 0 {
                z.draw = 10
            }
        }
        POWER_POTION => {
            s.x[FORK] = POWER_FORK;
            z.draw = 1;
        }
        ATTACK_POTION => {
            s.x[FORK] = OFFER_FORK;
            z.draw = 1;
        }
        1 => {
            for k in 0..5 {
                s.hit(k, 10)
            }
        }
        25 | 26 => {
            let j = if a == 92 { 3 } else { (a - 84) as usize };
            assert!(s.x[loc(HP, j)] > 0);
            if matches!(g.enemy, 0 | 18) && s.x[GATE] != 0 {
                s.x[GATE] -= 1
            } else {
                s.x[loc(if kind == 25 { WEAK } else { VUL }, j)] += 3;
                if kind == 26 && s.x[NO_DRAW] == 0 {
                    z.draw = s.x[VICIOUS]
                }
            }
        }
        2 => s.hit(if a == 92 { 3 } else { (a - 84) as usize }, 20),
        3 => grant_block(s, 12, false, 1),
        4 => s.x[THORNS] += 3,
        5 => s.x[RITUAL] += 1,
        6 => s.x[DEX] += 2,
        7 => {
            s.x[SPEED] += 5;
            s.x[DEX] += 5
        }
        8 => {
            if s.x[NO_DRAW] == 0 {
                z.draw = 3
            }
        }
        9 => match size(s.r) {
            0 => (),
            1 => memory(s, s.r.trailing_zeros() as usize / 8),
            _ => s.x[CHOICE] = MEMORY_CHOICE,
        },
        10 => {
            if s.h != 0 {
                s.x[CHOICE] = ASH_CHOICE
            }
        }
        11 => s.x[STR] += 2,
        24 => s.x[E] += 2,
        14 => s.x[STEW] = 1,
        21 => s.x[DUPLICATE] += 1,
        17 => {
            grant_block(s, 10, false, 1);
            s.x[BANK] += 10
        }
        18 => match size(s.b) {
            0 => (),
            1 => extract(s, s.b.trailing_zeros() as usize / 8),
            _ => s.x[CHOICE] = FORESEE,
        },
        19 => {
            s.x[E] += 1;
            s.x[RADIANCE] += 3
        }
        16 => {
            s.x[CLARITY] = 3;
            if s.x[NO_DRAW] == 0 {
                z.draw = 1
            }
        }
        15 => {
            s.x[E] += 1;
            if s.x[NO_DRAW] == 0 {
                z.draw = 2
            }
        }
        _ => unreachable!(),
    }
    if s.x[TRINKET] > 0 && matches!(s.x[CHOICE], REDRAW | INSANITY) {
        s.x[DRINK_WAIT] = 1
    } else if s.x[TRINKET] > 0 {
        s.x[TRINKET_END] += 3;
        s.x[STR] += 3
    }
}
pub(crate) fn drink_menu(s: State, v: &mut [u8; 96], mut n: usize) -> usize {
    if s.x[POT] != 0 {
        if targeted(s.x[POT]) {
            for j in 0..5 {
                if s.x[loc(HP, j)] > 0 {
                    v[n] = if j == 4 {
                        118
                    } else if j == 3 {
                        92
                    } else {
                        84 + j as u8
                    };
                    n += 1
                }
            }
        } else if s.x[POT] != FAIRY {
            v[n] = 82;
            n += 1
        }
        v[n] = 83;
        n += 1;
        if s.x[SECOND_POTION] != 0 {
            if targeted(s.x[SECOND_POTION]) {
                for j in 0..5 {
                    if s.x[loc(HP, j)] > 0 {
                        v[n] = if j == 4 { 119 } else { 94 + j as u8 };
                        n += 1;
                    }
                }
            } else if s.x[SECOND_POTION] != FAIRY {
                v[n] = 87;
                n += 1;
            }
            v[n] = 91;
            n += 1;
        } else if pair(s.x[POT]).is_some() {
            v[n] = 87;
            v[n + 1] = 91;
            n += 2
        }
    }
    n
}
