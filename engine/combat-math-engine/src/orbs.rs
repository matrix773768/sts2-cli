//! Zero base capacity Ironclad, no Focus or slot source. The first channel
//! opens exactly one slot. Only simple channels may replace a different orb family.
use crate::*;
pub const ROD_CARD: u8 = 187;
pub const CHILL_CARD: u8 = 188;
pub const BALL_CARD: u8 = 189;
pub const COLD_CARD: u8 = 190;
pub const COOL_CARD: u8 = 191;
pub const COIL_CARD: u8 = 192;
pub const COMPILE_CARD: u8 = 193;
pub const ROD_LEFT: usize = 352;
pub const ORB: usize = 353;
pub const ORB_FROST: u8 = 1;
pub const LIGHTNING: u8 = 2;
pub(crate) const ZAP_END: u8 = 210;
pub(crate) const ZAP_NOW: u8 = 211;

pub(crate) fn frost(s: &mut State, n: u8) {
    // No area channel, secondary block listener or post-play trigger
    // accompanies an opposite-family overflow. The replacement survives
    // the random evoke and controls the next passive.
    if s.x[ORB] == LIGHTNING {
        assert_eq!(n, 1);
        assert_eq!(s.x[FORK], 0);
        s.x[ORB] = ORB_FROST;
        s.x[FORK] = ZAP_NOW;
        return;
    }
    assert!(s.x[ORB] <= ORB_FROST);
    for _ in 0..n {
        if s.x[ORB] == ORB_FROST {
            grant_block(s, 5, false, 1)
        }
        s.x[ORB] = ORB_FROST
    }
}
pub(crate) fn channel_lightning(s: &mut State) {
    if s.x[ORB] == LIGHTNING {
        assert_eq!(s.x[FORK], 0);
        s.x[FORK] = ZAP_NOW;
    } else {
        if s.x[ORB] == ORB_FROST {
            grant_block(s, 5, false, 1)
        } else {
            assert_eq!(s.x[ORB], 0)
        }
        s.x[ORB] = LIGHTNING
    }
}
pub(crate) fn reset_orb(s: &mut State) {
    if s.x[ROD_LEFT] > 0 {
        s.x[ROD_LEFT] -= 1;
        channel_lightning(s)
    }
}
pub(crate) fn passive(s: &mut State) -> bool {
    match s.x[ORB] {
        ORB_FROST => grant_block(s, 2, false, 1),
        LIGHTNING => {
            assert_eq!(s.x[FORK], 0);
            s.x[FORK] = ZAP_END;
            return true;
        }
        0 => (),
        _ => unreachable!(),
    }
    false
}
/// Passive damage precedes the enemy turn, so the eventual payment can
/// depend on its target. The second hit, on overflow, does not refund it.
pub(crate) fn lightning_law(g: &Game, m: Move, reverse: bool) -> (u64, Mass) {
    let before = m.state;
    let end = before.x[FORK] == ZAP_END;
    let mut targets: Vec<_> = (0..4).filter(|&j| before.x[loc(HP, j)] > 0).collect();
    assert!(!targets.is_empty());
    if reverse {
        targets.reverse()
    }
    let mut parts = Vec::new();
    for j in targets {
        let mut x = before;
        x.x[FORK] = 0;
        x.hit(j, if end { 3 } else { 8 });
        finish_damage(g, before, &mut x);
        let next = if end {
            after_shield(g, x)
        } else {
            let mut rest = m;
            rest.state = x;
            if x.won() {
                rest.draw = 0;
                rest.intents = 0
            }
            rest
        };
        let (den, mut rows) = branches(g, next, reverse);
        if end {
            for (y, _) in &mut rows {
                assert_eq!(y.x[REFLECTED], 0);
                y.x[REFLECTED] = next.cost
            }
        }
        parts.push((1, den, rows));
    }
    conditional(parts)
}
