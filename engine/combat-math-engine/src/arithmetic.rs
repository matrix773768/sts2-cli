// Pure operations used by both encodings. The dispatcher owns on-hit, on-play,
// replacement and zone effects. One observable draw barrier per source.
#[derive(Copy, Clone, Default, Debug)]
pub(crate) struct Effect {
    pub(crate) fee: u8,
    pub(crate) base: u8,
    pub(crate) guard: u8,
    pub(crate) vulnerable: u8,
    pub(crate) draw: u8,
    pub(crate) hits: u8,
}
#[inline(always)]
pub(crate) fn effect(kind: u8, up: u8, fee: u8, base: u8, guard: u8, vulnerable: bool) -> Effect {
    Effect {
        fee,
        base,
        guard,
        vulnerable: match kind {
            2 => 2 + up,
            23 => 1,
            24 => 1 + up,
            _ => 0,
        },
        draw: match kind {
            6 => 1 + up,
            7 => 1,
            _ => 0,
        },
        hits: if kind == 12 || kind == 11 && vulnerable {
            2
        } else {
            1
        },
    }
}
#[inline(always)]
pub(crate) fn strike_points(base: u16, scale: u32, vulnerable: bool) -> u8 {
    ((base as u32 * scale * if vulnerable { 3 } else { 2 }) / 200).min(255) as u8
}
#[inline(always)]
pub(crate) fn absorb(hp: u8, block: u8, damage: u8) -> (u8, u8) {
    (
        hp.saturating_sub(damage.saturating_sub(block)),
        block.saturating_sub(damage),
    )
}
#[inline(always)]
pub(crate) fn enemy_hit(i: u8, m: u8, k: u8, j: usize) -> (u8, u8) {
    let t = m as usize;
    match i {
        0 => [(0, 0), (8 + k, 1), (8 + k, 1), (6 + k, 2)][t],
        4 => [(5, 2), (16, 1), (0, 0)][t],
        7 => {
            if j == 0 {
                [(7 + k, 1), (0, 0), (13 + k, 1)][t]
            } else {
                [(0, 0), (16 + k, 1), (7 + k, 1)][t]
            }
        }
        19 => {
            if j == 0 {
                if m == 0 {
                    (0, 0)
                } else {
                    (9 + 2 * m, 1)
                }
            } else {
                let u = 2 * (m / 3);
                [(13 + u, 1), (2 + u, 4), (0, 0)][t % 3]
            }
        }
        _ => unreachable!(),
    }
}
// Returns the phase token, growth, new shields, and intent support bitset.
// With >1 intents the compact cache stores the excluded phase until the chance node.
#[inline(always)]
pub(crate) fn cycle(i: u8, m: u8, k: u8, h: [u8; 2], roared: bool) -> (u8, u8, [u8; 2], u8) {
    match i {
        0 => (1 + m % 3, k + 2 * u8::from(m != 3), [0, 0], 0),
        4 => (
            if roared { 1 - m } else { m },
            k,
            [0, 0],
            (if roared || m == 2 { 3 } else { 7 }) & !(1 << m),
        ),
        7 => (
            (m + 1) % 3,
            k + 3 * u8::from(m == 1),
            [
                6 * u8::from(m == 0 && h[0] > 0),
                6 * u8::from(m == 2 && h[1] > 0),
            ],
            0,
        ),
        19 => (m + 1, k, [0, 8 * u8::from(m % 3 == 2 && h[1] > 0)], 0),
        _ => unreachable!(),
    }
}
