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
pub(crate) fn post_play(g: &Game, s: State, verify: bool) -> (u64, Mass) {
    let mut parts = vec![];
    let mut alive: Vec<_> = (0..4).filter(|&j| s.x[loc(HP, j)] > 0).collect();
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
            } else if j < 3 {
                88 + j as u8
            } else {
                93
            };
            let mut out = play(g, y, act);
            assert_eq!(out.state.x[CHOICE], 0);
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
    assert!(matches!(kind, 0 | 2 | 5 | 12 | 13 | 14 | 42 | 48));
    let mut pull = Move::new(s);
    pull.draw = 1;
    let (d, deals) = branches(g, pull, verify);
    let mut parts = vec![];
    for (y, n) in deals {
        s = y;
        if kind == CINDER && s.h != 0 {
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
