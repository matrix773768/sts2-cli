use crate::*;
// Closed whitelist for a deterministic fragment. Fresh per public state, never
// persisted in the position. All other lanes, including future fields, veto.
pub(crate) const fn policy_mask() -> [u8; KEYS] {
    let mut a = [255; KEYS];
    let mut i = 0;
    while i < 20 {
        a[i] = 0;
        i += 1
    }
    a[POT] = 0;
    a[STRIKE_MASK] = 0;
    a[STRIKE_MASK + 1] = 0;
    a[DEX] = 0;
    a[TOP] = 0;
    a[USED] = 0;
    a[NO_DRAW] = 0;
    a[31] = 0; // retaliation on enemy hits only
    a
}
#[inline]
pub(crate) fn simple(g: &Game, s: &State) -> bool {
    if g.razor
        || !matches!(
            g.enemy,
            0 | 4 | 7 | 18 | 19 | 100..=104 | 108 | 112 | 124 | 125
        )
    {
        return false;
    }
    const MASK: [u8; KEYS] = policy_mask();
    let mut veto = 0;
    for i in 20..KEYS {
        veto |= s.x[i] & MASK[i]
    }
    veto == 0
}
// Same fact store. Only touch hand, discard and a few scalar lanes.
// legals were checked by the generic menu before entry.
#[inline]
pub(crate) fn short(g: &Game, mut s: State, a: u8) -> Move {
    let k = ((a - 1) / 4) as usize;
    let j = ((a - 1) % 4) as usize;
    let c = g.cards[k];
    take(&mut s.h, k);
    s.x[E] -= c.energy;
    if c.block > 0 {
        let b = c.block + s.x[DEX];
        s.x[D] += if g.enemy == 18 && s.x[PH] == 2 {
            b * 3 / 4
        } else {
            b
        };
    }
    if c.hit != 0 {
        let v = s.x[VUL + j] > 0;
        let power = c.hit as u16
            + s.x[STR] as u16
            + if c.kind == 13 {
                (2 + c.up as u16) * owned_strikes(g, &s)
            } else {
                0
            };
        let scale = if g.enemy == 103 && s.x[PH] != 0 {
            70
        } else if s.x[PW] > 0 {
            75
        } else {
            100
        };
        let n = strike_points(power, scale, v);
        let op = effect(c.kind, c.up, c.energy, c.hit, c.block, v);
        for _ in 0..op.hits {
            let (hp, shield) = absorb(s.x[j], s.x[SHIELD + j], n);
            s.x[j] = hp;
            s.x[SHIELD + j] = shield;
            if hp == 0 {
                s.x[SHIELD + j] = 0;
                s.x[VUL + j] = 0;
                s.x[WEAK + j] = 0;
                if s.won() {
                    return Move::new(s);
                }
                break;
            }
        }
        if s.x[j] > 0 && op.vulnerable > 0 {
            if matches!(g.enemy, 0 | 18) && s.x[GATE] != 0 {
                s.x[GATE] -= 1
            } else {
                s.x[VUL + j] += op.vulnerable
            }
        }
    }
    add(&mut s.r, k);
    Move::new(s)
}
#[inline]
pub(crate) fn usable(g: &Game, ok: bool, a: u8) -> bool {
    ok && (1..=64).contains(&a)
        && matches!(
            g.cards[((a - 1) / 4) as usize].kind,
            0 | 1 | 2 | 4 | 5 | 11 | 12 | 13
        )
}
pub fn same_move(a: Move, b: Move) {
    assert_eq!(
        (a.state, a.cost, a.turn, a.after, a.draw, a.intents),
        (b.state, b.cost, b.turn, b.after, b.draw, b.intents)
    )
}
// Multi-enemy extension. Masked fields are copied unchanged unless written
// below. In particular 57..61 are lane four, 28..30 and 63 enemy phases.
#[inline]
pub fn simple2(g: &Game, s: &State) -> bool {
    if !matches!(g.enemy, 105..=107) {
        return simple(g, s);
    }
    if g.razor {
        return false;
    }
    const MASK: [u8; KEYS] = {
        let mut m = policy_mask();
        m[28] = 0;
        m[29] = 0;
        m[30] = 0;
        m[57] = 0;
        m[58] = 0;
        m[59] = 0;
        m[60] = 0;
        m[61] = 0;
        m[63] = 0;
        m[STUN] = 0;
        m
    };
    let mut veto = 0;
    for i in 20..KEYS {
        veto |= s.x[i] & MASK[i]
    }
    veto == 0
}
#[inline]
pub fn active(g: &Game, s: &State, ok: bool, a: u8) -> bool {
    if (1..=64).contains(&a) && a % 4 == 0 {
        return false;
    }
    if !usable(g, ok, a) || recipe(g.cards[((a - 1) / 4) as usize]).is_some() {
        return false;
    }
    let c = g.cards[((a - 1) / 4) as usize];
    if g.enemy == 105 && c.hit != 0 && spines(s.x[PH], ((a - 1) % 4) as usize) {
        return false;
    }
    true
}
#[inline]
pub fn hot(g: &Game, s: State, a: u8) -> Move {
    let j = ((a - 1) % 4) as usize;
    if j == 3 {
        // Fourth target has a separate storage lane. Generic until rewritten.
        return play(g, s, a);
    }
    let mut m = short(g, s, a);
    if g.enemy == 107 && s.x[j] != 0 && m.state.x[j] == 0 && !m.state.won() {
        dispatch(&mut m.state, Signal::Died(g.enemy));
    }
    m
}
