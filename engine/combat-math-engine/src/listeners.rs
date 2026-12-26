use crate::*;
pub(crate) const FAN: usize = 47;
pub(crate) fn skill(c: Card) -> bool {
    if persistent(c.kind) {
        return false;
    }
    if let Some(r) = recipe(c) {
        return r.add == 0 && r.strike == 0;
    }
    c.hit == 0
        && !matches!(
            c.kind,
            3 | 8
                | 25
                | 33
                | 36
                | 37
                | 49
                | 53
                | 54
                | HUNGER
                | FEEL_NO_PAIN
                | STONE_ARMOR
                | DEMON_FORM
                | PYRE
                | CRUELTY
                | RUPTURE
                | FASTEN
                | PERSIST
                | DOUBLE_GUARD
                | RETALIATE
                | PROWESS
                | ETERNAL
        )
}
pub(crate) fn locked(g: &Game, s: State, c: Card) -> bool {
    if c.kind == CLASH {
        return (0..g.n).any(|i| count(s.h, i) > 0 && g.cards[i].hit == 0);
    }
    g.enemy == 111 && s.x[GATE] != 0 && skill(c)
}
pub(crate) fn collapse(g: &Game, s: &mut State) {
    if g.enemy == 110 && s.x[0] == 0 {
        s.x[SLIME] = 0
    }
    if (g.enemy == 111 || g.enemy == FOG) && s.x[0] == 0 {
        s.hit(1, 255)
    }
}
pub(crate) fn watch_card(z: &mut State, c: Card) {
    event(Event::Played);
    if skill(c) && z.x[LETTER] > 0 {
        z.x[LETTER] += 1;
        if z.x[LETTER] == 4 {
            z.x[LETTER] = 1;
            for k in 0..4 {
                z.hit(k, 5)
            }
        }
    }
    if c.hit != 0 {
        if c.kind != 44 && z.x[BLOCK_HIT] == 0 {
            grant_block(z, z.x[RAGE], false, 1)
        }
        if z.x[FAN] > 0 {
            z.x[FAN] += 1;
            // Block is granted after a pending card selection.
        }
        if z.x[STOMP] > 0 {
            z.x[STOMP] = (1 + z.x[STOMP]).min(4)
        }
    }
}
pub(crate) fn fan(z: &mut State) {
    if z.x[FAN] == 4 {
        z.x[FAN] = 1;
        grant_block(z, 4, false, 1)
    }
}
pub(crate) fn burn(z: &mut State) {
    if z.x[INFERNO] > 0 {
        for j in 0..4 {
            z.hit(j, z.x[INFERNO]);
        }
    }
}
pub(crate) fn settle(y: &mut [u8; KEYS]) {
    turn_reset(y);
    y[STR] -= y[SETUP];
    y[SETUP] = 0;
    y[RAGE] = 0;
    y[STR] += y[RITUAL];
    y[DEX] -= y[SPEED];
    y[SPEED] = 0;
    y[STOMP] = y[STOMP].min(1);
    y[TWICE] = 0;
    y[GIANT] = y[GIANT].saturating_sub(1);
    y[SKILL_GRANT] = 0;
    y[POWER_GRANT] = 0;
    y[CHEAP] = 0;
    y[FAN] = y[FAN].min(1);
    y[LETTER] = y[LETTER].min(1);
}
pub(crate) fn thorns(s: State, m: &mut Move, i: u8) {
    if s.x[THORNS] == 0 && s.x[HEAT] == 0 {
        return;
    }
    let mut raw = 0u16;
    for j in 0..4 {
        m.state.x[loc(SHIELD, j)] = 0;
        let (d, n) = intent_damage(i, s, j);
        for _ in 0..n {
            if m.state.x[loc(HP, j)] == 0 {
                break;
            }
            raw += d as u16;
            m.state.hit(j, s.x[THORNS] + s.x[HEAT])
        }
    }
    m.cost = raw.saturating_sub(armor(&s.x)).try_into().unwrap();
}
