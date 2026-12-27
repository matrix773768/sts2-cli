//! Ironclad solo combat generation. Static definitions never consume live bag slots.
use crate::*;
pub const ATTACKS: [Card; 33] = [
    Card {
        kind: 14,
        up: 0,
        energy: 0,
        hit: 6,
        block: 0,
        target: 1,
    }, // Anger
    Card {
        kind: 48,
        up: 0,
        energy: 1,
        hit: 6,
        block: 0,
        target: 1,
    }, // AshenStrike
    Card {
        kind: 4,
        up: 0,
        energy: 3,
        hit: 32,
        block: 0,
        target: 1,
    }, // Bludgeon
    Card {
        kind: 67,
        up: 0,
        energy: 1,
        hit: 1,
        block: 0,
        target: 1,
    }, // BodySlam
    Card {
        kind: 30,
        up: 0,
        energy: 1,
        hit: 9,
        block: 0,
        target: 2,
    }, // Breakthrough
    Card {
        kind: 38,
        up: 0,
        energy: 0,
        hit: 4,
        block: 0,
        target: 1,
    }, // Bully
    Card {
        kind: 42,
        up: 0,
        energy: 2,
        hit: 18,
        block: 0,
        target: 1,
    }, // Cinder
    Card {
        kind: 68,
        up: 0,
        energy: 1,
        hit: 2,
        block: 0,
        target: 2,
    }, // Conflagration
    Card {
        kind: 11,
        up: 0,
        energy: 1,
        hit: 8,
        block: 0,
        target: 1,
    }, // Dismantle
    Card {
        kind: 69,
        up: 0,
        energy: 2,
        hit: 7,
        block: 0,
        target: 1,
    }, // FiendFire
    Card {
        kind: 56,
        up: 0,
        energy: 2,
        hit: 5,
        block: 0,
        target: 1,
    }, // FightMe
    Card {
        kind: 19,
        up: 0,
        energy: 1,
        hit: 9,
        block: 0,
        target: 1,
    }, // Headbutt
    Card {
        kind: 31,
        up: 0,
        energy: 1,
        hit: 15,
        block: 0,
        target: 1,
    }, // Hemokinesis
    Card {
        kind: 70,
        up: 0,
        energy: 3,
        hit: 18,
        block: 0,
        target: 2,
    }, // HowlFromBeyond
    Card {
        kind: 5,
        up: 0,
        energy: 1,
        hit: 5,
        block: 5,
        target: 1,
    }, // IronWave
    Card {
        kind: 71,
        up: 0,
        energy: 3,
        hit: 20,
        block: 0,
        target: 1,
    }, // Mangle
    Card {
        kind: 29,
        up: 0,
        energy: 1,
        hit: 10,
        block: 0,
        target: 1,
    }, // MoltenFist
    Card {
        kind: 72,
        up: 0,
        energy: 0,
        hit: 18,
        block: 0,
        target: 2,
    }, // PactsEnd
    Card {
        kind: 13,
        up: 0,
        energy: 2,
        hit: 6,
        block: 0,
        target: 1,
    }, // PerfectedStrike
    Card {
        kind: 73,
        up: 0,
        energy: 1,
        hit: 6,
        block: 0,
        target: 1,
    }, // Pillage
    Card {
        kind: 6,
        up: 0,
        energy: 1,
        hit: 9,
        block: 0,
        target: 1,
    }, // PommelStrike
    Card {
        kind: 17,
        up: 0,
        energy: 1,
        hit: 10,
        block: 0,
        target: 1,
    }, // Rampage
    Card {
        kind: 26,
        up: 0,
        energy: 1,
        hit: 7,
        block: 0,
        target: 1,
    }, // SetupStrikeCard
    Card {
        kind: 50,
        up: 0,
        energy: 0,
        hit: 5,
        block: 0,
        target: 1,
    }, // Spite
    Card {
        kind: 27,
        up: 0,
        energy: 3,
        hit: 12,
        block: 0,
        target: 2,
    }, // Stomp
    Card {
        kind: 43,
        up: 0,
        energy: 1,
        hit: 3,
        block: 0,
        target: 3,
    }, // SwordBoomerang
    Card {
        kind: 74,
        up: 0,
        energy: 2,
        hit: 5,
        block: 0,
        target: 1,
    }, // TearAsunder
    Card {
        kind: 75,
        up: 0,
        energy: 1,
        hit: 4,
        block: 0,
        target: 1,
    }, // Thrash
    Card {
        kind: 23,
        up: 0,
        energy: 1,
        hit: 4,
        block: 0,
        target: 2,
    }, // Thunderclap
    Card {
        kind: 12,
        up: 0,
        energy: 1,
        hit: 5,
        block: 0,
        target: 1,
    }, // TwinStrike
    Card {
        kind: 47,
        up: 0,
        energy: 2,
        hit: 14,
        block: 0,
        target: 1,
    }, // Unrelenting
    Card {
        kind: 24,
        up: 0,
        energy: 2,
        hit: 13,
        block: 0,
        target: 1,
    }, // Uppercut
    Card {
        kind: 64,
        up: 0,
        energy: 0,
        hit: 5,
        block: 0,
        target: 2,
    }, // Whirlwind
];
pub const ATTACK_POTION: u8 = 28;
pub const DIRECT_FORK: u8 = 201;
pub const OFFER_FORK: u8 = 202;
pub const OFFER_CHOICE: u8 = 18;
pub const MENU_COUNT: u64 = 33 * 32 * 31;
// A tagged union with the RazorTooth upgrade bitmap. The two features
// cannot be bound simultaneously. Never touch a slot of the parent game.
const LIVE: usize = EDGE;
const OVERFLOW: usize = EDGE + 1;
// Local zero precedes Tangled. Global free-attack and Stomp's
// local negative offset can still cancel the surcharge.
pub(crate) fn grant_cost(s: State, c: Card) -> u8 {
    if s.x[LIVE] == 0 || c.hit == 0 || s.x[NEXT_FREE] != 0 {
        return 0;
    }
    s.x[TANGLED].saturating_sub(if c.kind == 27 {
        s.x[STOMP].saturating_sub(1)
    } else {
        0
    })
}
fn strike(k: u8) -> bool {
    matches!(k, 6 | 12 | 13 | 26 | 48)
}
pub fn attack_at(ticket: u8) -> Result<Card, Fault> {
    ticket
        .checked_sub(1)
        .and_then(|i| ATTACKS.get(i as usize))
        .copied()
        .ok_or(Fault::Illegal)
}
fn slot(g: &Game, c: Card) -> Result<usize, Fault> {
    if g.razor {
        return Err(Fault::Unsupported);
    }
    if let Some(j) = g.cards[..g.n]
        .iter()
        .position(|a| a.kind == c.kind && a.up == 0)
    {
        if g.cards[j] != c
            || c.kind == THRASH
            || (c.kind == 17
                && !g.cards[..g.n]
                    .iter()
                    .enumerate()
                    .any(|(k, v)| k != j && v.kind == 17))
        {
            return Err(Fault::Unsupported);
        }
        Ok(j)
    } else if g.n == TYPES {
        Err(Fault::Limit)
    } else {
        Ok(g.n)
    }
}
/// Check the whole support before admitting the first generation.
pub fn generation_capacity(g: &Game) -> Result<(), Fault> {
    for c in ATTACKS {
        slot(g, c)?;
    }
    Ok(())
}
/// Base game plus one real, public result. Do not cache this by bag alone.
pub fn generation_view(g: &Game, s: &State) -> Result<Option<Game>, Fault> {
    if s.x[SOURCE_ID] != 0 {
        if g.n >= TYPES || s.x[FREE_COPY] as usize != g.n + 1 || s.x[LIVE] != 0 || g.razor {
            return Err(Fault::Unsupported);
        }
        let mut child = g.clone();
        child.cards[g.n] = g.cards[s.x[SOURCE_ID] as usize - 1];
        child.n += 1;
        return Ok(Some(child));
    }
    if g.razor || s.x[LIVE] == 0 || s.x[CHOICE] == OFFER_CHOICE {
        return Ok(None);
    }
    let c = result_at(s.x[LIVE])?;
    let j = if s.x[OVERFLOW] != 0 { g.n } else { slot(g, c)? };
    if j >= TYPES {
        return Err(Fault::Limit);
    }
    let mut child = g.clone();
    if j == g.n {
        child.cards[j] = c;
        child.n += 1;
    }
    child.strikes += strike(c.kind) as u8;
    Ok(Some(child))
}
pub fn generation_mass(m: &Move) -> Option<u64> {
    match m.state.x[FORK] {
        DIRECT_FORK => Some(33),
        OFFER_FORK => Some(MENU_COUNT),
        POWER_FORK => Some(POWER_MENU_COUNT),
        _ => None,
    }
}
/// Bijection to ordered samples without replacement. Ticket order is
/// significant for the native choice indices, including ties.
fn menu_at(i: u64, n: u64, base: u8) -> Result<[u8; 3], Fault> {
    if i >= n * (n - 1) * (n - 2) {
        return Err(Fault::Illegal);
    }
    let a = 1 + (i / ((n - 1) * (n - 2))) as u8;
    let mut b = 1 + ((i / (n - 2)) % (n - 1)) as u8;
    if b >= a {
        b += 1
    }
    let mut c = 1 + (i % (n - 2)) as u8;
    if c >= a.min(b) {
        c += 1
    }
    if c >= a.max(b) {
        c += 1
    }
    Ok([a + base, b + base, c + base])
}
fn menu_rank(ids: [u8; 3], n: u64, base: u8) -> Result<u64, Fault> {
    if ids.iter().any(|&v| v <= base || u64::from(v - base) > n) {
        return Err(Fault::Illegal);
    }
    let [a, b, c] = ids.map(|v| v - base);
    if a == b || a == c || b == c {
        return Err(Fault::Illegal);
    }
    Ok((a as u64 - 1) * (n - 1) * (n - 2)
        + (b - 1 - u8::from(b > a)) as u64 * (n - 2)
        + (c - 1 - u8::from(c > a) - u8::from(c > b)) as u64)
}

pub fn offer_at(i: u64) -> Result<[u8; 3], Fault> {
    menu_at(i, 33, 0)
}
pub fn offer_rank(ids: [u8; 3]) -> Result<u64, Fault> {
    menu_rank(ids, 33, 0)
}
pub fn power_at(i: u64) -> Result<[u8; 3], Fault> {
    menu_at(i, 18, 64)
}
pub fn power_rank(ids: [u8; 3]) -> Result<u64, Fault> {
    menu_rank(ids, 18, 64)
}
fn result_at(id: u8) -> Result<Card, Fault> {
    if id < 65 {
        return attack_at(id);
    }
    POWERS
        .get((id - 65) as usize)
        .copied()
        .ok_or(Fault::Illegal)
}
pub fn power_capacity(g: &Game) -> Result<(), Fault> {
    if g.n >= TYPES {
        return Err(Fault::Limit);
    }
    for c in POWERS {
        slot(g, c)?;
    }
    Ok(())
}
fn give(g: &Game, mut s: State, id: u8) -> Result<State, Fault> {
    let c = result_at(id)?;
    let k = if c.kind == 17 && s.x[STACKS] != 0 {
        fresh_growth(g, &mut s, g.n)
    } else {
        slot(g, c)?
    };
    let k = if size(s.h) >= 10 && c.kind != WIND {
        g.n
    } else {
        k
    };
    if k >= TYPES {
        return Err(Fault::Limit);
    }
    if s.x[LIVE] != 0 || s.x[CHEAP] != 0 {
        return Err(Fault::Limit);
    }
    if s.won() || s.x[CHOICE] != 0 || s.x[FORK] != 0 {
        return Err(Fault::Illegal);
    }
    s.x[LIVE] = id;
    if strike(c.kind) {
        s.x[STRIKE_MASK + k / 8] |= 1 << (k % 8)
    }
    // X-cost never receives a local zero. Free expires on use or turn end.
    if size(s.h) >= 10 {
        add(&mut s.r, k);
        if c.kind != WIND {
            s.x[OVERFLOW] = 1 + k as u8
        }
    } else {
        add(&mut s.h, k);
        if c.kind != WIND {
            s.x[CHEAP] = 1 + k as u8
        }
    }
    Ok(s)
}
/// Rehydrate any legal result independently of the search sample.
pub fn reveal_generation(g: &Game, m: Move, ticket: u64) -> Result<State, Fault> {
    let den = generation_mass(&m).ok_or(Fault::Illegal)?;
    if ticket >= den || m.state.won() || m.state.x[CHOICE] != 0 {
        return Err(Fault::Illegal);
    }
    if g.razor {
        return Err(Fault::Unsupported);
    }
    let mut s = m.state;
    s.x[FORK] = 0;
    if s.x[LIVE] != 0 || s.x[CHEAP] != 0 {
        return Err(Fault::Limit);
    }
    if den == 33 {
        if m.draw != 0 {
            return Err(Fault::Unsupported);
        }
        return give(g, s, 1 + ticket as u8);
    }
    s.x[CHOICE] = OFFER_CHOICE;
    let ids = if den == MENU_COUNT {
        offer_at(ticket)?
    } else {
        power_at(ticket)?
    };
    s.x[LIVE..LIVE + 3].copy_from_slice(&ids);
    Ok(s)
}
pub fn choose_offer(g: &Game, mut s: State, act: u8) -> Result<Move, Fault> {
    if g.razor || s.x[CHOICE] != OFFER_CHOICE || !(98..=101).contains(&act) {
        return Err(Fault::Illegal);
    }
    let ids = [s.x[LIVE], s.x[LIVE + 1], s.x[LIVE + 2]];
    if ids[0] >= 65 {
        power_rank(ids)?;
    } else {
        offer_rank(ids)?;
    }
    s.x[LIVE..LIVE + 3].fill(0);
    s.x[CHOICE] = 0;
    if act != 101 {
        s = give(g, s, ids[(act - 98) as usize])?
    }
    if ids[0] >= 65 {
        prune_history(g, &mut s)
    }
    event(Event::ResumeChoice);
    Ok(Move::new(s))
}
/// A redirected free instance can be drawn later in the same turn.
pub fn wake_redirect(g: &Game, s: &mut State) {
    if g.razor || s.x[CHOICE] == OFFER_CHOICE || s.x[LIVE] == 0 || s.x[OVERFLOW] == 0 {
        return;
    }
    let k = s.x[OVERFLOW] as usize - 1;
    if count(s.h, k) > 0 {
        s.x[CHEAP] = fold_redirect(g, s) as u8 + 1
    }
}
// A duplicate overflow instance needs its own draw ticket until it
// reaches the hand or its grant expires. Re-key known tops as well.
pub(crate) fn fold_redirect(g: &Game, s: &mut State) -> usize {
    let k = core::mem::take(&mut s.x[OVERFLOW]) as usize - 1;
    let id = result_at(s.x[LIVE]).expect("active redirect");
    let target = if id.kind == 17 && s.x[STACKS] != 0 {
        Some(fresh_growth(g, s, k))
    } else {
        g.cards[..k].iter().position(|x| *x == id)
    };
    if let Some(dest) = target {
        for b in [&mut s.h, &mut s.b, &mut s.r] {
            if count(*b, k) != 0 {
                take(b, k);
                add(b, dest)
            }
        }
        for lane in [TOP, TAIL, TAIL + 1, TAIL + 2, TAIL + 3] {
            if s.x[lane] == 1 + k as u8 {
                s.x[lane] = 1 + dest as u8
            }
        }
        s.x[STRIKE_MASK + k / 8] &= !(1 << (k % 8));
        return dest;
    }
    k
}
/// Release an exhausted result only when no live usage or pending work
/// survives. A removed Strike is still counted for Perfected Strike.
pub fn retire_exhausted(g: &Game, mut s: State) -> Result<State, Fault> {
    if g.razor || s.x[CHOICE] != 0 || s.x[FORK] != 0 || s.x[WAIT] != 0 {
        return Err(Fault::Unsupported);
    }
    let c = result_at(s.x[LIVE])?;
    let k = slot(g, c)?;
    if !matches!(c.kind, 29 | FIEND)
        || count(s.h | s.b | s.r, k) > 0
        || s.x[CHEAP] != 0
        || s.x[OVERFLOW] != 0
    {
        return Err(Fault::Unsupported);
    }
    s.x[LIVE] = 0;
    Ok(s)
}
