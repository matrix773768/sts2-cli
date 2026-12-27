use crate::*;
pub(crate) const SLAM: u8 = 67;
pub(crate) const FLAME: u8 = 68;
pub(crate) const FIEND: u8 = 69;
pub(crate) const HOWL: u8 = 70;
pub(crate) const MANGLE: u8 = 71;
pub(crate) const PACT: u8 = 72;
pub(crate) const PILLAGE: u8 = 73;
pub(crate) const TEAR: u8 = 74;
pub(crate) const THRASH: u8 = 75;
pub(crate) const PILLAGE_FORK: u8 = 76;
pub(crate) const THRASH_FORK: u8 = 77;
pub(crate) const DRAIN: usize = 128;
pub(crate) const INJURIES: usize = 132;
pub(crate) const FOLD: usize = 133;
pub(crate) const REFLECTED: usize = 135;
pub(crate) fn impact(s: &mut State) {
    if s.x[INJURIES] > 0 {
        s.x[INJURIES] += 1
    }
}
pub(crate) fn fold_units(s: State) -> u16 {
    u16::from_le_bytes([s.x[FOLD], s.x[FOLD + 1]])
}
pub(crate) fn random_fold(g: &Game, s: State, k: usize, verify: bool) -> (u64, Mass) {
    let mut found = vec![];
    let mut n = 0;
    for (j, w) in items(s.h, verify) {
        let c = printed(g, s, j);
        if c.hit == 0 {
            continue;
        }
        let mut y = s;
        take(&mut y.h, j);
        add(&mut y.r, k);
        y.x[USED] = 1;
        if y.x[ASH] > 0 {
            y.x[ASH] += 1;
        }
        y.x[USED] = 1;
        let mut base = c.hit as u16 + glyph(&s, j, 1) as u16;
        if c.kind == 17 {
            base += growth(&s, j) as u16
        }
        if c.kind == 13 {
            base += (2 + c.up as u16) * owned_strikes(g, &s)
        }
        if c.kind == 48 {
            base += (3 + c.up as u16) * (s.x[ASH] - 1) as u16;
        }
        if c.kind == SLAM {
            base = s.x[D] as u16
        }
        if s.x[DUMMY] > 0 && has_strike(s, j) {
            base += 3;
        }
        if s.x[CANNON] > 0 && c.up > 0 {
            base += 3;
        }
        let pct = if (g.enemy == 103 && s.x[PH] > 0) || (g.enemy == 110 && s.x[SLIME] != 0) {
            70
        } else if s.x[PW] != 0 {
            75
        } else {
            100
        };
        let delta = (base + s.x[STR] as u16) * pct;
        let units = fold_units(s) + delta;
        y.x[FOLD..FOLD + 2].copy_from_slice(&units.to_le_bytes());
        n += w;
        merge(&mut found, y, w)
    }
    if n == 0 {
        let mut y = s;
        add(&mut y.r, k);
        return (1, vec![(y, 1)]);
    }
    (n, found)
}
#[cfg(test)]
pub(crate) fn chain_draw(g: &Game, mut s: State, k: usize, verify: bool) -> (u64, Mass) {
    if size(s.h) >= 10 || s.x[NO_DRAW] != 0 || s.b == 0 && s.r == 0 {
        add(&mut s.r, k);
        return (1, vec![(s, 1)]);
    }
    if s.b == 0 {
        s.b = s.r;
        s.r = 0
    }
    let mut parts = vec![];
    let known = s.x[TOP];
    let source = if known > 0 {
        one(known as usize - 1)
    } else {
        s.b
    };
    let mut draws = items(source, verify);
    if verify {
        draws.reverse()
    }
    for (j, w) in draws {
        let mut y = s;
        if known > 0 {
            pop_top(&mut y)
        }
        take(&mut y.b, j);
        add(&mut y.h, j);
        let (d, v) = if g.cards[j].hit != 0 {
            chain_draw(g, y, k, verify)
        } else {
            add(&mut y.r, k);
            (1, vec![(y, 1)])
        };
        parts.push((w, d, v))
    }
    conditional(parts)
}

// Singleton upgrades keep the old bag index. Duplicate types split off
// an explicit upgraded counter, so replay identities never become interchangeable
// across level or price. Resolve printed effects at the pre-play level.
pub(crate) const EDGE: usize = 136;
pub(crate) const PRE_SWORD: usize = 138;
pub(crate) const BLADE: u8 = 76;
pub(crate) fn printed(g: &Game, s: State, k: usize) -> Card {
    if g.razor && s.x[EDGE + k / 8] & (1 << (k % 8)) != 0 {
        g.plus[k]
    } else {
        g.cards[k]
    }
}
pub(crate) fn hone(g: &Game, s: &mut State, k: usize) -> usize {
    if !g.razor || g.plus[k].up == 0 || g.cards[k].up != 0 {
        return k;
    }
    let dest = g.bins[k] as usize;
    if dest == k {
        s.x[EDGE + k / 8] |= 1 << (k % 8)
    }
    dest
}

// A second class of temporary cost flags for the two unique, generated
// nonattacks. Their lifetime ends on release, exhaust or cleanup.
pub(crate) const BURNING_PACT: u8 = 77;
pub(crate) const FEEL_NO_PAIN: u8 = 78;
pub(crate) const CHOOSE_FUEL: u8 = 16;
pub(crate) const SKILL_GRANT: usize = 141;
pub(crate) const POWER_GRANT: usize = 142;
pub(crate) const PAIN: usize = 143;
pub(crate) fn expire_grant(z: &mut State, k: usize) {
    for a in [SKILL_GRANT, POWER_GRANT] {
        if z.x[a] == 1 + k as u8 {
            z.x[a] = 0
        }
    }
}
pub(crate) fn consume_fuel(g: &Game, o: &mut Move, k: usize) {
    let z = &mut o.state;
    let bonus = lose_card(g, z, k);
    let id = z.x[WAIT] as usize - 1;
    let c = g.cards[id];
    z.x[WAIT] = 0;
    z.x[CHOICE] = 0;
    let draw = bonus
        + match c.kind {
            BURNING_PACT => 2 + c.up,
            BRAND => {
                z.x[STR] += 1 + c.up + z.x[BLOOD];
                0
            }
            TRUE_GRIT => 0,
            _ => unreachable!(),
        };
    watch_card(z, c);
    fan(z);
    if z.x[NO_DRAW] == 0 && draw > 0 {
        o.draw = draw;
        o.after = id
    } else {
        add(&mut z.r, id)
    }
}

// Reusable effects for generated and printed cards. Hand removals are
// explicit events. Non-attacks are snapshotted before Second Wind starts.
pub(crate) const WALL: u8 = 79;
pub(crate) const BRAND: u8 = 80;
pub(crate) const RITUAL_CARD: u8 = 81;
pub(crate) const OFFER: u8 = 82;
pub(crate) const DOMINATE: u8 = 83;
pub(crate) const TRUE_GRIT: u8 = 84;
pub(crate) const SECOND_WIND: u8 = 85;
pub(crate) const FLAME_BARRIER: u8 = 86;
pub(crate) const STONE_ARMOR: u8 = 87;
pub(crate) const DEMON_FORM: u8 = 88;
pub(crate) const PYRE: u8 = 89;
pub(crate) const CRUELTY: u8 = 90;
pub(crate) const RUPTURE: u8 = 91;
pub(crate) const FASTEN: u8 = 92;
pub(crate) const HEAT: usize = 144;
pub(crate) const FORM: usize = 145;
pub(crate) const BONUS_ENERGY: usize = 146;
pub(crate) const CRUEL: usize = 147;
pub(crate) const BLOOD: usize = 148;
pub(crate) const FAST: usize = 149;
pub(crate) fn lose_card(g: &Game, z: &mut State, k: usize) -> u8 {
    if g.cards[k].kind == DRUM {
        z.x[E] += 2 + g.cards[k].up
    }
    if g.cards[k].kind == HOWL && !g.razor && z.x[EDGE] != 0 {
        z.x[HOWL_WAIT] = 1 + k as u8;
    }
    take(&mut z.h, k);
    expire_grant(z, k);
    if z.x[CHEAP] == 1 + k as u8 {
        z.x[CHEAP] = 0
    }
    z.x[USED] = 1;
    exhaust_draw(z)
}
pub(crate) fn sweep(g: &Game, z: &mut State, c: Card) {
    let block = 5 + 2 * c.up + z.x[DEX];
    let frail = z.x[FRAIL] > 0 || (g.enemy == 18 && z.x[PH] == 2);
    for j in 0..g.n {
        if g.cards[j].hit != 0 {
            continue;
        }
        for _ in 0..count(z.h, j) {
            assert_eq!(lose_card(g, z, j), 0);
            grant_scaled(z, block, true, 1, frail);
        }
    }
}
pub(crate) fn random_grit(g: &Game, s: State, k: usize, verify: bool) -> (u64, Mass) {
    // Draw triggers run after the victim leaves the hand and before the
    // source card reaches discard. Keep the cheap copy as one physical ticket.
    let mut parts = vec![];
    let mut spent = false;
    for (j, n) in items(s.h, verify) {
        let mut y = s;
        let bonus = lose_card(g, &mut y, j);
        fan(&mut y);
        let cheap = !spent && s.x[CHEAP] == j as u8 + 1;
        spent |= cheap;
        let paid = n - u64::from(cheap);
        for (w, keep) in [(u64::from(cheap), false), (paid, true)] {
            if w == 0 {
                continue;
            }
            let mut next = y;
            if keep {
                next.x[CHEAP] = s.x[CHEAP]
            }
            if bonus == 0 || next.x[NO_DRAW] > 0 || next.won() {
                add(&mut next.r, k);
                parts.push((w, 1, vec![(next, 1)]))
            } else {
                let mut m = Move::new(next);
                m.draw = bonus;
                m.after = k;
                let (d, r) = branches(g, m, verify);
                parts.push((w, d, r))
            }
        }
    }
    conditional(parts)
}

// Transform the snapshot of all Attacks, including cards whose prior
// identity vanishes. Admitted decks exclude persistent cost and damage mods.
pub(crate) const GIANT: usize = 150;
pub(crate) const TWICE: usize = 151;
pub(crate) const COLOSSUS: u8 = 93;
pub(crate) const ONE_TWO: u8 = 94;
pub(crate) const PRIMAL: u8 = 95;
pub(crate) const ROCK: u8 = 96;
pub(crate) const DRUM: u8 = 97;
pub(crate) const TRANSFORMED_STRIKES: usize = 351;
pub(crate) fn owned_strikes(g: &Game, s: &State) -> u16 {
    g.strikes as u16 + s.x[COPIED_STRIKES] as u16 - s.x[TRANSFORMED_STRIKES] as u16
}
pub(crate) fn boulders(g: &Game, z: &mut State) {
    let dest = (0..g.n).find(|&j| g.cards[j].kind == ROCK).unwrap();
    let mut n = 0;
    for j in 0..g.n {
        if g.cards[j].hit == 0 {
            continue;
        }
        if z.x[CHEAP] == j as u8 + 1 {
            z.x[CHEAP] = 0
        }
        if count(z.h, j) > 0 && g.bins[j] == 0 {
            z.x[MARK + j] = 0
        }
        if has_strike(*z, j) {
            z.x[TRANSFORMED_STRIKES] += count(z.h, j)
        }
        n += count(z.h, j);
        z.h -= one(j) * count(z.h, j) as u128
    }
    z.h += one(dest) * n as u128
}

// Upgrades are ordinary public card types. Hold Armaments aside while the
// choice is active. An upgrade may combine with existing upgraded copies.
pub(crate) const ARMAMENTS: u8 = 98;
pub(crate) const UPGRADE_CHOICE: u8 = 17;
pub(crate) fn upgrade_target(g: &Game, j: usize) -> Option<usize> {
    let c = g.cards[j];
    if c.up != 0 {
        return None;
    }
    (0..g.n).find(|&k| g.cards[k].kind == c.kind && g.cards[k].up == 1)
}
pub(crate) fn forge_one(g: &Game, s: &mut State, j: usize) {
    let k = upgrade_target(g, j).unwrap();
    take(&mut s.h, j);
    add(&mut s.h, k);
    if s.x[CHOICE] == UPGRADE_CHOICE {
        add(&mut s.r, s.x[WAIT] as usize - 1);
        s.x[WAIT] = 0;
        s.x[CHOICE] = 0;
        fan(s)
    }
}
pub(crate) fn forge(g: &Game, s: &mut State, k: usize, sweep: bool) {
    let mut number = 0;
    let mut pick = 0;
    for j in 0..g.n {
        if count(s.h, j) == 0 || upgrade_target(g, j).is_none() {
            continue;
        }
        if sweep {
            for _ in 0..count(s.h, j) {
                forge_one(g, s, j)
            }
        } else {
            number += count(s.h, j);
            pick = j
        }
    }
    if number == 1 {
        forge_one(g, s, pick)
    }
    if number > 1 {
        s.x[CHOICE] = UPGRADE_CHOICE;
        s.x[WAIT] = k as u8 + 1
    }
}

// Cascade has two distinct phases. During collection the pending prefix
// is unavailable for shuffles or draws. Only afterwards are targets sampled.
// A selection preserves the current source and suspended suffix until
// release. A forced power leaves play by installation.
pub fn can_collect(c: Card) -> bool {
    matches!(c.kind,0..=19|23..=33|35..=39|41..=43|46..=50|53..=54|56..=58|65..=68|70..=72|74|79|82..=83|86..=93|100|104|105|108|114|115|118..=122|130)
}
pub(crate) const PARENT: usize = 287;
pub(crate) const QUEUE_TAIL: usize = 288;
pub(crate) const REJOIN: u8 = 209;
pub(crate) fn suspend_chain(s: &mut State, source: usize, tail: &[usize]) {
    assert_eq!(s.x[CHOICE], 9);
    assert!(tail.len() <= 3 && s.x[PARENT] == 0);
    s.x[PARENT] = source as u8 + 1;
    for (i, &j) in tail.iter().enumerate() {
        s.x[QUEUE_TAIL + i] = j as u8 + 1
    }
}
pub(crate) fn rejoin(g: &Game, mut s: State, verify: bool) -> (u64, Mass) {
    let source = core::mem::take(&mut s.x[PARENT]) as usize - 1;
    let mut tail = vec![];
    for i in QUEUE_TAIL..QUEUE_TAIL + 3 {
        let id = core::mem::take(&mut s.x[i]);
        if id > 0 {
            tail.push(usize::from(id - 1))
        }
    }
    cascade_play(g, s, &tail, source, verify)
}
pub(crate) const CASCADE: u8 = 99;
pub(crate) const ORDER_N: usize = 152;
pub(crate) fn cascade_play(
    g: &Game,
    s: State,
    queue: &[usize],
    source: usize,
    physical: bool,
) -> (u64, Mass) {
    if s.won() {
        return (1, vec![(s, 1)]);
    }
    if queue.is_empty() {
        let mut z = s;
        if source < TYPES {
            add(&mut z.r, source)
        }
        return (1, vec![(z, 1)]);
    }
    let k = queue[0];
    let c = g.cards[k];
    assert!(can_collect(c));
    // A skill blocked by Smog goes to its result pile before target
    // selection. The queue gate excludes non-discard result exceptions.
    if unplayable(c) || smogged(g, &s, c) {
        let mut z = s;
        add(&mut z.r, k);
        return cascade_play(g, z, &queue[1..], source, physical);
    }
    let mut targets = if c.target == 1 {
        (0..4u8)
            .filter(|&j| s.x[loc(HP, j as usize)] != 0)
            .collect::<Vec<_>>()
    } else {
        vec![0]
    };
    if physical {
        targets.reverse()
    }
    assert!(!targets.is_empty());
    let mut chunks = vec![];
    for j in targets {
        let mut temp = s;
        assert_eq!(temp.x[CHEAP], 0);
        temp.x[CHEAP] = k as u8 + 1;
        add(&mut temp.h, k);
        let action = play(g, temp, if j == 3 { 93 } else { 88 + j });
        let (den, branches) = branches(g, action, physical);
        let mut parts = vec![];
        for (mut state, w) in branches {
            let (d, mut v) = if state.x[CHOICE] != 0 {
                suspend_chain(&mut state, source, &queue[1..]);
                (1, vec![(state, 1)])
            } else {
                cascade_play(g, state, &queue[1..], source, physical)
            };
            for (y, _) in &mut v {
                y.x[REFLECTED] += action.cost
            }
            parts.push((w, d, v))
        }
        let (d, v) = conditional(parts);
        assert_eq!(d % den, 0);
        chunks.push((1, d, v))
    }
    conditional(chunks)
}
pub(crate) fn collect_chain(
    g: &Game,
    mut s: State,
    q: &mut Vec<usize>,
    k: usize,
    physical: bool,
) -> (u64, Mass) {
    if q.len() == s.x[ORDER_N] as usize || s.b == 0 && s.r == 0 {
        s.x[ORDER_N] = 0;
        return cascade_play(g, s, q, k, physical);
    }
    if s.b == 0 {
        s.b = s.r;
        s.r = 0
    }
    let mut parts = vec![];
    let input = if s.x[TOP] > 0 {
        one(s.x[TOP] as usize - 1)
    } else {
        s.b
    };
    for (j, w) in items(input, physical) {
        let mut y = s;
        if y.x[TOP] > 0 {
            pop_top(&mut y)
        }
        take(&mut y.b, j);
        q.push(j);
        let (d, v) = collect_chain(g, y, q, k, physical);
        q.pop();
        parts.push((w, d, v))
    }
    conditional(parts)
}

// Extra block listeners. The admission set is in math5.Game. Only card
// gains occur in these subdomains. There is one possible Unmovable and
// history includes gains which took place before the power was played.
pub(crate) const PERSIST: u8 = 100;
pub(crate) const DOUBLE_GUARD: u8 = 101;
pub(crate) const RETALIATE: u8 = 102;
pub(crate) const HOLD_BLOCK: usize = 153;
pub(crate) const DOUBLE_FIRST: usize = 154;
pub(crate) const ATTEMPT: usize = 155; // 0 not tracked, 1 fresh, 2 consumed
pub(crate) const BLOCK_HIT: usize = 156;
pub(crate) const BANK_HIGH: usize = 157;
pub(crate) fn armor(x: &[u8; KEYS]) -> u16 {
    x[D] as u16 + 256 * x[BANK_HIGH] as u16
}
pub(crate) fn set_guard(x: &mut [u8; KEYS], a: u16) {
    let v = a.min(999);
    x[D] = v as u8;
    x[BANK_HIGH] = (v >> 8) as u8;
}
#[cfg(test)]
pub(crate) fn card_gain(z: &mut State, value: u8, times: u8) {
    grant_block(z, value, true, times)
}
pub(crate) fn start_guard(y: &mut [u8; KEYS], incoming: u16) {
    if y[ATTEMPT] != 0 {
        y[ATTEMPT] = 1
    }
    let keep = if y[HOLD_BLOCK] != 0 {
        armor(y).saturating_sub(incoming)
    } else if y[CLAMP] != 0 {
        armor(y).saturating_sub(incoming).min(10)
    } else {
        0
    };
    set_guard(y, keep)
}

// Single generated colorless rider in the D0 templates. Upper-layer code
// decides when to drink each potion and when to skip.
pub(crate) const ENTRY: u8 = 103;
pub(crate) const FINESSE: u8 = 104;
pub(crate) const FLASH: u8 = 105;
pub(crate) const IMPATIENT: u8 = 106;
pub(crate) const MASTER: u8 = 107;
pub(crate) const MIND: u8 = 108;
pub(crate) const PRODUCE: u8 = 109;
pub(crate) const PROLONG: u8 = 110;
pub(crate) const PROWESS: u8 = 111;
pub(crate) const SCRAWL: u8 = 112;
pub(crate) const SHOCK: u8 = 113;
pub(crate) const LAST_GUARD: u8 = 114;
pub(crate) const LAST_STRIKE: u8 = 115;
pub(crate) const ETERNAL: u8 = 116;
pub(crate) const FISTS: u8 = 117;
pub(crate) fn clean_card(z: &mut State, k: usize) {
    take(&mut z.b, k);
    z.x[USED] = 1;
    if z.x[TOP] == (k + 1) as u8 {
        pop_top(z)
    }
    if z.x[WAIT] != 0 {
        add(&mut z.r, z.x[WAIT] as usize - 1);
        z.x[WAIT] = 0;
        z.x[CHOICE] = 0;
    }
}
pub(crate) fn summon(z: &mut State, k: usize, c: Card) {
    z.x[PET] += 3 + 2 * c.up;
    match size(z.b) {
        0 => (),
        1 => clean_card(z, z.b.trailing_zeros() as usize / 8),
        _ => {
            assert_eq!(z.x[TOP], 0);
            z.x[CHOICE] = CLEANSE;
            z.x[WAIT] = k as u8 + 1
        }
    }
}

pub const EXTRA_SALE: u8 = 131;
pub const ANGER_SALE: u8 = 132;
pub(crate) fn discount_hand(g: &Game, s: &mut State) {
    // Snapshot before applying any cut: an instance must only move one price step.
    let initial = s.h;
    for j in 0..g.n {
        let c = g.cards[j];
        let n = count(initial, j);
        if g.enemy == 112 && n > 0 && matches!(c.kind, SALE | 14) {
            let tag = if c.kind == SALE {
                EXTRA_SALE
            } else {
                ANGER_SALE
            };
            let bin = (0..g.n)
                .find(|&x| g.cards[x].kind == tag && g.cards[x].up == c.up)
                .expect("price classes");
            for _ in 0..n {
                take(&mut s.h, j);
                add(&mut s.h, bin)
            }
            continue;
        }
        if n == 0
            || c.hit == 0
            || matches!(c.kind, SALE | EXTRA_SALE | ANGER_SALE | WIND)
            || (c.energy == 0 && g.enemy != 112)
        {
            continue;
        }
        if !g.razor {
            // Separate equal attacks only while their effective fees differ.
            // bins is one-based here. With RazorTooth it belongs to upgrades instead.
            let source = if g.bins[j] == 0 {
                j as u8 + 1
            } else {
                g.bins[j]
            };
            let next = (s.x[MARK + j] + 1).min(c.energy);
            if let Some(dest) = (0..g.n).find(|&k| g.bins[k] == source && s.x[MARK + k] == next) {
                for _ in 0..n {
                    take(&mut s.h, j);
                    add(&mut s.h, dest);
                }
                continue;
            }
        }
        if c.kind == 0 && (0..g.n).any(|k| g.cards[k].kind == SALE && g.cards[k].up == c.up) {
            let alt = (0..g.n)
                .find(|&k| g.cards[k].kind == SALE && g.cards[k].up == c.up)
                .unwrap();
            for _ in 0..n {
                take(&mut s.h, j);
                add(&mut s.h, alt)
            }
        } else {
            assert_eq!(n, 1);
            s.x[MARK + j] = (s.x[MARK + j] + 1).min(c.energy + u8::from(g.enemy == 112))
        }
    }
}
// Price classes saturate at base plus the maximum reachable surcharge.
// The played instance loses its discount. Copies are made before expiration.
pub(crate) fn after_use(g: &Game, z: &mut State, j: usize) -> usize {
    if !g.razor && (1..=16).contains(&g.bins[j]) {
        return usize::from(g.bins[j] - 1);
    }
    z.x[MARK + j] = 0;
    if !matches!(g.cards[j].kind, SALE | EXTRA_SALE | ANGER_SALE) {
        return j;
    }
    (0..g.n)
        .find(|&k| {
            g.cards[k].kind == (if g.cards[j].kind == ANGER_SALE { 14 } else { 0 })
                && g.cards[k].up == g.cards[j].up
        })
        .unwrap()
}

// Hand-bound effects and charges that persist until a later turn.
// The potion menu is ordered. A pair is replaced with the remaining
// single code on consumption or discard.
pub(crate) const MANTLE: usize = 104;
pub(crate) const CONSEQUENCE: usize = 105;
pub(crate) const BANK: usize = 106;
pub(crate) const ROUGE: usize = 107;
pub(crate) const BUCKLE: usize = 108;
pub(crate) const RADIANCE: usize = 109;
pub(crate) const FORESEE: u8 = 14;
pub(crate) const SLEEP: u8 = 53;
pub(crate) const SHAWL: u8 = 54;
pub(crate) fn unplayable(c: Card) -> bool {
    ethereal(c) || c.kind == SADNESS || c.kind == INJURY || c.kind == SLEEP || c.kind == INFECTION
}
pub(crate) fn pair(id: u8) -> Option<(u8, u8)> {
    match id {
        12 => Some((3, 1)),
        13 => Some((3, 8)),
        20 => Some((18, 19)),
        22 => Some((21, 6)),
        _ => None,
    }
}
pub(crate) fn extract(z: &mut State, j: usize) {
    assert_eq!(z.x[TOP], 0);
    take(&mut z.b, j);
    if size(z.h) == 10 {
        add(&mut z.r, j)
    } else {
        add(&mut z.h, j)
    }
    z.x[CHOICE] = 0;
}
pub(crate) fn late_start(y: &mut [u8; KEYS]) {
    y[D] += y[BANK];
    y[BANK] = 0;
    if y[ROUGE] > 0 {
        y[ROUGE] -= 1;
        if y[ROUGE] == 0 {
            y[STR] += 1;
            y[DEX] += 1
        }
    }
    if y[RADIANCE] > 0 {
        y[E] += 1;
        y[RADIANCE] -= 1
    }
}

// Play-count modifiers stack additively. Resolve every copy (including
// debuffs and changed Strength) before the single paid card is discarded.
// A Headbutt choice saves the remaining repeats. Draws may be grouped only
// when no admitted effect can observe the intervening hand.
pub(crate) const DUPLICATE: usize = 110;
pub(crate) const FOE_STR: usize = 111;
pub(crate) const SPIRAL: u8 = 55;
pub(crate) const FIGHT: u8 = 56;
pub(crate) const TWO_BURNS: u8 = 49;
pub(crate) const AGAIN: usize = 291;
pub(crate) const REPEAT_ACT: usize = 292;
pub(crate) fn repeat_card(g: &Game, mut s: State, a: u8, k: usize) -> Move {
    let c = g.cards[k];
    let bonus = u8::from(s.x[TWICE] > 0 && c.hit != 0);
    s.x[TWICE] -= bonus;
    let times = 1
        + u8::from(s.x[STEW] > 0 && has_strike(s, k))
        + u8::from(c.kind == SPIRAL)
        + u8::from(s.x[DUPLICATE] > 0)
        + bonus;
    s.x[DUPLICATE] = s.x[DUPLICATE].saturating_sub(1);
    let mut m = copies(g, s, a, k, times);
    if s.x[SPINNER] != 0
        && m.state.h == 0
        && m.draw == 0
        && m.state.x[CHOICE] == 0
        && m.state.x[NO_DRAW] == 0
        && m.state.x[FORK] == 0
        && !m.state.won()
        && !defeated(&m.state.x)
    {
        m.draw = 1
    }
    m
}
pub(crate) fn copies(g: &Game, mut s: State, a: u8, k: usize, times: u8) -> Move {
    let c = g.cards[k];
    assert!(matches!(
        c.kind,
        0 | 1
            | 2
            | 8
            | 9
            | 10
            | 15
            | 18
            | 19
            | 25
            | 28
            | 32
            | 37
            | 41
            | 43
            | 48
            | 54
            | 68
            | 70
            | 71
            | 72
            | 74
            | 86
            ..=92
                | 118
                | 121
                | 4
                | 5
                | 6
                | 7
                | 11
                | 12
                | 13
                | 14
                | 16
                | 17
                | 24
                | 26
                | 27
                | 29
                | 30
                | 31
                | 38
                | 39
                | 47
                | 50
                | CINDER
                | SPIRAL
                | FIGHT
                | ROCK
                | 23
                | SLAM
                | DAGGER
                | CLASH
                | FINESSE
                | FLASH
                | MIND
                | LAST_GUARD
                | LAST_STRIKE
                | EYES
                | BEAM_CELL
                | DAGGER_SPRAY
    ));
    let discard = !persistent(c.kind) && !matches!(c.kind, 9 | 25 | 29 | 41);
    if c.kind != SPIRAL {
        assert!(
            s.x[HORN] == 0
                && s.x[LETTER] == 0
                && (s.x[ASH] == 0 || s.x[STEW] != 0 && has_strike(s, k))
                && s.x[PAPER] == 0
        )
    }
    let mut cnt = 0;
    let mut draws = 0;
    let mut cost = 0;
    for n in 0..times {
        if n > 0 {
            add(&mut s.h, k);
            if a >= 88 {
                s.x[CHEAP] = 1 + k as u8
            } else {
                s.x[E] += price(c, s, k)
            }
        }
        let mut out = play_inner(g, s, a);
        cost += out.cost;
        if out.state.won() || defeated(&out.state.x) {
            out.cost = cost;
            return out;
        }
        if out.cost > 0 {
            hurt_now(&mut out.state.x)
        }
        s = out.state;
        finish_relics(&mut s, c);
        if matches!(s.x[FORK], SURPRISE | BROOD) {
            // Victory over the original target cancels further repetitions.
            // The source already moved (or is held by out.after), so the
            // remaining event is solely the spawn and its suspended draw.
            assert_eq!(s.x[0], 0);
            out.state = s;
            out.cost = cost;
            out.state.x[NEST] = out.draw;
            out.draw = 1;
            return out;
        }
        if s.x[CHOICE] == 9 || s.x[FORK] == SWORD {
            s.x[AGAIN] = times - 1 - n;
            if s.x[AGAIN] > 0 && s.x[CHOICE] == 9 {
                s.x[REPEAT_ACT] = a
            }
            out.cost = cost;
            out.state = s;
            return out;
        }
        if s.x[FORK] == CINDER {
            s.x[FORK] = 0;
            cnt += 1
        } else {
            assert_eq!(s.x[CHOICE], 0);
            assert_eq!(s.x[FORK], 0);
            if out.draw > 0 {
                // No intermediate player stop. The recipe whitelist excludes
                // hand / deck observers and draw listeners between payments.
                assert_eq!(out.after, if c.kind == 25 { TYPES } else { k });
                draws += out.draw;
            } else if discard {
                take(&mut s.r, k)
            }
        }
        // A dead target stops taking hits, but each remaining repetition
        // still runs the card start / end hooks while combat is active.
    }
    let mut z = Move::new(s);
    z.cost = cost;
    if draws > 0 {
        assert_eq!(cnt, 0);
        z.draw = draws;
        if discard {
            z.after = k
        }
    } else if cnt == 0 {
        if discard {
            add(&mut z.state.r, k)
        }
    } else {
        z.draw = 1;
        z.after = k;
        z.state.x[FORK] = if cnt == 1 || size(s.h) == 1 {
            CINDER
        } else {
            TWO_BURNS
        }
    }
    z
}
pub(crate) fn dual_exhaust(mut s: State, k: usize, verify: bool) -> (u64, Mass) {
    let den = size(s.h) as u64;
    let mut parts = vec![];
    add(&mut s.r, k);
    s.x[USED] = 1;
    for (i, w) in items(s.h, verify) {
        let mut y = s;
        take(&mut y.h, i);
        for (j, z) in items(y.h, verify) {
            let mut x = y;
            take(&mut x.h, j);
            merge(&mut parts, x, w * z)
        }
    }
    (den * (den - 1), parts)
}

// Ethereal acquired during combat is local to the selected instance. A
// repeated class needs separate counts in all three piles. A singleton
// needs only a mark and cannot collide with another card during a shuffle.
pub(crate) const CLASH: u8 = 57;
pub(crate) const DAGGER: u8 = 58;
pub(crate) const EPIC: u8 = 59;
pub(crate) const SCULPT: u8 = 60;
pub(crate) const GHOST_STRIKE: u8 = 61;
pub(crate) const GHOST_DEFEND: u8 = 62;
pub(crate) const GHOST_ANGER: u8 = 63;
pub(crate) const CANNON: usize = 116;
pub(crate) const GHOST: usize = 117;
pub(crate) const SELECT_GHOST: u8 = 15;
pub(crate) fn ghosted(c: Card, s: State, j: usize) -> bool {
    ethereal(c)
        || matches!(c.kind, 61..=63 | DEFILE | FEAR8 | DEFY8)
        || (s.x[GHOST + j / 8] & (1 << (j % 8))) != 0
}
pub(crate) fn mark_ethereal(g: &Game, s: &mut State, j: usize) {
    assert!(count(s.h, j) > 0 && !ghosted(g.cards[j], *s, j));
    let c = g.cards[j];
    let kind = match c.kind {
        0 => GHOST_STRIKE,
        1 => GHOST_DEFEND,
        14 => GHOST_ANGER,
        _ => 0,
    };
    if kind != 0 {
        let alt = (0..g.n)
            .find(|&i| g.cards[i].kind == kind && g.cards[i].up == c.up)
            .unwrap();
        take(&mut s.h, j);
        add(&mut s.h, alt)
    } else {
        assert_eq!(count(s.h, j) + count(s.r, j) + count(s.b, j), 1);
        s.x[GHOST + j / 8] |= 1 << (j % 8);
    }
    if s.x[CHOICE] != 0 {
        s.x[CHOICE] = 0;
        add(&mut s.r, s.x[WAIT] as usize - 1);
        s.x[WAIT] = 0
    }
}
pub(crate) fn sculpt(g: &Game, z: &mut State, k: usize) {
    let mut cnt = 0;
    let mut pick = 0;
    for j in 0..g.n {
        if count(z.h, j) > 0 && !ghosted(g.cards[j], *z, j) {
            pick = j;
            cnt += count(z.h, j);
        }
    }
    if cnt > 1 {
        z.x[WAIT] = 1 + k as u8;
        z.x[CHOICE] = SELECT_GHOST
    }
    if cnt == 1 {
        mark_ethereal(g, z, pick)
    }
}
