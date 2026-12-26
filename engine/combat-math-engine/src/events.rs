//! Ordered attack continuations. An internal target ticket is not a player action.
use crate::*;

/// Short synchronous reactions run before the interrupted caller continues.
/// Long reactions use a saved Move, the choice lanes, or the Volley PC.
pub(crate) enum Signal {
    AttackComplete(Card),
    Died(u8),
    TurnCleanup,
}
#[inline]
pub(crate) fn dispatch(s: &mut State, signal: Signal) {
    match signal {
        Signal::AttackComplete(c) => {
            watch_card(s, c);
            fan(s);
        }
        Signal::Died(enemy) => after_death(enemy, s),
        Signal::TurnCleanup => settle(&mut s.x),
    }
}
fn after_death(enemy: u8, s: &mut State) {
    event(Event::EnemyDeath);
    if enemy == 107 && !s.won() {
        event(Event::AllyReaction);
        s.x[STUN] = 1;
        s.x[BOOST] += 5;
    }
    if enemy == 110 && s.x[0] == 0 {
        s.x[SLIME] = 0;
    }
    if (enemy == 111 || enemy == FOG) && s.x[0] == 0 {
        s.hit(1, 255);
    }
}

/// Forced-play capabilities. No suspended card selections inside an automatic play.
pub fn can_force(c: Card) -> bool {
    match c.target {
        1 | 2 => matches!(
            c.kind,
            0 | 2
                | 4
                | 5
                | 6
                | 11
                | 12
                | 13
                | 14
                | 17
                | 23
                | 24
                | 26
                | 29
                | 30
                | 38
                | 39
                | 42
                | 47
                | 48
                | 50
                | SALE
                | FIGHT
                | 58
                | 115
        ),
        3 => recipe(c).is_some_and(|r| r.random > 0),
        _ => false,
    }
}

/// Compact, hashable program counter. All targets belong to one hidden resolution.
#[derive(Clone, Copy, Debug, Eq, PartialEq, Hash)]
pub struct Volley {
    card: Card,
    remaining: u8,
    enemy: u8,
    base: u16,
    width: u8,
}
impl Volley {
    fn begin(s: &mut State, c: Card, enemy: u8) -> Self {
        let remaining = recipe(c).map_or(3 + c.up, |r| r.random);
        let base = c.hit as u16 + s.x[STR] as u16 + s.x[VIGOR] as u16;
        s.x[VIGOR] = 0;
        Self {
            card: c,
            remaining,
            enemy,
            base,
            width: if s.x[61] != 0 { 4 } else { 3 },
        }
    }
    pub fn remaining(&self) -> u8 {
        self.remaining
    }
    fn unit(&self) -> u64 {
        if self.width == 4 {
            12
        } else {
            6
        }
    }
    fn live(&self, s: &State) -> u8 {
        (0..self.width)
            .filter(|&j| s.x[loc(HP, j as usize)] > 0)
            .fold(0, |bits, j| bits | (1 << j))
    }
    fn apply(self, mut y: State, j: usize) -> Result<(Self, State), Fault> {
        if self.remaining == 0 || j >= self.width as usize || y.x[loc(HP, j)] == 0 {
            return Err(Fault::Illegal);
        }
        let i = self.enemy;
        let scale = if (i == 103 && y.x[PH] != 0) || (i == 110 && y.x[SLIME] != 0) {
            70
        } else if y.x[PW] > 0 {
            75
        } else {
            100
        };
        let factor = if y.x[loc(VUL, j)] > 0 {
            6 + y.x[PAPER_PHROG] + y.x[CRUEL]
        } else {
            4
        };
        event(Event::RandomHit);
        let damage = (self.base as u32 * factor as u32 * scale / 400).min(255) as u8;
        y.hit(j, damage);
        if i == 105 && spines(y.x[PH], j) {
            y.x[REFLECTED] += 2u8.saturating_sub(y.x[D]);
            y.x[D] = y.x[D].saturating_sub(2);
        }
        if y.x[loc(HP, j)] == 0 {
            dispatch(&mut y, Signal::Died(i))
        }
        let left = if self.live(&y) == 0 {
            0
        } else {
            self.remaining - 1
        };
        if left == 0 {
            dispatch(&mut y, Signal::AttackComplete(self.card));
        }
        Ok((
            Self {
                remaining: left,
                ..self
            },
            y,
        ))
    }
}

/// Testing/inspection only. Never expose the partially resolved state as a decision.
#[derive(Clone, Copy, Debug, Eq, PartialEq, Hash)]
pub struct Shot {
    pc: Volley,
    state: State,
}
impl Shot {
    pub fn targets(&self) -> u8 {
        if self.pc.remaining == 0 {
            0
        } else {
            self.pc.live(&self.state)
        }
    }
    pub fn remaining(&self) -> u8 {
        self.pc.remaining
    }
    pub fn resolve(self, j: usize) -> Result<Self, Fault> {
        let (pc, state) = self.pc.apply(self.state, j)?;
        Ok(Self { pc, state })
    }
    pub fn finish(self) -> Result<State, Fault> {
        if self.pc.remaining != 0 {
            return Err(Fault::Illegal);
        }
        Ok(self.state)
    }
    pub(crate) fn from_move(g: &Game, m: Move) -> Result<Self, Fault> {
        if m.state.x[FORK] != SWORD || m.after >= g.n || g.razor {
            return Err(Fault::Unsupported);
        }
        let mut state = m.state;
        state.x[FORK] = 0;
        add(&mut state.r, m.after);
        let pc = Volley::begin(&mut state, g.cards[m.after], g.enemy);
        Ok(Self { state, pc })
    }
}

pub(crate) fn toss(mut s: State, c: Card, i: u8, reverse: bool) -> (u64, Mass) {
    let mut pc = Volley::begin(&mut s, c, i);
    let unit = pc.unit();
    let den = unit.pow(pc.remaining as u32);
    let mut v = vec![(s, 1)];
    // At each depth all live rows have exactly the same PC. Dead rows absorb remaining mass.
    while pc.remaining > 0 {
        let mut next = Vec::new();
        for (y, w) in v {
            let live = pc.live(&y);
            let count = live.count_ones() as u64;
            if count == 0 {
                merge(&mut next, y, w * unit);
                continue;
            }
            for a in 0..pc.width {
                let j = if reverse { pc.width - 1 - a } else { a };
                if live & (1 << j) == 0 {
                    continue;
                }
                let (_, q) = pc.apply(y, j as usize).expect("live ticket");
                merge(&mut next, q, w * (unit / count))
            }
        }
        v = next;
        pc.remaining -= 1;
    }
    (den, v)
}
