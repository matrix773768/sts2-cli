//! Build disjoint pre-draw events. A success stops the recursion before
//! any of the uninspected card types, or the next shuffle, are enumerated.
use super::*;

fn choose(n: u8, k: u8) -> u64 {
    if n < k {
        return 0;
    }
    (1..=k.min(n - k)).fold(1, |a, i| a * (n - i + 1) as u64 / i as u64)
}
fn size(b: Bag) -> u8 {
    b.to_le_bytes().iter().sum()
}
fn full(k: usize) -> Bag {
    255 * one(k)
}

// Materialize only one selected cylinder. The rest of the deal never
// needs to be built, even when it has a very large count of completions.
pub fn reveal(g: &Game, mut m: Move, r: &Rule) -> Vec<(State, u64)> {
    assert!(eligible(g, m));
    let s = &mut m.state;
    if size(s.b) < m.draw {
        m.draw -= size(s.b);
        s.h = s.b;
        s.b = s.r;
        s.r = 0;
        m.draw = m.draw.min(size(s.b));
    }
    let prefix = r.held - (s.h & r.mask);
    m.draw -= size(prefix);
    let mut factor = 1;
    let mut fixed = 0;
    for k in 0..g.n {
        if full(k) & r.mask == 0 {
            continue;
        }
        let n = count(s.b, k);
        let p = count(prefix, k);
        factor *= choose(n, p);
        fixed += one(k) * Bag::from(n - p);
    }
    s.h += prefix;
    s.b &= !r.mask;
    s.x[12] = r.phase;
    m.intents = 0;
    let (den, mut rows) = branches(g, m, false);
    assert_eq!(den * factor, r.count);
    for (y, w) in &mut rows {
        y.b += fixed;
        *w *= factor;
        assert!(r.matches(y));
    }
    rows
}
pub(super) fn pure(c: Card) -> bool {
    matches!(
        c.kind,
        0 | 2 | 4 | 5 | 11 | 12 | 14 | 23 | 24 | 29 | 32 | 38 | 58 | 140 | 149 | 152 | 153 | 154
    )
}
pub(super) fn eligible(g: &Game, m: Move) -> bool {
    let s = m.state;
    // Only ordinary public draws with no intervening event. All admitted
    // intent masks have equal positive weights. No hand-sensitive hooks.
    if !m.turn
        || m.draw != 5
        || m.after != TYPES
        || s.h != 0
        || g.razor
        || !matches!(
            g.enemy,
            0 | 4 | 7 | 18 | 19 | 100..=105 | 107 | 109 | 112 | 113 | 119 | 125 | 126
        )
        || size(s.b) + size(s.r) > 32
        || s.won()
    {
        return false;
    }
    if s.x.iter().enumerate().any(|(k,&v)|v!=0 && !((196..212).contains(&k) && matches!(v>>4,1|2)) && !matches!(k,
          0..=19|26|28..=32|37|39|41..=45|48|49|69|73|74|78|80|82..=85|107|111..=114|116|123|125|126|
          140|158|159|169..=172|180..=182|220|222|223|230)) {return false}
    !g.cards[..g.n]
        .iter()
        .any(|c| matches!(c.kind, 53 | 148 | 150 | 172 | 176 | 200))
}
fn phases(m: Move) -> Vec<u8> {
    if m.intents == 0 {
        vec![m.state.x[12]]
    } else {
        (0..8).filter(|&i| m.intents & (1 << i) != 0).collect()
    }
}

#[derive(Clone, Debug)]
pub struct Rule {
    pub phase: u8,
    pub mask: Bag,
    pub held: Bag,
    pub now: Vec<u8>,
    pub next: Vec<u8>,
    pub extra: u8,
    pub count: u64,
    pub base: u8,
    pub refunds: u64,
}
impl Rule {
    pub fn matches(&self, s: &State) -> bool {
        s.x[12] == self.phase && s.h & self.mask == self.held
    }
    pub fn path(&self, s: &State) -> Vec<u8> {
        let mut p = self.now.clone();
        if self.extra != 0 && count(s.h, (self.extra - 1) as usize / 4) > 0 {
            assert_eq!(p.pop(), Some(0));
            p.extend([self.extra, 0])
        }
        p
    }
}
pub struct Split {
    pub den: u64,
    pub rules: Vec<Rule>,
    pub rows: Vec<(State, u64)>,
}
impl Split {
    pub fn regular(g: &Game, m: Move) -> Self {
        let (den, rows) = branches(g, m, false);
        assert!(den > 0 && den == rows.iter().map(|r| r.1).sum::<u64>());
        Self {
            den,
            rows,
            rules: vec![],
        }
    }
}

// Only cards whose effects do not inspect the leftover hand or piles.
// A concrete game with a superhand can replay the same deterministic hits.
// The real engine handles energy, weakness, defense, phases and vulnerability.
fn hit(g: &Game, s: State, a: u8) -> Option<State> {
    let m = play(g, s, a);
    (m.cost == 0
        && m.draw == 0
        && !m.turn
        && m.state.x[FORK] == 0
        && m.state.x[CHOICE] == 0
        && !forced_only(&m.state))
    .then_some(m.state)
}
fn lethal(g: &Game, s: State, depth: u8, path: &mut Vec<u8>) -> bool {
    if s.won() {
        return true;
    }
    if depth == 0 {
        return false;
    }
    let mut moves = [0; 96];
    let n = legal(g, s, &mut moves);
    for &a in &moves[..n] {
        if !(1..=64).contains(&a) || !pure(g.cards[(a - 1) as usize / 4]) {
            continue;
        }
        if let Some(t) = hit(g, s, a) {
            path.push(a);
            if lethal(g, t, depth - 1, path) {
                return true;
            }
            path.pop();
        }
    }
    false
}

struct Bridge {
    now: Vec<u8>,
    next: Vec<u8>,
    extra: u8,
    fee: u8,
    less: u8,
}
// The second draw receives every known card in a short residual bag.
// For longer bags we subtract every possibly missed slot, per type.
// Any later shuffle supplies extras only. Require one common kill
// script across all next intents.
fn sure(g: &Game, m: Move, minhand: Bag) -> Option<Vec<u8>> {
    if !eligible(g, m) || minhand == 0 || (0..g.n).any(|k| count(m.state.b, k) < count(minhand, k))
    {
        return None;
    }
    let mut result = None;
    for phase in phases(m) {
        let mut s = m.state;
        s.x[12] = phase;
        s.h = minhand;
        s.b = 0;
        let mut p = vec![];
        if !lethal(g, s, 4, &mut p) {
            return None;
        }
        if result.as_ref().is_some_and(|old| old != &p) {
            return None;
        }
        result = Some(p);
    }
    result
}
fn bridge(g: &Game, s: State, minhand: Bag, bonus: u8) -> Option<Bridge> {
    if s.x[73] != 0 || minhand == 0 || s.x[..3].iter().filter(|&&v| v != 0).count() != 1 {
        return None;
    }
    fn search(
        g: &Game,
        s: State,
        minhand: Bag,
        bonus: u8,
        path: &mut Vec<u8>,
        best: &mut Option<Bridge>,
    ) {
        if best.as_ref().is_some_and(|b| b.fee == 0) {
            return;
        }
        let mut acts = [0; 96];
        let n = legal(g, s, &mut acts);
        // Focused assault first, then use remaining energy to defend.
        if path.len() < 4 {
            for &a in &acts[..n] {
                if !(1..=64).contains(&a) {
                    continue;
                }
                let c = g.cards[(a - 1) as usize / 4];
                if !pure(c) && c.kind != 1 {
                    continue;
                }
                if let Some(t) = hit(g, s, a) {
                    if t.won() {
                        continue;
                    }
                    path.push(a);
                    search(g, t, minhand, bonus, path, best);
                    path.pop();
                }
            }
        }
        if !acts[..n].contains(&0) {
            return;
        }
        let m = play(g, s, 0);
        if best.as_ref().is_some_and(|b| b.fee <= m.cost) {
            return;
        }
        if let Some(next) = sure(g, m, minhand) {
            let mut now = path.clone();
            now.push(0);
            let mut b = Bridge {
                now,
                next,
                extra: 0,
                fee: m.cost,
                less: 0,
            };
            // A previously uninspected Defend is optional. Only exercise
            // when it leaves exactly the same guaranteed terminal script.
            if bonus != 0 && m.cost > 0 {
                let mut z = s;
                z.h += one((bonus - 1) as usize / 4);
                let mut a = [0; 96];
                let len = legal(g, z, &mut a);
                if a[..len].contains(&bonus) {
                    if let Some(t) = hit(g, z, bonus) {
                        let cheaper = play(g, t, 0);
                        if cheaper.cost < m.cost
                            && sure(g, cheaper, minhand).as_ref() == Some(&b.next)
                        {
                            b.extra = bonus;
                            b.less = m.cost - cheaper.cost
                        }
                    }
                }
            }
            *best = Some(b);
        }
    }
    let mut best = None;
    search(g, s, minhand, bonus, &mut vec![], &mut best);
    best
}

struct Hand<'a> {
    g: &'a Game,
    base: State,
    pool: Bag,
    order: Vec<usize>,
    residual: u8,
    result: Split,
    limit: u8,
    attempts: usize,
    reserve: u128,
}
impl Hand<'_> {
    fn walk(&mut self, i: usize, remain: Bag, left: u8, mask: Bag, pick: Bag, weight: u64) {
        let available = size(remain);
        if left > available {
            return;
        }
        let slots = choose(available, left);
        let mut s = self.base;
        s.h += pick;
        s.b = self.pool - pick;
        let classified = s.h & mask;
        let mut script = vec![];
        // Check a newly included attack, or the fixed pre-shuffle prefix.
        let attack = if i == 0 {
            s.h != 0
        } else {
            let j = self.order[i - 1];
            count(pick, j) > 0 && pure(self.g.cards[j])
        };
        if attack && lethal(self.g, s, 4, &mut script) {
            self.result.rules.push(Rule {
                phase: s.x[12],
                mask,
                held: classified,
                now: script,
                next: vec![],
                extra: 0,
                count: slots * weight,
                base: 0,
                refunds: 0,
            });
            return;
        }
        if self.limit > 1 && self.residual > 0 && self.attempts < 64 && i > 0 {
            let last = self.order[i - 1];
            let mut floor = 0;
            for &k in &self.order[..i] {
                let c = count(s.b, k).saturating_sub(self.residual.saturating_sub(5));
                if pure(self.g.cards[k]) {
                    floor += one(k) * Bag::from(c)
                }
            }
            if floor != 0 && (pure(self.g.cards[last]) || self.g.cards[last].kind == 1) {
                self.attempts += 1;
                let bonus = (0..self.g.n)
                    .find(|&k| {
                        self.g.cards[k].kind == 1
                            && count(self.base.h, k) == 0
                            && count(remain, k) > 0
                            && left > 0
                    })
                    .map_or(0, |k| 1 + 4 * k as u8);
                // Only already inspected slots are part of the guaranteed hand.
                let mut small = s;
                small.b = floor;
                if let Some(b) = bridge(self.g, small, floor, bonus) {
                    let refunds = if b.extra == 0 {
                        0
                    } else {
                        let n = count(remain, (b.extra - 1) as usize / 4);
                        (slots - choose(available - n, left)) * weight * u64::from(b.less)
                    };
                    let debit =
                        u128::from(u64::from(b.fee) * slots * weight - refunds) * u128::from(HP);
                    if debit <= self.reserve {
                        self.reserve -= debit;
                        self.result.rules.push(Rule {
                            phase: s.x[12],
                            mask,
                            held: classified,
                            now: b.now,
                            next: b.next,
                            extra: b.extra,
                            count: slots * weight,
                            base: b.fee,
                            refunds,
                        });
                        return;
                    }
                }
            }
        }
        if left == 0 {
            self.result.rows.push((s, weight));
            return;
        }
        let j = self.order[i];
        let num = count(remain, j);
        for take in (0..=left.min(num)).rev() {
            self.walk(
                i + 1,
                remain & !full(j),
                left - take,
                mask | full(j),
                pick + one(j) * Bag::from(take),
                weight * choose(num, take),
            );
        }
    }
}

pub fn partition(g: &Game, m: Move, level: u8, bank: u64) -> Split {
    if level == 0 || !eligible(g, m) {
        return Split::regular(g, m);
    }
    let mut s = m.state;
    let mut left = m.draw;
    if size(s.b) < left {
        left -= size(s.b);
        s.h = s.b;
        s.b = s.r;
        s.r = 0;
        left = left.min(size(s.b));
    }
    let pool = s.b;
    let mut order: Vec<_> = (0..g.n).filter(|&j| count(pool, j) > 0).collect();
    order.sort_by_key(|&k| {
        (
            !pure(g.cards[k]),
            g.cards[k].kind != 1,
            std::cmp::Reverse(count(pool, k)),
            k,
        )
    });
    let intents = phases(m);
    let den = choose(size(pool), left) * intents.len() as u64;
    let reserve = if level >= 3 {
        u128::from(den) * u128::from(bank)
    } else {
        u128::MAX
    };
    let mut h = Hand {
        g,
        base: s,
        pool,
        order,
        residual: size(pool) - left,
        limit: level,
        attempts: 0,
        reserve,
        result: Split {
            den,
            rows: vec![],
            rules: vec![],
        },
    };
    for phase in intents {
        h.base.x[12] = phase;
        h.walk(0, pool, left, 0, 0, 1)
    }
    let r = h.result;
    assert_eq!(
        den,
        r.rows.iter().map(|z| z.1).sum::<u64>() + r.rules.iter().map(|z| z.count).sum::<u64>()
    );
    r
}
