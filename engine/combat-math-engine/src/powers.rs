//! Persistent effects. A subscription is a lane, not an object per node.
//! The adapter must prove the continuation profile before constructing a game.
use crate::*;
pub const RECOVER: usize = 160;
pub const EMBRACE: usize = 161;
pub const AUTOSTRIKE: usize = 162;
pub const JUGGLE: usize = 163;
const PLAYS: usize = 164;
const RETORT: usize = 165;
pub(crate) const AFTER_ATTACK: usize = 166;
pub(crate) const COPIED_STRIKES: usize = 167;
const RANDOM_BLOCK: u8 = 204;
pub(crate) fn prune_history(g: &Game, z: &mut State) {
    if z.x[PLAYS] != 0
        && z.x[JUGGLE] == 0
        && z.x[EDGE] != 76
        && z.x[POT] != POWER_POTION
        && z.x[SECOND_POTION] != POWER_POTION
        && !g.cards[..g.n].iter().any(|c| c.kind == 126)
    {
        z.x[PLAYS] = 0
    }
    if z.x[ATTEMPT] != 0
        && z.x[DOUBLE_FIRST] == 0
        && z.x[EDGE] != 81
        && z.x[POT] != POWER_POTION
        && z.x[SECOND_POTION] != POWER_POTION
        && !g.cards[..g.n].iter().any(|c| c.kind == DOUBLE_GUARD)
    {
        z.x[ATTEMPT] = 0;
    }
}
pub const POWER_POTION: u8 = 29;
pub const POWER_FORK: u8 = 203;
pub const POWER_MENU_COUNT: u64 = 18 * 17 * 16;
const fn power(kind: u8, energy: u8) -> Card {
    Card {
        kind,
        up: 0,
        energy,
        hit: 0,
        block: 0,
        target: 0,
    }
}
pub const POWERS: [Card; 18] = [
    power(123, 1),
    power(100, 3),
    power(54, 1),
    power(90, 1),
    power(124, 2),
    power(88, 3),
    power(78, 1),
    power(125, 2),
    power(37, 1),
    power(8, 1),
    power(102, 2),
    power(126, 1),
    power(89, 2),
    power(91, 1),
    power(49, 2),
    power(87, 1),
    power(101, 2),
    power(65, 1),
];
pub(crate) fn persistent(k: u8) -> bool {
    matches!(k,8|37|49|54|65|78|87..=91|100..=102|118|123..=126|AUTOMATION|PANACHE|SERRATED)
}
pub(crate) fn install(s: &mut State, c: Card) -> bool {
    if persistent(c.kind) {
        event(Event::Install)
    }
    let (lane, n) = match c.kind {
        SERRATED => (BARBS, 25 + 25 * c.up),
        AUTOMATION => (DRAW_CYCLE, 1),
        PANACHE => {
            s.x[FIFTH_LEFT] = 6;
            (FIFTH, 10 + 4 * c.up)
        }
        123 => (RECOVER, 1),
        124 => (EMBRACE, 1),
        125 => (AUTOSTRIKE, 1),
        126 => (JUGGLE, 1),
        PERSIST => (HOLD_BLOCK, 1),
        DOUBLE_GUARD => (DOUBLE_FIRST, 1),
        RETALIATE => (BLOCK_HIT, 6 + 2 * c.up),
        FEEL_NO_PAIN => (PAIN, 3 + c.up),
        _ => return false,
    };
    s.x[lane] += n;
    true
}
pub(crate) fn turn_reset(y: &mut [u8; KEYS]) {
    y[PLAYS] = y[PLAYS].min(1);
}
pub(crate) fn grant_block(z: &mut State, value: u8, card: bool, times: u8) {
    grant_scaled(z, value, card, times, false)
}
pub(crate) fn grant_scaled(z: &mut State, value: u8, card: bool, times: u8, frail: bool) {
    if value == 0 || times == 0 {
        return;
    }
    let double = card && z.x[ATTEMPT] > 0 && z.x[ATTEMPT] <= z.x[DOUBLE_FIRST];
    if card && z.x[ATTEMPT] > 0 {
        z.x[ATTEMPT] = z.x[ATTEMPT].saturating_add(times);
    }
    for _ in 0..times {
        let mut pay = (value as u16) << u32::from(double);
        if card && z.x[BRACE] > 0 {
            pay *= 2;
            z.x[BRACE] = 0
        }
        if frail {
            pay = pay * 3 / 4
        }
        if pay == 0 {
            continue;
        }
        let n = armor(&z.x) + pay;
        set_guard(&mut z.x, n);
        if double {
            event(Event::Double)
        }
        let hit = z.x[BLOCK_HIT];
        if hit != 0 {
            event(Event::Retort);
            let mut alive = (0..4).filter(|&j| z.x[loc(HP, j)] > 0);
            if let Some(j) = alive.next() {
                if alive.next().is_none() {
                    z.hit(j, hit)
                } else {
                    z.x[RETORT] += 1
                }
            }
            if z.won() {
                break;
            }
        }
    }
}
pub(crate) fn ashes(s: &mut State) {
    if s.x[ASHES] != 0 {
        for j in 0..5 {
            s.hit(j, 3)
        }
    }
}
pub(crate) fn on_exhaust(s: &mut State) -> u8 {
    ashes(s);
    grant_block(s, s.x[PAIN], false, 1);
    embrace_draw(s)
}
fn embrace_draw(s: &State) -> u8 {
    if s.x[EMBRACE] > 0 {
        event(Event::ExhaustDraw)
    }
    s.x[EMBRACE]
}
// Ethereal block was dispatched before the intent. The draw belongs to
// the sweep, not the hand being cleaned. The adapter excludes intervening
// draw observers and discard manipulation for this reduction.
pub(crate) fn at_cleanup(s: &mut State) -> u8 {
    let pain = core::mem::take(&mut s.x[PAIN]);
    let ash = core::mem::take(&mut s.x[ASHES]);
    let n = exhaust_draw(s);
    s.x[ASHES] = ash;
    s.x[PAIN] = pain;
    if s.x[NO_DRAW] > 0 {
        0
    } else {
        n
    }
}
pub const COPY_WAIT: usize = 338;
fn finish_clone(z: &mut State, j: usize) {
    if z.won() {
        return;
    }
    if z.x[CHOICE] != 0 {
        z.x[COPY_WAIT] = 1 + j as u8;
        return;
    }
    event(Event::CopyAttack);
    if has_strike(*z, j) {
        z.x[COPIED_STRIKES] += z.x[JUGGLE]
    }
    for _ in 0..z.x[JUGGLE] {
        if size(z.h) < 10 {
            add(&mut z.h, j)
        } else {
            add(&mut z.r, j)
        }
    }
}
pub(crate) fn complete_event(g: &Game, s: State, a: u8, o: &mut Move) {
    let z = &mut o.state;
    if s.x[BLOCK_HIT] > 0 && s.x[RAGE] > 0 && !z.won() && matches!(a,1..=64|88..=90|93) {
        let j = if a <= 64 {
            ((a - 1) / 4) as usize
        } else {
            s.x[CHEAP] as usize - 1
        };
        if g.cards[j].hit > 0 {
            if o.draw > 0 {
                z.x[AFTER_ATTACK] = s.x[RAGE]
            } else {
                grant_block(z, s.x[RAGE], false, 1)
            }
        }
    }
    if matches!(a, 83 | 91) && !g.razor {
        prune_history(g, z)
    }
    if z.x[RETORT] > 0 {
        assert!(o.draw == 0 && z.x[FORK] == 0 && !o.turn);
        z.x[FORK] = RANDOM_BLOCK;
        o.draw = 1;
    }
    if s.x[PLAYS] > 0 && matches!(a,1..=64|88..=90|93) {
        let j = if a <= 64 {
            ((a - 1) / 4) as usize
        } else {
            s.x[CHEAP] as usize - 1
        };
        if g.cards[j].hit > 0 {
            z.x[PLAYS] = s.x[PLAYS].saturating_add(1).min(4);
            if z.x[PLAYS] == 4 && s.x[PLAYS] == 3 && z.x[JUGGLE] > 0 && !z.won() {
                assert_eq!(z.x[COPY_WAIT], 0);
                z.x[COPY_WAIT] = 1 + j as u8;
            }
        }
    }
    if z.x[COPY_WAIT] != 0 && z.x[CHOICE] == 0 && z.x[FORK] == 0 && o.draw == 0 {
        let j = core::mem::take(&mut z.x[COPY_WAIT]) as usize - 1;
        finish_clone(z, j);
    }
    if !g.razor && s.x[EDGE] >= 65 && matches!(a,1..=64|88..=90|93) {
        let j = if a <= 64 {
            ((a - 1) / 4) as usize
        } else {
            s.x[CHEAP] as usize - 1
        };
        if persistent(g.cards[j].kind)
            && count(z.h | z.b | z.r, j) == 0
            && g.cards[j] == POWERS[(s.x[EDGE] - 65) as usize]
        {
            z.x[EDGE] = 0;
        }
    }
}
pub(crate) const EMPTY_AFTER: usize = 342;
pub(crate) fn power_branches(g: &Game, m: Move, verify: bool) -> Option<(u64, Mass)> {
    let s = m.state;
    if s.x[EMPTY_AFTER] != 0 {
        let mut inner = m;
        inner.state.x[EMPTY_AFTER] = 0;
        let (_, rows) = branches(g, inner, verify);
        let parts = rows
            .into_iter()
            .map(|(t, n)| {
                if t.h == 0 && t.x[CHOICE] == 0 && !t.won() && t.x[NO_DRAW] == 0 {
                    let mut draw = Move::new(t);
                    draw.draw = 1;
                    let (d, v) = branches(g, draw, verify);
                    (n, d, v)
                } else {
                    (n, 1, vec![(t, 1)])
                }
            })
            .collect();
        return Some(conditional(parts));
    }
    if s.x[COPY_WAIT] != 0 {
        let mut child = m;
        let k = core::mem::take(&mut child.state.x[COPY_WAIT]) as usize - 1;
        let (d, mut rows) = branches(g, child, verify);
        for (z, _) in &mut rows {
            finish_clone(z, k)
        }
        return Some((d, rows));
    }
    if s.x[AFTER_ATTACK] > 0 {
        let mut inner = m;
        let value = core::mem::take(&mut inner.state.x[AFTER_ATTACK]);
        let (d, mut rows) = branches(g, inner, verify);
        for (z, _) in &mut rows {
            if !z.won() {
                grant_block(z, value, false, 1);
                assert_eq!(z.x[RETORT], 0)
            }
        }
        return Some((d, rows));
    }
    if s.x[FORK] == RANDOM_BLOCK {
        let mut parts = vec![];
        for i in 0..4 {
            let j = if verify { 3 - i } else { i };
            if s.x[loc(HP, j)] == 0 {
                continue;
            }
            let mut n = m;
            let z = &mut n.state;
            z.x[RETORT] -= 1;
            z.hit(j, z.x[BLOCK_HIT]);
            if z.x[loc(HP, j)] == 0 {
                dispatch(z, Signal::Died(g.enemy))
            }
            if z.x[RETORT] == 0 || z.won() {
                z.x[FORK] = 0;
                z.x[RETORT] = 0;
                n.draw = 0
            }
            let (d, rows) = branches(g, n, verify);
            parts.push((1, d, rows));
        }
        return Some(conditional(parts));
    }
    if s.x[FORK] != 0 || m.draw == 0 {
        return None;
    }
    if m.turn && s.x[RECOVER] > 0 {
        return Some(retrieve(g, m, verify, s.r, s.x[RECOVER]));
    }
    if s.x[AUTOSTRIKE] > 0 {
        return Some(draw_one(g, m, verify));
    }
    None
}
fn retrieve(g: &Game, m: Move, verify: bool, tickets: Bag, n: u8) -> (u64, Mass) {
    let mut parts = vec![];
    if n > 0 {
        for (k, w) in items(tickets, verify) {
            let c = g.cards[k];
            if c.hit == 0 {
                continue;
            }
            let dest = if c.up > 0 {
                k
            } else {
                upgrade_target(g, k).expect("upgrade profile")
            };
            let mut child = m;
            let z = &mut child.state;
            take(&mut z.r, k);
            if size(z.h) < 10 {
                add(&mut z.h, dest)
            } else {
                add(&mut z.r, dest)
            }
            event(Event::Retrieve);
            let mut left = tickets;
            take(&mut left, k);
            let (d, rows) = retrieve(g, child, verify, left, n - 1);
            parts.push((w, d, rows))
        }
    }
    if parts.is_empty() {
        if m.state.x[AUTOSTRIKE] > 0 {
            draw_one(g, m, verify)
        } else {
            plain_branches(g, m, verify)
        }
    } else {
        conditional(parts)
    }
}
fn draw_one(g: &Game, mut m: Move, verify: bool) -> (u64, Mass) {
    let s = &mut m.state;
    if s.won() {
        return (1, vec![(*s, 1)]);
    }
    if m.draw == 0 || size(s.h) == 10 || s.b | s.r == 0 {
        // Finish the suspended outer play exactly once, then expose intent.
        remove_dead_rolls(g, &mut m);
        m.draw = 0;
        return plain_branches(g, m, verify);
    }
    if s.b == 0 {
        s.b = s.r;
        s.r = 0
    }
    let input = if s.x[TOP] > 0 {
        one(s.x[TOP] as usize - 1)
    } else {
        s.b
    };
    let mut parts = vec![];
    for (k, w) in items(input, verify) {
        let mut child = m;
        child.draw -= 1;
        let y = &mut child.state;
        take(&mut y.b, k);
        add(&mut y.h, k);
        if y.x[TOP] > 0 {
            pop_top(y)
        }
        if g.cards[k].kind == 0 || has_strike(*y, k) {
            assert!(matches!(g.cards[k].kind, 0 | 12 | 13 | 26 | 48));
            assert_eq!(y.x[CHEAP], 0);
            y.x[CHEAP] = 1 + k as u8;
            let mut nested = vec![];
            for i in 0..4 {
                let j = if verify { 3 - i } else { i };
                if child.state.x[loc(HP, j)] == 0 {
                    continue;
                }
                event(Event::AutoPlay);
                let out = play(g, child.state, if j == 3 { 93 } else { 88 + j as u8 });
                assert!(
                    out.draw == 0
                        && out.cost == 0
                        && out.state.x[CHOICE] == 0
                        && out.state.x[FORK] == 0
                );
                let (d, rows) = draw_one(
                    g,
                    Move {
                        state: out.state,
                        ..child
                    },
                    verify,
                );
                nested.push((1, d, rows))
            }
            let (d, rows) = conditional(nested);
            parts.push((w, d, rows))
        } else {
            let (d, rows) = draw_one(g, child, verify);
            parts.push((w, d, rows))
        }
    }
    conditional(parts)
}

// Intent selection precedes the automatic attacks but is only observed
// after them. Remove an independent factor if its actor did not survive.
fn remove_dead_rolls(g: &Game, m: &mut Move) {
    let x = &m.state.x;
    if m.intents == 0 {
        return;
    }
    match g.enemy {
        106 if !(0..4).any(|j| x[loc(HP, j)] > 0 && x[loc(SLIME, j)] == 4) => {
            m.intents = (m.intents & 3) | ((m.intents >> 4) & 3)
        }
        INK => {
            let active = (0..3).fold(0, |b, j| b | ((x[j] > 0) as u8) << j);
            m.intents = (0..8)
                .filter(|&p| m.intents & (1 << p) != 0)
                .fold(0, |b, p| b | (1 << (p & active)));
        }
        _ => {}
    }
}
/// Stream one path through Hellraiser draws. At each stage the caller must
/// return a rank strictly below the supplied cardinality. This shares no
/// precomputed hand, target, or intent sequence with the game.
pub fn strike_path(g: &Game, mut m: Move, mut below: impl FnMut(u64) -> u64) -> Option<State> {
    let x = &m.state.x;
    if x[AUTOSTRIKE] == 0
        || m.draw == 0
        || x[FORK] != 0
        || x[AFTER_ATTACK] != 0
        || x[COPY_WAIT] != 0
        || x[KUSA_WAIT] != 0
        || (m.turn && x[RECOVER] != 0)
    {
        return None;
    }
    while m.draw > 0 {
        let z = &mut m.state;
        if z.won() {
            return Some(*z);
        }
        if size(z.h) == 10 || z.b | z.r == 0 {
            break;
        }
        if z.b == 0 {
            z.b = z.r;
            z.r = 0
        }
        let k = if z.x[TOP] != 0 {
            let k = z.x[TOP] as usize - 1;
            pop_top(z);
            k
        } else {
            let mut q = below(size(z.b) as u64);
            (0..g.n)
                .find(|&k| {
                    let n = count(z.b, k) as u64;
                    if q < n {
                        true
                    } else {
                        q -= n;
                        false
                    }
                })
                .expect("draw ticket")
        };
        m.draw -= 1;
        take(&mut z.b, k);
        add(&mut z.h, k);
        if g.cards[k].kind == 0 || has_strike(*z, k) {
            assert!(matches!(g.cards[k].kind, 0 | 12 | 13 | 26 | 48));
            assert_eq!(z.x[CHEAP], 0);
            z.x[CHEAP] = k as u8 + 1;
            let mut alive = (0..4).filter(|&j| z.x[loc(HP, j)] > 0);
            let j = alive
                .nth(below(alive.clone().count() as u64) as usize)
                .expect("target ticket");
            event(Event::AutoPlay);
            let out = play(g, *z, if j == 3 { 93 } else { 88 + j as u8 });
            assert_eq!(
                (out.draw, out.cost, out.state.x[CHOICE], out.state.x[FORK]),
                (0, 0, 0, 0)
            );
            *z = out.state;
        }
    }
    if m.state.won() {
        return Some(m.state);
    }
    remove_dead_rolls(g, &mut m);
    m.draw = 0;
    let mut z = finish(m.state, (0, m.state.b, m.state.r, 1), m.after);
    wake_redirect(g, &mut z);
    if m.intents != 0 {
        let mut rank = below(phase_sum(g.enemy, m.intents));
        for j in 0..8 {
            if m.intents & (1 << j) == 0 {
                continue;
            }
            let n = phase_mass(g.enemy, m.intents, j);
            if rank < n {
                z.x[PH] = j;
                break;
            }
            rank -= n;
        }
    }
    Some(z)
}

#[test]
fn target_rolls_sum_to_physical_mass() {
    let mut g = Game {
        n: 2,
        enemy: 106,
        ..Game::default()
    };
    g.cards[0] = Card {
        kind: 0,
        up: 0,
        energy: 1,
        hit: 6,
        block: 0,
        target: 1,
    };
    g.cards[1] = Card {
        kind: 1,
        up: 0,
        energy: 1,
        hit: 0,
        block: 5,
        target: 0,
    };
    let mut s = State::default();
    s.b = 2 * one(0) + one(1);
    s.x[AUTOSTRIKE] = 1;
    s.x[..3].copy_from_slice(&[5, 8, 12]);
    s.x[SLIME..SLIME + 3].copy_from_slice(&[4, 1, 2]);
    let mut m = Move::new(s);
    m.draw = 3;
    m.turn = true;
    m.intents = 17;
    let (d, ref_states) = branches(&g, m, true);
    let mut todo = vec![(Vec::<u64>::new(), 1u64)];
    let mut seen = Vec::new();
    let unit = 6u64.pow(6);
    while let Some((prefix, mass)) = todo.pop() {
        let mut it = prefix.iter();
        let mut next = None;
        let y = strike_path(&g, m, |n| {
            if let Some(v) = it.next() {
                *v
            } else {
                next.get_or_insert(n);
                0
            }
        })
        .unwrap();
        if let Some(n) = next {
            for k in 0..n {
                let mut v = prefix.clone();
                v.push(k);
                todo.push((v, mass * n))
            }
        } else {
            assert_eq!(unit % mass, 0);
            merge(&mut seen, y, unit / mass)
        }
    }
    assert_eq!(seen.iter().map(|x| x.1).sum::<u64>(), unit);
    assert_eq!(seen.len(), ref_states.len());
    for (t, w) in seen {
        assert_eq!(
            w * d,
            unit * ref_states.iter().find(|r| r.0 == t).unwrap().1
        );
        if t.x[0] == 0 {
            assert_eq!(t.x[PH], 0)
        }
    }
}
