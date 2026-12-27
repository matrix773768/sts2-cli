use crate::*;
// Paid end of the player's decision segment. If an attack can be played,
// disclose its identity and target, resolve it, and allow *only* the forced
// turn transition. No opportunity to spend energy during the continuation.
pub(crate) const PENDULUM: usize = 74;
pub(crate) const ASH: usize = 75; // one plus the exhaust pile size when the count is needed
pub const STAMPEDE: usize = 76;
pub(crate) const POST_PLAY: u8 = 47;
pub(crate) fn auto_check(g: &Game, s: State) -> bool {
    s.x[STAMPEDE] == 1 && (0..g.n).any(|j| count(s.h, j) > 0 && g.cards[j].hit != 0)
}
pub(crate) const EXTRA_STAMP: usize = 339;
pub(crate) fn post_play(g: &Game, s: State, verify: bool) -> (u64, Mass) {
    let (den, mut rows) = one_post(g, s, verify);
    if s.x[EXTRA_STAMP] == 0 {
        return (den, rows);
    }
    // No player decisions in the admitted two-play domain. Re-read both
    // hand and live targets after paying the first card's actual bill.
    assert_eq!(s.x[EXTRA_STAMP], 1);
    let mut parts = Vec::new();
    for (mut first, n) in rows.drain(..) {
        assert_eq!(first.x[CHOICE], 0);
        let owed = core::mem::take(&mut first.x[DEFER]);
        if first.won() || !(0..g.n).any(|j| count(first.h, j) > 0 && g.cards[j].hit != 0) {
            first.x[DEFER] = owed;
            parts.push((n, 1, vec![(first, 1)]));
        } else {
            let (d, mut step) = one_post(g, first, verify);
            for (t, _) in &mut step {
                t.x[DEFER] += owed
            }
            parts.push((n, d, step))
        }
    }
    conditional(parts)
}
fn one_post(g: &Game, s: State, verify: bool) -> (u64, Mass) {
    let mut parts = vec![];
    let mut alive: Vec<_> = (0..5).filter(|&j| s.x[loc(HP, j)] > 0).collect();
    if verify {
        alive.reverse()
    }
    for (k, n) in items(s.h, verify) {
        let c = g.cards[k];
        if c.hit == 0 {
            continue;
        }
        assert!(can_force(c));
        event(Event::AutoPlay);
        assert!(matches!(c.target, 1 | 2 | 3));
        // Enumerate one equiprobable ticket per target for every card. Untargeted copies merge.
        for &j in &alive {
            let mut y = s;
            assert_eq!(y.x[CHEAP], 0);
            y.x[CHEAP] = k as u8 + 1;
            let act = if c.target != 1 {
                88
            } else if j == 4 {
                120
            } else if j < 3 {
                88 + j as u8
            } else {
                93
            };
            let mut out = if c.kind == SPIRAL {
                assert!(act <= 93);
                repeat_card(g, y, act, k)
            } else {
                play(g, y, act)
            };
            // EndTurn is suspended at a public discard/hand choice. The
            // STAMPEDE flag remains armed until the selection finishes.
            if out.state.x[CHOICE] != 0 {
                assert_eq!(out.cost, 0)
            }
            assert_eq!(out.state.x[DEFER], 0);
            out.state.x[DEFER] = out.cost;
            let (d, opts) = branches(g, out, verify);
            parts.push((n, d, opts))
        }
    }
    conditional(parts)
}

// Explicit two-phase continuations for on-kill draw and post-hit effects.
// No player choice may intervene before the entire suspended play returns.
pub(crate) const HORN: usize = 77;
pub(crate) const FLOWER: usize = 78;
pub(crate) const ON_KILL: u8 = 48;
pub(crate) fn on_kill(g: &Game, mut s: State, k: usize, verify: bool) -> (u64, Mass) {
    let kind = g.cards[k].kind;
    assert!(matches!(kind, 0 | 2 | 5 | 12 | 13 | 14 | 19 | 42 | 48));
    let mut pull = Move::new(s);
    pull.draw = 1;
    let (d, deals) = branches(g, pull, verify);
    let mut parts = vec![];
    for (y, n) in deals {
        s = y;
        if kind == 19 {
            // Pull while the card is still in flight. A shuffle can remove
            // every old discard, including a formerly selectable top card.
            match size(s.r) {
                0 => dispose(&mut s, k),
                1 => {
                    let slot = (s.r.trailing_zeros() / 8) as usize;
                    s.b += s.r;
                    s.r = 0;
                    push_top(&mut s, slot);
                    dispose(&mut s, k)
                }
                _ => {
                    s.x[CHOICE] = 9;
                    s.x[WAIT] = 1 + k as u8;
                    s.x[D] -= s.x[RAGE]
                }
            }
            parts.push((n, 1, vec![(s, 1)]))
        } else if kind == CINDER && s.h != 0 {
            let mut z = Move::new(y);
            z.state.x[FORK] = CINDER;
            z.after = k;
            z.draw = 1;
            let (d2, opts) = special(g, z, verify);
            parts.push((n, d2, opts))
        } else {
            if kind == 14 {
                add(&mut s.r, k)
            }
            add(&mut s.r, k);
            parts.push((n, 1, vec![(s, 1)]))
        }
    }
    assert_eq!(parts.iter().map(|x| x.0).sum::<u64>(), d);
    conditional(parts)
}

// On the admitted domain no draw changes the attacks, live-target set,
// or remaining volley. Thus combine death grants before card disposal.
pub(crate) fn horn_volley(g: &Game, s: State, k: usize, verify: bool) -> (u64, Mass) {
    let (d, l) = toss(s, g.cards[k], g.enemy, verify);
    let mut parts = vec![];
    for (mut t, w) in l {
        let dead = (0..4)
            .filter(|&j| s.x[loc(HP, j)] > 0 && t.x[loc(HP, j)] == 0)
            .count() as u8;
        t.x[E] += dead;
        if t.won() || dead == 0 || t.x[NO_DRAW] > 0 {
            add(&mut t.r, k);
            parts.push((w, 1, vec![(t, 1)]))
        } else {
            let mut m = Move::new(t);
            m.draw = dead;
            m.after = k;
            let (sub, y) = branches(g, m, verify);
            parts.push((w, sub, y));
        }
    }
    debug_assert_eq!(d, parts.iter().map(|x| x.0).sum::<u64>());
    conditional(parts)
}
