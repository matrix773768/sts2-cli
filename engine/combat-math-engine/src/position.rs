use crate::*;
// Public combat state. A byte per equivalence class, no order in unknown zones.
pub type Bag = u128;
pub const TYPES: usize = 16;
pub fn count(b: Bag, k: usize) -> u8 {
    (b >> (8 * k)) as u8
}
pub fn one(k: usize) -> Bag {
    1u128 << (8 * k)
}
pub(crate) fn size(mut b: Bag) -> u8 {
    let mut n = 0;
    while b != 0 {
        n += b as u8;
        b >>= 8
    }
    n
}
pub(crate) fn take(b: &mut Bag, k: usize) {
    assert!(count(*b, k) > 0);
    *b -= one(k)
}
pub(crate) fn add(b: &mut Bag, k: usize) {
    assert!(count(*b, k) < 240);
    *b += one(k)
}
// Keep the wire codes for the first three lanes. Lane four occupies
// bytes 57..61. Its medium slime can have an independent attack phase.
pub(crate) const STEW: usize = 62;
pub(crate) const LEAF_M: usize = 63;
pub(crate) fn loc(base: usize, j: usize) -> usize {
    if j == 4 {
        assert!(matches!(base, HP | SHIELD | VUL | WEAK));
        EXTRA_HP + base / 3
    } else if j < 3 {
        base + j
    } else {
        assert_eq!(j, 3);
        match base {
            HP => 57,
            SHIELD => 58,
            VUL => 59,
            WEAK => 60,
            SLIME => 61,
            _ => unreachable!(),
        }
    }
}
pub(crate) const HP: usize = 0;
pub(crate) const SHIELD: usize = 3;
pub(crate) const VUL: usize = 6;
pub(crate) const WEAK: usize = 9;
pub(crate) const PH: usize = 12;
pub(crate) const BOOST: usize = 13;
pub(crate) const GATE: usize = 14; // Artifact, or public flag for a spent roar
pub(crate) const PW: usize = 15;
pub(crate) const PV: usize = 16;
pub(crate) const STR: usize = 17;
pub(crate) const E: usize = 18;
pub(crate) const D: usize = 19;
pub(crate) const USED: usize = 20;
pub(crate) const KEEP: usize = 21;
pub(crate) const NO_DRAW: usize = 22;
pub(crate) const TOP: usize = 23;
// The first card to draw is at TOP. The rest retain their known order.
pub(crate) const TAIL: usize = 53;
pub(crate) fn push_top(s: &mut State, k: usize) {
    assert_eq!(s.x[TAIL + 3], 0);
    s.x.copy_within(TAIL..TAIL + 3, TAIL + 1);
    s.x[TAIL] = s.x[TOP];
    s.x[TOP] = 1 + k as u8;
}
pub(crate) fn pop_top(s: &mut State) {
    s.x[TOP] = s.x[TAIL];
    s.x.copy_within(TAIL + 1..TAIL + 4, TAIL);
    s.x[TAIL + 3] = 0;
}
pub const CHOICE: usize = 24;
pub(crate) const RAMP: usize = 25;
pub(crate) const POT: usize = 26;
pub(crate) const WAIT: usize = 27;
pub(crate) const SLIME: usize = 28;
pub const KEYS: usize = 384;
pub(crate) const PUZZLE: usize = 139;
pub(crate) const PAPER_PHROG: usize = 140;
pub(crate) const DARK: usize = 68;
pub(crate) const RIPPLE: usize = 69;
pub(crate) const GRIP: usize = 70;
pub(crate) const NEXT_FREE: usize = 71;
pub(crate) const BRACE: usize = 72;
pub(crate) const PAPER: usize = 73;
pub(crate) fn exhaust_draw(z: &mut State) -> u8 {
    if z.x[ASH] > 0 {
        z.x[ASH] += 1
    }
    let extra = on_exhaust(z);
    if z.x[PAPER] == 0 {
        return extra;
    }
    z.x[PAPER] += 1;
    if z.x[PAPER] > 5 {
        z.x[PAPER] = 1;
        return extra + 1;
    }
    extra
}
pub const PHOTON8: u8 = 209;
pub const SOLAR8: u8 = 210;
pub const DOOR8: u8 = 211;
pub const STAR_LO: usize = 371;
pub const STAR_HI: usize = 372;
pub const DID_DOOM: usize = 373;
pub(crate) const PUT_HAND: u8 = 22;
pub(crate) const THROW: u8 = 13;
pub(crate) fn dark(z: &mut State) {
    if z.x[DARK] > 0 {
        if let Some(j) = (0..4)
            .filter(|&j| z.x[loc(HP, j)] > 0)
            .min_by_key(|&j| z.x[loc(HP, j)])
        {
            z.hit(j, z.x[DARK].saturating_mul(6))
        }
    }
    z.x[DARK] = 1
}
pub(crate) fn after_throw(z: &mut State) {
    if z.x[CHOICE] == PUT_HAND && size(z.h) <= 1 {
        if z.h != 0 {
            let k = z.h.trailing_zeros() as usize / 8;
            push_top(z, k);
            add(&mut z.b, k);
            z.h = 0;
        }
        z.x[D] += z.x[RAGE];
        fan(z);
        let held = core::mem::take(&mut z.x[WAIT]) as usize - 1;
        dispose(z, held);
        z.x[CHOICE] = 0;
    }
    if z.x[CHOICE] == THROW && size(z.h) <= 1 {
        z.x[D] += z.x[RAGE];
        fan(z);
        z.r += z.h;
        z.h = 0;
        add(&mut z.r, z.x[WAIT] as usize - 1);
        z.x[WAIT] = 0;
        z.x[CHOICE] = 0
    }
}
pub(crate) const ORICHALCUM: usize = 48;
pub(crate) const TANGLED: usize = 49;
pub(crate) const INFERNO: usize = 50;
pub(crate) const BURN: usize = 51;
pub(crate) fn ethereal(c: Card) -> bool {
    matches!(c.kind, 3 | 33 | 36 | VOID8)
}
pub(crate) fn spines(m: u8, j: usize) -> bool {
    (m as usize + 2 * j) % 3 == 1
}
pub(crate) fn slime_attack(s: State, j: usize) -> u8 {
    let m = s.x[PH];
    match s.x[loc(SLIME, j)] {
        1 => 5,
        2 => {
            if m & 1 == 0 {
                0
            } else {
                4
            }
        }
        3 => {
            if s.x[61] != 0 {
                9 * s.x[LEAF_M]
            } else if m < 2 {
                0
            } else {
                9
            }
        }
        4 => {
            if m < 2 {
                0
            } else {
                12
            }
        }
        _ => unreachable!(),
    }
}
pub(crate) fn slime_move(g: &Game, s: &mut State) -> u8 {
    let m = s.x[PH];
    let leaf = (m & 1) ^ 1;
    let mut growth = 0;
    let mut twig = false;
    for j in 0..4 {
        if s.x[loc(HP, j)] == 0 {
            continue;
        }
        match s.x[loc(SLIME, j)] {
            1 => (),
            2 => {
                if m & 1 == 0 {
                    growth += 1
                }
            }
            3 => {
                if if s.x[61] != 0 {
                    s.x[LEAF_M] == 0
                } else {
                    m < 2
                } {
                    growth += 2
                }
            }
            4 => {
                twig = true;
                if m < 2 {
                    growth += 1
                }
            }
            _ => unreachable!(),
        }
    }
    let k = (0..g.n).find(|&j| g.cards[j].kind == 25).unwrap();
    for _ in 0..growth {
        add(&mut s.r, k)
    }
    if s.x[61] != 0 {
        s.x[LEAF_M] ^= 1
    }
    s.x[PH] = leaf + if m < 2 { 2 } else { 0 };
    if twig && m / 2 == 1 {
        (1 << leaf) | (1 << (leaf + 4))
    } else {
        0
    }
}
#[derive(Clone, Copy, Eq, PartialEq, Hash, Debug)]
pub struct State {
    pub h: Bag,
    pub b: Bag,
    pub r: Bag,
    pub x: [u8; KEYS],
}
impl State {
    pub fn won(&self) -> bool {
        if self.x[REFLECTED] != 0 {
            return false;
        }
        defeated(&self.x)
            || self.x[0] == 0
                && self.x[1] == 0
                && self.x[2] == 0
                && self.x[57] == 0
                && self.x[EXTRA_HP] == 0
                && !matches!(self.x[FORK], SURPRISE | BROOD)
                && self.x[DEFER] == 0
    }
    pub(crate) fn hit(&mut self, j: usize, n: u8) {
        if j == 4 && self.x[EXTRA_HP] == 0 {
            return;
        }
        let (paid, shield) = absorb(255, self.x[loc(SHIELD, j)], n);
        let mut paid = 255 - paid;
        if paid > 0 && self.x[SLIP] & (1 << j) != 0 {
            self.x[SLIP] &= !(1 << j);
            paid = 1
        }
        if self.x[SHELL] > 0 {
            paid = paid.min(self.x[SHELL] - 1);
            self.x[SHELL] -= paid
        }
        self.x[loc(SHIELD, j)] = shield;
        self.x[loc(HP, j)] = self.x[loc(HP, j)].saturating_sub(paid);
        if self.x[SHRIEK] != 0 && self.x[0] <= self.x[SHRIEK] && self.x[0] != 0 {
            self.x[SHRIEK] = 0;
            self.x[PH] = 2
        }
        if self.x[loc(HP, j)] == 0 {
            retrieve(self, j);
            if j < 4 {
                self.x[DOOMED + j] = 0;
                self.x[SNAP8 + j] = 0;
                self.x[POISON_T + j] = 0;
                self.x[DOOM_T + j] = 0;
                self.x[DEBIL_T + j] = 0;
            }
            self.x[loc(SHIELD, j)] = 0;
            self.x[loc(VUL, j)] = 0;
            self.x[loc(WEAK, j)] = 0;
        }
    }
}
#[derive(Clone, Copy, Default, Debug, Hash, PartialEq, Eq)]
pub struct Card {
    pub kind: u8,
    pub up: u8,
    pub energy: u8,
    pub hit: u8,
    pub block: u8,
    pub target: u8,
}
#[derive(Clone, Default)]
pub struct Game {
    pub enemy: u8,
    pub n: usize,
    pub cards: [Card; TYPES],
    pub strikes: u8,
    pub razor: bool,
    pub plus: [Card; TYPES],
    pub bins: [u8; TYPES],
}
#[derive(Clone, Copy, Debug, Hash, PartialEq, Eq)]
pub struct Move {
    pub state: State,
    pub cost: u8,
    pub draw: u8,
    pub after: usize,
    pub intents: u8,
    pub turn: bool,
}
impl Move {
    pub(crate) fn new(s: State) -> Self {
        Self {
            state: s,
            cost: 0,
            draw: 0,
            after: TYPES,
            intents: 0,
            turn: false,
        }
    }
}
