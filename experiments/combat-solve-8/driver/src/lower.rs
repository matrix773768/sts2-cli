//! A finite, bounded subsolution independent of any executable upper policy.
//! Zero on terminal and unstored states. Verification is a full Bellman
//! inequality on each positive entry, with a second menu and physical rolls.
use super::*;
const ONE: u64 = 1_000_000_000;
type Key = (State, u8);
struct Look<'a> {
    g: &'a Game,
    budget: usize,
    cap: usize,
    values: HashMap<Key, u64>,
    edges: u64,
    rows: usize,
    cuts: u64,
    zero: u64,
}
impl Look<'_> {
    fn below(&mut self, s: State, t: u8, depth: u8) -> u64 {
        if s.won() {
            return 0;
        }
        if let Some(v) = self.values.get(&(s, t)) {
            return *v;
        }
        if depth >= 52 || self.values.len() >= self.budget || self.rows >= 24 * self.budget {
            self.cuts += 1;
            return 0;
        }
        // A back edge has provisional value zero. Replacing it by a
        // nonnegative value later cannot invalidate this inequality.
        self.values.insert((s, t), 0);
        let expanded = generation_view(self.g, &s).expect("public pool");
        let game = expanded.as_ref().unwrap_or(self.g);
        let mut acts = [0; 96];
        let k = legal(game, s, &mut acts);
        assert!(k > 0);
        let mut moves: Vec<_> = acts[..k].iter().map(|&a| play(game, s, a)).collect();
        moves.sort_by_key(|m| {
            (
                !m.state.won(),
                m.cost,
                m.turn,
                m.draw > 0 || m.state.x[FORK] > 0,
                [0, 1, 2, 57, EXTRA_HP]
                    .iter()
                    .map(|&j| u32::from(m.state.x[j]))
                    .sum::<u32>(),
            )
        });
        let mut best = u64::MAX;
        for m in moves {
            if best == 0 {
                self.zero += 1;
                break;
            }
            self.edges += 1;
            let cost = u64::from(m.cost) * ONE;
            if cost >= best {
                continue;
            }
            if m.state.won() || m.turn && t == 0 {
                best = cost;
                continue;
            }
            let next = t - u8::from(m.turn);
            if m.draw == 0 && m.state.x[FORK] == 0 {
                best = best.min(cost + self.below(m.state, next, depth + 1));
                continue;
            }
            if self.rows >= 24 * self.budget
                || generation_mass(&m).is_some_and(|n| n > self.cap as u64)
            {
                best = cost;
                self.cuts += 1;
                continue;
            }
            let view = generation_view(self.g, &m.state).expect("reveal");
            let g = view.as_ref().unwrap_or(self.g);
            if DealTickets::new(g, m).is_some_and(|d| d.total() > 300000) {
                best = cost;
                self.cuts += 1;
                continue;
            }
            let (n, mut rows) = branches(g, m, false);
            assert!(n > 0 && rows.iter().map(|x| x.1).sum::<u64>() == n);
            self.rows += rows.len();
            if rows.len() > self.cap {
                best = cost;
                self.cuts += 1;
                continue;
            }
            let mut acc = 0u128;
            let threshold = (best - cost) as u128 * n as u128;
            rows.sort_by_key(|(_, weight)| std::cmp::Reverse(*weight));
            for (z, w) in rows {
                acc += u128::from(w) * u128::from(self.below(z, next, depth + 1));
                if acc >= threshold {
                    break;
                }
            }
            best = best.min(cost + (acc / u128::from(n)) as u64);
        }
        assert!(best < u64::MAX);
        self.values.insert((s, t), best);
        best
    }
}
// No use of candidate ordering, early termination, recursion stack, or
// floating point. Require the inequality on every legal action. Positive
// values can never require an unexpanded transition in the verifier.
fn verify(game: &Game, v: &HashMap<Key, u64>) -> (usize, usize, usize, u64) {
    let (mut positive, mut moves, mut rows, mut max) = (0, 0, 0, 0);
    for (&(s, t), &lower) in v {
        if lower == 0 {
            continue;
        }
        positive += 1;
        assert!(!s.won());
        max = max.max(lower);
        let expanded = generation_view(game, &s).expect("verify pool");
        let action_game = expanded.as_ref().unwrap_or(game);
        let mut audit = [0; 96];
        let count = auditor_menu(action_game, s, &mut audit);
        let mut other = [0; 96];
        let n = legal(action_game, s, &mut other);
        audit[..count].sort_unstable();
        other[..n].sort_unstable();
        assert!(count > 0 && audit[..count] == other[..n]);
        for &a in audit[..count].iter().rev() {
            moves += 1;
            let m = play(action_game, s, a);
            let fee = u64::from(m.cost) * ONE;
            if fee >= lower {
                continue;
            }
            assert!(!(m.turn && t == 0) && !m.state.won());
            let after = generation_view(game, &m.state).expect("verify reveal");
            let (d, atoms) = branches(after.as_ref().unwrap_or(game), m, true);
            let mut den = 0u128;
            let mut rhs = 0u128;
            rows += atoms.len();
            for (y, w) in atoms {
                assert!(w > 0);
                den += u128::from(w);
                if !y.won() {
                    let next = v.get(&(y, t - u8::from(m.turn))).copied().unwrap_or(0);
                    rhs += u128::from(w) * u128::from(next);
                }
            }
            assert_eq!(den, u128::from(d));
            assert!(den > 0);
            assert!(u128::from(lower - fee) * den <= rhs);
        }
    }
    (positive, moves, rows, max)
}
pub(super) fn solve(game: &Game, s: State, x: &mut Tokens) -> Result5<String> {
    if s.x[121] != 0 {
        return Err("life");
    }
    let t: u8 = num(x);
    let budget: usize = num(x);
    let cap: usize = num(x);
    if t > 7 || budget > 180000 || cap > 4096 {
        return Err("limit");
    }
    let mut z = Look {
        g: game,
        budget,
        cap,
        values: HashMap::default(),
        edges: 0,
        rows: 0,
        cuts: 0,
        zero: 0,
    };
    let start = Instant::now();
    let lo = z.below(s, t, 0);
    let elapsed = start.elapsed().as_nanos();
    let start = Instant::now();
    let (pos, acts, rows, max) = verify(game, &z.values);
    let verification = start.elapsed().as_nanos();
    Ok(format!(
        "{ONE} {lo} {} {} {} {} {} {pos} {acts} {rows} {max} {elapsed} {verification}",
        z.values.len(),
        z.edges,
        z.rows,
        z.cuts,
        z.zero
    ))
}
