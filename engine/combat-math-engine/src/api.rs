//! Checked small-scenario API. Bulk adapters validate their larger profiles separately.
use crate::*;
pub const SCHEMA: &str = "combat-math/6/v0.113.0";
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Fault {
    Illegal,
    Unsupported,
    Limit,
}
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Boundary {
    Decision,
    Chance,
    Choice,
    Forced,
    Terminal { dead: bool, loss: u16 },
}
#[derive(Clone, Copy, Debug, Eq, PartialEq, Hash)]
pub struct Snapshot {
    edge: Move,
    hp: u16,
    loss: u16,
    fuel: u16,
}
#[derive(Clone, Copy)]
pub struct Frame<'a> {
    game: &'a Game,
    key: Snapshot,
}
impl Default for State {
    fn default() -> Self {
        Self {
            h: 0,
            b: 0,
            r: 0,
            x: [0; KEYS],
        }
    }
}
impl Game {
    pub fn check_table(&self, version: &str) -> Result<(), Fault> {
        if version != SCHEMA {
            return Err(Fault::Unsupported);
        }
        if self.n > TYPES {
            return Err(Fault::Limit);
        }
        for (j, &c) in self.cards[..self.n].iter().enumerate() {
            if c.kind > 126 && !matches!(c.kind, INJURY..=DOOR8)
                || c.up > 1
                || c.target > 3
                || if !self.razor && self.bins[j] != 0 {
                    // High bit denotes a permanent distinct printed variant.
                    let price = self.bins[j] < 128;
                    let origin = usize::from((self.bins[j] & 127).wrapping_sub(1));
                    origin >= j
                        || self.bins[origin] != 0
                        || self.cards[origin] != c
                        || price && (c.hit == 0 || c.energy == 0)
                } else {
                    self.cards[..j]
                        .iter()
                        .any(|a| (a.kind, a.up) == (c.kind, c.up))
                }
            {
                return Err(Fault::Unsupported);
            }
            if let Some(r) = recipe(c) {
                if (r.fee, r.strike, r.guard, r.target) != (c.energy, c.hit, c.block, c.target) {
                    return Err(Fault::Unsupported);
                }
            }
        }
        Ok(())
    }
    /// Start a bounded synthetic encounter without importing a physical save.
    pub fn start(
        &self,
        version: &str,
        hand: Bag,
        bag: Bag,
        foes: [u8; 3],
        hp: u16,
        fuel: u16,
    ) -> Result<Frame<'_>, Fault> {
        self.check_table(version)?;
        if self.enemy != 7 || self.razor || foes[2] != 0 || foes[..2].contains(&0) || hp == 0 {
            return Err(Fault::Unsupported);
        }
        if (self.n < TYPES && (hand | bag) >> (8 * self.n) != 0) || fuel > 128 {
            return Err(Fault::Limit);
        }
        let total = |v: Bag| v.to_le_bytes().into_iter().map(u16::from).sum::<u16>();
        if total(hand) > 10 || total(hand) + total(bag) > 28 {
            return Err(Fault::Limit);
        }
        for &c in &self.cards[..self.n] {
            let expected = match c.kind {
                0 => (1, 6 + 3 * c.up, 0, 1),
                1 => (1, 0, 5 + 3 * c.up, 0),
                5 => (1, 5 + 2 * c.up, 5 + 2 * c.up, 1),
                12 => (1, 5 + 2 * c.up, 0, 1),
                19 => (1, 9 + 3 * c.up, 0, 1),
                28 => (0, 0, 0, 0),
                49 => (2 - c.up, 0, 0, 0),
                43 | 121 => continue,
                _ => return Err(Fault::Unsupported),
            };
            if expected != (c.energy, c.hit, c.block, c.target) {
                return Err(Fault::Unsupported);
            }
        }
        if self.cards[..self.n].iter().enumerate().any(|(k, c)| {
            c.kind == 49
                && (count(hand, k) > 1
                    || count(bag, k) > 1
                    || count(hand, k) + count(bag, k) > 1
                    || self.cards[..self.n]
                        .iter()
                        .any(|&v| v.kind == 49 && v.up != c.up || v.hit != 0 && !can_force(v)))
        }) {
            return Err(Fault::Unsupported);
        }
        let mut s = State {
            h: hand,
            b: bag,
            ..Default::default()
        };
        s.x[..3].copy_from_slice(&foes);
        s.x[E] = 3;
        Ok(Frame {
            game: self,
            key: Snapshot {
                edge: Move::new(s),
                hp,
                loss: 0,
                fuel,
            },
        })
    }
}
impl<'a> Frame<'a> {
    /// A key is scoped to one immutable Game. Copy the frame to fork.
    pub fn key(&self) -> Snapshot {
        self.key
    }
    pub fn loss(&self) -> u16 {
        self.key.loss
    }
    pub fn boundary(&self) -> Boundary {
        let m = self.key.edge;
        if self.key.hp == 0 || m.state.won() {
            return Boundary::Terminal {
                dead: self.key.hp == 0,
                loss: self.key.loss,
            };
        }
        if m.draw != 0 || m.state.x[FORK] != 0 {
            return Boundary::Chance;
        }
        if forced_only(&m.state) {
            return Boundary::Forced;
        }
        if m.state.x[CHOICE] != 0 {
            return Boundary::Choice;
        }
        Boundary::Decision
    }
    pub fn state(&self) -> Result<State, Fault> {
        match self.boundary() {
            Boundary::Chance | Boundary::Forced => Err(Fault::Illegal),
            _ => Ok(self.key.edge.state),
        }
    }
    pub fn menu(&self) -> Vec<u8> {
        if !matches!(self.boundary(), Boundary::Decision | Boundary::Choice) {
            return Vec::new();
        }
        let mut a = [0; 96];
        let n = legal(self.game, self.key.edge.state, &mut a);
        a[..n].to_vec()
    }
    pub fn play(self, a: u8) -> Result<Self, Fault> {
        if !self.menu().contains(&a) {
            return Err(Fault::Illegal);
        }
        self.next(a)
    }
    pub fn resume(self) -> Result<Self, Fault> {
        if self.boundary() != Boundary::Forced {
            return Err(Fault::Illegal);
        }
        self.next(0)
    }
    fn next(mut self, a: u8) -> Result<Self, Fault> {
        self.key.fuel = self.key.fuel.checked_sub(1).ok_or(Fault::Limit)?;
        let m = play(self.game, self.key.edge.state, a);
        let paid = self.key.hp.min(m.cost as u16);
        self.key.loss += paid;
        self.key.hp -= paid;
        self.key.edge = m;
        Ok(self)
    }
    pub fn shots(&self) -> Result<Shot, Fault> {
        if self.boundary() != Boundary::Chance {
            return Err(Fault::Illegal);
        }
        Shot::from_move(self.game, self.key.edge)
    }
    pub fn outcomes(self) -> Result<(u64, Vec<(Self, u64)>), Fault> {
        if self.boundary() != Boundary::Chance {
            return Err(Fault::Illegal);
        }
        let (d, v) = branches(self.game, self.key.edge, false);
        Ok((
            d,
            v.into_iter()
                .map(|(s, w)| {
                    let mut row = self;
                    row.key.edge = Move::new(s);
                    (row, w)
                })
                .collect(),
        ))
    }
}
pub fn forced_only(s: &State) -> bool {
    s.x[ROLL_PENDING] != 0 || (s.x[STAMPEDE] == 2 && s.x[CHOICE] == 0) || s.x[REFLECTED] > 0
}
