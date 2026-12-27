//! Physical-hit order for restricted finite combat. Damage is billed before healing.
//! MAX_LIFE == 0 retains the unbounded loss objective with no revival or threshold.
use crate::*;
pub const FLEX_END: usize = 187;
pub const TRINKET: usize = 188;
pub const TRINKET_END: usize = 189;
pub const REGEN: usize = 190;
pub const DOOMED: usize = 191; // 191..195 persistent Demise, indexed by target
pub const BARRIER: usize = 195;
pub(crate) fn health_threshold(y: &mut [u8; KEYS]) {
    if y[SKULL] == 0 {
        return;
    }
    let low = y[LIFE] <= y[MAX_LIFE] / 2;
    if low && y[SKULL] == 1 {
        y[STR] += 3;
        y[SKULL] = 2
    } else if !low && y[SKULL] == 2 {
        y[STR] -= 3;
        y[SKULL] = 1
    }
}
pub(crate) fn restore(y: &mut [u8; KEYS], n: u8) {
    assert!(y[MAX_LIFE] > 0);
    if y[LIFE] == 0 {
        return;
    }
    y[LIFE] = y[LIFE].saturating_add(n).min(y[MAX_LIFE]);
    health_threshold(y);
}
pub(crate) fn healing_tick(s: &mut State) {
    let n = s.x[REGEN];
    if n != 0 {
        restore(&mut s.x, n);
        s.x[REGEN] -= 1
    }
}
pub(crate) fn demise_tick(g: &Game, s: &mut State) {
    for j in 0..4 {
        let h = loc(HP, j);
        if s.x[DOOMED + j] == 0 || s.x[h] == 0 {
            continue;
        }
        let v = s.x[loc(SHIELD, j)];
        s.x[loc(SHIELD, j)] = 0;
        s.hit(j, s.x[DOOMED + j]);
        if s.x[h] > 0 {
            s.x[loc(SHIELD, j)] = v
        } else {
            s.x[DOOMED + j] = 0;
            dispatch(s, Signal::Died(g.enemy))
        }
    }
}
// Each hit is charged separately. Never reduce the bill by a later heal.
pub(crate) fn pay(y: &mut [u8; KEYS], n: u8) -> u8 {
    let mut n = n.saturating_sub(y[ROD]);
    if y[REMNANT] > 0 {
        n = n.min(21 - y[REMNANT])
    }
    if n == 0 {
        return 0;
    }
    if y[BARRIER] > 0 {
        y[BARRIER] -= 1;
        return 0;
    }
    if y[REMNANT] > 0 {
        y[REMNANT] += n
    }
    y[CLAY_SHIELD] += 3 * y[CLAY];
    if y[MAX_LIFE] == 0 {
        return n;
    }
    let lost = y[LIFE].min(n);
    if lost == 0 {
        return 0;
    }
    y[LIFE] -= lost;
    health_threshold(y);
    if y[LIFE] > 0 {
        return lost;
    }
    if y[POT] == FAIRY || y[SECOND_POTION] == FAIRY {
        if y[POT] == FAIRY {
            y[POT] = y[SECOND_POTION]
        }
        y[SECOND_POTION] = 0;
        y[LIFE] = ((y[MAX_LIFE] as u16 * 3 / 10) as u8).max(1);
        health_threshold(y);
        return lost;
    }
    if y[LIZARD] != 0 {
        y[LIZARD] = 0;
        y[LIFE] = (y[MAX_LIFE] / 2).max(1);
        health_threshold(y);
        return lost;
    }
    lost + LOSS_PENALTY
}
pub(crate) fn defeated(y: &[u8; KEYS]) -> bool {
    y[MAX_LIFE] > 0 && y[LIFE] == 0
}
pub(crate) fn self_cost(y: &mut [u8; KEYS], n: u8) -> u8 {
    let billed = pay(y, n);
    if y[TONGUE] == 1 && billed > 0 && billed < LOSS_PENALTY {
        y[TONGUE] = 2;
        restore(y, billed);
    }
    billed
}
fn take_damage(o: &mut Move, shield: &mut u16, n: u16) {
    let unblocked = n.saturating_sub(*shield);
    *shield = shield.saturating_sub(n);
    if unblocked == 0 {
        return;
    }
    let lost = pay(&mut o.state.x, unblocked.try_into().unwrap());
    if lost > 0 {
        impact(&mut o.state);
        o.cost += lost
    }
}
/// Return the raw amount applied against block. For reflection, each hit can
/// remove its own attacker and therefore cancel later hits in the same intent.
pub(crate) fn resolve_hits(g: &Game, s: State, o: &mut Move, other: u16) -> u16 {
    let mut shield = armor(&s.x);
    let mut raw = other;
    take_damage(o, &mut shield, other);
    if o.cost > 0 && s.x[GRIP] != 0 && !defeated(&o.state.x) {
        burn(&mut o.state);
        finish_damage(g, s, &mut o.state)
    }
    let reaction = s.x[THORNS] + s.x[HEAT];
    for i in 0..if g.enemy == SWARM { 5 } else { 4 } {
        // Gas Bomb occupies the earlier physical slot even though the compact
        // representation keeps the persistent Living Fog in lane zero.
        let j = match g.enemy {
            SWARM => ORDER[i],
            111 if i < 2 => 1 - i,
            _ => i,
        };
        if defeated(&o.state.x) {
            break;
        }
        let (d, hits) = intent_damage(g.enemy, s, j);
        if reaction > 0 {
            o.state.x[loc(SHIELD, j)] = 0
        }
        for _ in 0..hits {
            if o.state.x[loc(HP, j)] == 0 || defeated(&o.state.x) {
                break;
            }
            let saved = d.min(o.state.x[WUPPY]);
            o.state.x[WUPPY] -= saved;
            let amount = (d - saved) as u16;
            raw += amount;
            let before = o.cost;
            take_damage(o, &mut shield, amount);
            if g.enemy == STALKER && o.cost > before {
                o.state.x[BOOST] += 3
            }
            if reaction != 0 && !defeated(&o.state.x) {
                o.state.hit(j, reaction);
                if o.state.x[loc(HP, j)] == 0 {
                    dispatch(&mut o.state, Signal::Died(g.enemy));
                    if g.enemy == 113 && j == 0 {
                        // Surprise fires before a lethal board can be settled.
                        o.state.x[FORK] = SURPRISE;
                    }
                    if g.enemy == 107 && !o.state.won() {
                        // Ravenous resumes the last committed intent. Actors still to come consume their stun now.
                        let mut wait = 0;
                        for a in 0..j {
                            if o.state.x[a] > 0 {
                                if !slug_stunned(s.x[STUN], a) {
                                    let phase = (s.x[PH] as usize + a + s.x[28 + a] as usize) % 3;
                                    if phase == 1 {
                                        wait |= 64
                                    }
                                }
                                wait |= 2 << a;
                            }
                        }
                        // This event occurred during resolution. Only earlier
                        // actors still owe the stun on their next activation.
                        o.state.x[STUN] = 128 | wait;
                        return raw;
                    }
                }
            }
        }
    }
    raw
}
