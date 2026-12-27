//! Exact rank decoder for a subset of chance boundaries. The caller supplies
//! the ticket. No state, combat seed or outside randomness is consulted.
use crate::*;

pub struct DealTickets {
    s: State,
    pool: Bag,
    prefix: Bag,
    rest: Bag,
    cards: u8,
    pick: u8,
    sets: u64,
    mask: u8,
    enemy: u8,
    den: u64,
    after: usize,
}
impl DealTickets {
    pub fn new(g: &Game, m: Move) -> Option<Self> {
        let x = &m.state.x;
        if m.draw == 0
            || x[FORK] != 0
            || x[KUSA_WAIT] != 0
            || x[AFTER_ATTACK] != 0
            || x[COPY_WAIT] != 0
            || x[AUTOSTRIKE] != 0
            || (m.turn && x[RECOVER] != 0)
        {
            return None;
        }
        let (s, k) = prepare(m);
        let n = size(s.b);
        let (pool, prefix, rest, pick) = if n >= k {
            (s.b, 0, s.r, k)
        } else {
            (s.r, s.b, 0, (k - n).min(size(s.r)))
        };
        let cards = size(pool);
        let sets = choose(cards, pick);
        let den = sets * phase_sum(g.enemy, m.intents);
        Some(Self {
            s,
            pool,
            prefix,
            rest,
            cards,
            pick,
            sets,
            mask: m.intents,
            enemy: g.enemy,
            den,
            after: m.after,
        })
    }
    pub fn total(&self) -> u64 {
        self.den
    }
    /// Multiplicity below refers to this bag and intent before effect merges.
    /// The integer interval includes duplicate types drawn by distinct slots.
    pub fn resolve(&self, g: &Game, rank: u64) -> (State, u64) {
        assert!(rank < self.den && g.enemy == self.enemy);
        let mut slot = rank % self.sets;
        let mut phase = rank / self.sets;
        let (mut n, mut k, mut total) = (self.cards, self.pick, self.sets);
        let mut pick = 0;
        let mut mult = 1;
        let mut bag = self.pool;
        while k > 0 {
            let j = bag.trailing_zeros() as usize / 8;
            let c = count(bag, j);
            let mut got = 0;
            // Within a physical layer C(n-1,k-1) tickets contain its next slot.
            for _ in 0..c {
                if k == 0 {
                    break;
                }
                let take = total * k as u64 / n as u64;
                if slot < take {
                    total = take;
                    got += 1;
                    k -= 1
                } else {
                    slot -= take;
                    total -= take
                }
                n -= 1;
            }
            mult *= choose(c, got);
            pick += one(j) * got as u128;
            bag -= one(j) * c as u128;
        }
        let mut x = finish(
            self.s,
            (self.prefix + pick, self.pool - pick, self.rest, 1),
            self.after,
        );
        wake_redirect(g, &mut x);
        if self.mask != 0 {
            for i in 0..8 {
                if self.mask & (1 << i) == 0 {
                    continue;
                }
                let w = phase_mass(g.enemy, self.mask, i);
                if phase < w {
                    x.x[PH] = i;
                    mult *= w;
                    break;
                }
                phase -= w;
            }
        }
        (x, mult)
    }
}
#[test]
fn ranks_match_slot_subsets_through_top_reshuffle_and_phase() {
    let mut g = Game::default();
    let mut checks = 0;
    for (enemy, intents) in [(7, 0), (7, 3), (FOG, 12)] {
        g.enemy = enemy;
        for n in 0..=3u8 {
            for top in 0..=n {
                for k in 1..=8 {
                    let mut s = State {
                        h: one(3) * 3,
                        b: one(0) * n as u128 + 2 * one(5),
                        r: one(15) + 2 * one(7) + 2 * one(0),
                        ..Default::default()
                    };
                    for _ in 0..top {
                        push_top(&mut s, 0)
                    }
                    let mut m = Move::new(s);
                    m.draw = k;
                    m.intents = intents;
                    let t = DealTickets::new(&g, m).unwrap();
                    let (d, mut rows) = branches(&g, m, true);
                    assert_eq!(t.total(), d);
                    for q in 0..d {
                        let (a, mass) = t.resolve(&g, q);
                        let r = rows.iter_mut().find(|(b, _)| a == *b).unwrap();
                        assert!(r.1 > 0 && mass >= r.1);
                        r.1 -= 1;
                        checks += 1;
                    }
                    assert!(rows.iter().all(|r| r.1 == 0));
                }
            }
        }
    }
    assert!(checks > 1000);
}
