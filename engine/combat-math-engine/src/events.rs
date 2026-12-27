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
pub(crate) fn finish_damage(g: &Game, before: State, after: &mut State) {
    if g.enemy == 113 && before.x[0] != 0 && after.x[0] == 0 && !defeated(&after.x) {
        assert!(after.x[FORK] == 0 || after.x[FORK] == SURPRISE);
        after.x[FORK] = SURPRISE;
    }
    collapse(g, after);
    for j in 0..4 {
        if before.x[loc(HP, j)] != 0 && after.x[loc(HP, j)] == 0 {
            dispatch(after, Signal::Died(g.enemy));
        }
    }
    if grip_dead(g, after) {
        after.x[GRIP] = 0
    }
}
fn after_death(enemy: u8, s: &mut State) {
    if (matches!(enemy, 115 | SMALL_MIX) && s.x[2] == 0)
        || (matches!(enemy, 116 | MEDIUM_TWIG | MEDIUM_LEAF) && s.x[1] == 0)
    {
        s.x[GRIP] = 0
    }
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
                | 16
                | 17
                | PILLAGE
                | HOWL
                | SPIRAL
                | MANGLE
                | TEAR
                | CLASH
                | THRASH
                | FLAME
                | PACT
                | 19
                | 20
                | 23
                | 27
                | 31
                | 44
                | SLAM
                | MIND
                | WIND
                | FLASH
                | LAST_STRIKE
                | DAGGER_SPRAY
                | GREED
                | WAH_HAMMER
                | WAH_BLAST8
                | WAH_KI
                | FEED
                | SHIV
                | LEADING
                | WAH_CHO
                | DEBILITATE8
                | OMNI8
                | PHOTON8
                | SOLAR8
                | SWEEP
                | WAH_TOUCH8
                | KI_WHIP8
                | BACKSTAB
                | SUCKER
                | CELESTIAL
                | BOW_SMACK8
                | SLICE8
                | EYES
                | BEAM_CELL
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
        ),
        3 => c.kind == SWORD || recipe(c).is_some_and(|r| r.random > 0),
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
pub(crate) const AT_LAUNCH: usize = 340;
pub(crate) const LAUNCH_STR: usize = 341;
impl Volley {
    fn begin(s: &mut State, c: Card, enemy: u8) -> Self {
        let remaining = if c.kind == VOLLEY {
            core::mem::take(&mut s.x[RANDOM_X])
        } else {
            recipe(c).map_or(3 + c.up, |r| r.random)
        };
        let nib = core::mem::take(&mut s.x[AT_LAUNCH]);
        let strength = if nib == 0 {
            s.x[STR]
        } else {
            core::mem::take(&mut s.x[LAUNCH_STR])
        };
        let mut base = c.hit as u16 + strength as u16 + s.x[VIGOR] as u16;
        if nib == 2 {
            base *= 2
        }
        if s.x[TRIPLE_HIT] > 0 {
            base *= 3;
            s.x[TRIPLE_HIT] -= 1
        }
        s.x[VIGOR] = 0;
        Self {
            card: c,
            remaining,
            enemy,
            base,
            width: if enemy == SWARM {
                5
            } else if s.x[61] != 0 {
                4
            } else {
                3
            },
        }
    }
    pub fn remaining(&self) -> u8 {
        self.remaining
    }
    fn unit(&self) -> u64 {
        if self.width == 5 {
            60
        } else if self.width == 4 {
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
        let factor = vulnerability(&y, j);
        event(Event::RandomHit);
        let damage = (self.base as u32 * factor as u32 * scale / 400).min(255) as u8;
        y.hit(j, damage);
        hit_counter(&mut y, j);
        if i == 105 && spines(y.x[PH], j) {
            if y.x[D] < 2 {
                impact(&mut y);
                burn(&mut y);
            }
            y.x[REFLECTED] += 2u8.saturating_sub(y.x[D]);
            y.x[D] = y.x[D].saturating_sub(2);
        }
        if y.x[loc(HP, j)] == 0 {
            dispatch(&mut y, Signal::Died(i))
        }
        let left = if self.live(&y) == 0 && !(i == 113 && j == 0) {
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
        if m.state.x[HORN] != 0
            || m.state.x[FORK] != SWORD
            || m.after >= g.n
            || g.razor
            || (g.enemy == 113 && m.state.x[0] != 0)
        {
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
    let mut den = unit.pow(pc.remaining as u32);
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
                let weight = w * (unit / count);
                if i == 113 && j == 0 && q.x[0] == 0 {
                    // Until the mercenary dies it is the only possible target.
                    // Spawn before drawing any subsequent target ticket.
                    assert_eq!(count, 1);
                    assert!(next.is_empty());
                    den *= 25;
                    for k in 0..25 {
                        let mut b = q;
                        surprise_pair(&mut b, if reverse { 24 - k } else { k });
                        next.push((b, weight))
                    }
                } else {
                    merge(&mut next, q, weight)
                }
            }
        }
        v = next;
        pc.remaining -= 1;
    }
    (den, v)
}
