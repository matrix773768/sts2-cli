//! Five physical positions, up to six lifetime identities. A replacement
//! takes a position, not its predecessor's cooldown or debuffs. The board
//! keeps dead entries, so the binding to a public target is tracked too.
use crate::*;
pub const SWARM: u8 = 140;
pub const EXTRA_HP: usize = 233;
pub const EXTRA_STR: usize = 237;
pub const EXTRA_DRAIN: usize = 238;
pub const LATE_PULSE: usize = 239;
pub const ROLL_PENDING: usize = 240;
pub const BIRTHS: usize = 241;
pub const MOTION: usize = 242;
pub const MAXIMA: usize = 247;
pub const AGE: usize = 252;
pub const VOICE: usize = 257;
pub const USED_CALL: usize = 262;
pub const PUBLIC_INDEX: usize = 267;
pub const ROSTER_MAX: usize = 272;
pub const ROLL_GROUP: u8 = 88;
// The three initial enemies occupy positions 3,4,5 in encounter order.
pub const ORDER: [usize; 5] = [4, 3, 0, 1, 2];
pub const fn strength_lane(j: usize) -> usize {
    if j == 4 {
        EXTRA_STR
    } else {
        FOE_STR + j
    }
}
pub const fn drain_lane(j: usize) -> usize {
    if j == 4 {
        EXTRA_DRAIN
    } else {
        DRAIN + j
    }
}
pub fn swarm_attack(s: &State, j: usize) -> (u8, u8) {
    match s.x[MOTION + j] {
        0 => (9, 1),
        1 => (7, 1),
        _ => (0, 0),
    }
}
pub fn arm_roll(x: &mut [u8; KEYS]) {
    x[PH] = 0;
    x[FRAIL] = x[FRAIL].saturating_sub(1);
    x[EXTRA_DRAIN] = 0;
    for i in [VUL, WEAK] {
        let j = loc(i, 4);
        x[j] = x[j].saturating_sub(1)
    }
    for j in ORDER {
        if x[loc(HP, j)] > 0 && x[MOTION + j] == 2 {
            x[FRAIL] += 1
        }
    }
    x[ROLL_PENDING] = 1;
}
fn live(s: &State, j: usize) -> bool {
    s.x[loc(HP, j)] != 0
}
fn grant(mut s: State, pos: usize, h: u8) -> State {
    let j = ORDER[pos];
    assert!(!live(&s, j));
    let count = s.x[BIRTHS] as usize;
    let idx = ORDER[pos + 1..]
        .iter()
        .find(|&&i| live(&s, i))
        .map_or(count, |&i| s.x[PUBLIC_INDEX + i] as usize);
    for i in ORDER {
        if live(&s, i) && s.x[PUBLIC_INDEX + i] >= idx as u8 {
            s.x[PUBLIC_INDEX + i] += 1
        }
    }
    s.x.copy_within(ROSTER_MAX + idx..ROSTER_MAX + count, ROSTER_MAX + idx + 1);
    s.x[ROSTER_MAX + idx] = h;
    s.x[PUBLIC_INDEX + j] = idx as u8;
    s.x[BIRTHS] += 1;
    for i in [SHIELD, WEAK, VUL] {
        s.x[loc(i, j)] = 0
    }
    s.x[strength_lane(j)] = 0;
    s.x[drain_lane(j)] = 0;
    s.x[loc(HP, j)] = h;
    s.x[MAXIMA + j] = h;
    s.x[MOTION + j] = 4; // no preceding attack
    for k in [AGE, VOICE, USED_CALL] {
        s.x[k + j] = 0
    }
    s
}
fn roll(mut s: State, pos: usize, open: bool, rev: bool) -> (u64, Mass) {
    if pos == 5 {
        return (1, vec![(s, 1)]);
    }
    let j = ORDER[pos];
    if !live(&s, j) {
        return roll(s, pos + 1, open, rev);
    }
    let old = s.x[MOTION + j];
    if old < 3 {
        s.x[AGE + j] = (s.x[AGE + j] + 1).min(2)
    }
    if old == 3 {
        s.x[USED_CALL + j] = 1
    }
    s.x[VOICE + j] = if old == 2 {
        3
    } else {
        s.x[VOICE + j].saturating_sub(1)
    };
    // Earlier enemies already have new intents; later enemies still show
    // their old intents. A pending caller on either side suppresses the roll.
    let can = open
        && s.x[AGE + j] == 2
        && s.x[USED_CALL + j] == 0
        && !ORDER
            .iter()
            .any(|&i| i != j && live(&s, i) && s.x[MOTION + i] == 3);
    let mut rows = Vec::new();
    for q in 0..4 {
        let m = if rev { 3 - q } else { q };
        if m == old || (m == 2 && s.x[VOICE + j] != 0) || (m == 3 && !can) {
            continue;
        }
        let mut y = s;
        y.x[MOTION + j] = m;
        let (d, v) = roll(y, pos + 1, open, rev);
        rows.push((if m == 3 { 9 } else { 1 }, d, v))
    }
    conditional(rows)
}
pub fn roll_swarm(mut s: State, rev: bool) -> (u64, Mass) {
    // A late player-start pulse also strikes the newly born unit. The
    // branch is sampled before applying it, never rerolled on a death.
    let n = core::mem::take(&mut s.x[LATE_PULSE]);
    let (d, v) = roll_population(s, rev);
    if n == 0 {
        return (d, v);
    }
    let mut joined = vec![];
    for (mut t, w) in v {
        for i in ORDER {
            t.hit(i, n);
            // A dead actor has no future roll or target. Its previously
            // sampled intent only mattered while other actors were rolling.
            if !live(&t, i) {
                t.x[MOTION + i] = 0
            }
        }
        merge(&mut joined, t, w)
    }
    (d, joined)
}
fn roll_population(mut s: State, rev: bool) -> (u64, Mass) {
    s.x[FORK] = 0;
    s.x[ROLL_PENDING] = 0;
    let n = ORDER.iter().filter(|&&i| live(&s, i)).count();
    let calling = ORDER
        .iter()
        .filter(|&&i| live(&s, i) && s.x[MOTION + i] == 3)
        .count();
    assert!(calling <= 1 && (3..=6).contains(&s.x[BIRTHS]));
    if n == 5 || calling == 0 {
        return roll(s, 0, n < 5 && s.x[BIRTHS] < 6, rev);
    }
    assert!(s.x[BIRTHS] < 6);
    let i = ORDER.iter().rposition(|&j| !live(&s, j)).unwrap();
    let mut starts = vec![];
    for v in 0..5 {
        let h = if rev { 22 - v } else { 18 + v };
        if ORDER.iter().any(|&j| live(&s, j) && s.x[MAXIMA + j] == h) {
            continue;
        }
        let born = grant(s, i, h);
        let (d, p) = roll(born, 0, n + 1 < 5 && born.x[BIRTHS] < 6, rev);
        starts.push((1, d, p))
    }
    conditional(starts)
}
// Only a single-target card or a targeted potion uses the extra code.
// Exchange lanes for the synchronous call, then restore encounter order.
pub fn fifth_play(g: &Game, mut s: State, a: u8) -> Move {
    assert_eq!(g.enemy, SWARM);
    let swap = |y: &mut State| {
        for lane in [HP, SHIELD, VUL, WEAK] {
            y.x.swap(loc(lane, 3), loc(lane, 4))
        }
        for lane in [MOTION, MAXIMA, AGE, VOICE, USED_CALL, PUBLIC_INDEX] {
            y.x.swap(lane + 3, lane + 4)
        }
        y.x.swap(FOE_STR + 3, EXTRA_STR);
        y.x.swap(DRAIN + 3, EXTRA_DRAIN);
    };
    swap(&mut s);
    let mut out = play(
        g,
        s,
        match a {
            102..=117 => 4 * (a - 101),
            118 => 92,
            119 => 97,
            120 => 93,
            _ => unreachable!(),
        },
    );
    swap(&mut out.state);
    out
}
