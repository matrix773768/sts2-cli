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
pub(crate) fn injury_count(s: State, i: u8, next: &mut State) {
    if s.x[INJURIES] == 0 {
        return;
    }
    let mut guard = s.x[D];
    for j in 0..4 {
        let (hit, n) = intent_damage(i, s, j);
        for _ in 0..n {
            if hit > guard {
                impact(next)
            }
            guard = guard.saturating_sub(hit)
        }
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
        if y.x[ASH] > 0 {
            y.x[ASH] += 1;
        }
        y.x[USED] = 1;
        let mut base = c.hit as u16;
        if c.kind == 13 {
            base += (2 + c.up as u16) * g.strikes as u16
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
    take(&mut z.h, k);
    expire_grant(z, k);
    if z.x[CHEAP] == 1 + k as u8 {
        z.x[CHEAP] = 0
    }
    z.x[USED] = 1;
    z.x[D] += z.x[PAIN];
    exhaust_draw(z)
}
pub(crate) fn sweep(g: &Game, z: &mut State, c: Card) {
    let mut block = 5 + 2 * c.up + z.x[DEX];
    if z.x[FRAIL] > 0 {
        block = block * 3 / 4
    }
    for j in 0..g.n {
        if g.cards[j].hit != 0 {
            continue;
        }
        for _ in 0..count(z.h, j) {
            assert_eq!(lose_card(g, z, j), 0);
            z.x[D] += block
        }
    }
}
pub(crate) fn random_grit(g: &Game, s: State, k: usize, verify: bool) -> (u64, Mass) {
    let mut out = vec![];
    for (j, n) in items(s.h, verify) {
        let mut y = s;
        assert_eq!(lose_card(g, &mut y, j), 0);
        add(&mut y.r, k);
        fan(&mut y);
        merge(&mut out, y, n)
    }
    (size(s.h) as u64, out)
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
// Scope: one Cascade, at most two targets, at most one extra fixed draw
// (Shrug It Off), no nested choices or on-damage triggers.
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
        add(&mut z.r, source);
        return (1, vec![(z, 1)]);
    }
    let k = queue[0];
    let c = g.cards[k];
    assert!(matches!(
        c.kind,
        0..=5 | 7 | 11 | 12 | 13 | 23 | 24 | 39 | 41 | 47
    ));
    if ethereal(c) {
        let mut z = s;
        add(&mut z.r, k);
        return cascade_play(g, z, &queue[1..], source, physical);
    }
    let mut targets = if c.target == 1 {
        (0..2u8)
            .filter(|&j| s.x[j as usize] != 0)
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
        let action = play(g, temp, 88 + j);
        assert_eq!(action.cost, 0);
        assert_eq!(action.state.x[CHOICE], 0);
        let (den, branches) = branches(g, action, physical);
        let mut parts = vec![];
        for (state, w) in branches {
            let (d, v) = cascade_play(g, state, &queue[1..], source, physical);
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
    assert_eq!(s.x[TOP], 0);
    for (j, w) in items(s.b, physical) {
        let mut y = s;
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
pub(crate) fn card_gain(z: &mut State, value: u8, times: u8) {
    if value == 0 {
        return;
    }
    let d = if z.x[DOUBLE_FIRST] != 0 && z.x[ATTEMPT] == 1 {
        2
    } else {
        1
    };
    if z.x[ATTEMPT] != 0 {
        z.x[ATTEMPT] = 2
    }
    for _ in 0..times {
        let mut pay = value as u16 * d;
        if z.x[BRACE] > 0 {
            pay *= 2;
            z.x[BRACE] = 0
        }
        let n = armor(&z.x) + pay;
        set_guard(&mut z.x, n);
        if z.x[BLOCK_HIT] != 0 {
            z.hit(0, z.x[BLOCK_HIT]);
            if z.won() {
                break;
            }
        }
    }
}
pub(crate) fn start_guard(y: &mut [u8; KEYS], incoming: u16) {
    if y[ATTEMPT] != 0 {
        y[ATTEMPT] = 1
    }
    let keep = if y[HOLD_BLOCK] != 0 {
        armor(y).saturating_sub(incoming)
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

pub(crate) fn discount_hand(g: &Game, s: &mut State) {
    for j in 0..g.n {
        let c = g.cards[j];
        let n = count(s.h, j);
        if n == 0 || c.hit == 0 || c.kind == SALE {
            continue;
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
            s.x[MARK + j] = (s.x[MARK + j] + 1).min(c.energy)
        }
    }
}
// Stacked discounts on a one-cost Strike are equivalent to one. The
// alternate bin goes back into the base group as the card is played.
pub(crate) fn after_use(g: &Game, z: &mut State, j: usize) -> usize {
    z.x[MARK + j] = 0;
    if g.cards[j].kind != SALE {
        return j;
    }
    (0..g.n)
        .find(|&k| g.cards[k].kind == 0 && g.cards[k].up == g.cards[j].up)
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
    ethereal(c) || c.kind == SLEEP || c.kind == INFECTION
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
// The checked domain excludes on-play listeners, draw and new choices.
pub(crate) const DUPLICATE: usize = 110;
pub(crate) const FOE_STR: usize = 111;
pub(crate) const SPIRAL: u8 = 55;
pub(crate) const FIGHT: u8 = 56;
pub(crate) const TWO_BURNS: u8 = 49;
pub(crate) fn repeat_card(g: &Game, mut s: State, a: u8, k: usize) -> Move {
    let c = g.cards[k];
    let j = ((a - 1) % 4) as usize;
    let bonus = u8::from(s.x[TWICE] > 0 && c.hit != 0);
    s.x[TWICE] -= bonus;
    let times = 1 + u8::from(c.kind == SPIRAL) + u8::from(s.x[DUPLICATE] > 0) + bonus;
    assert!(matches!(
        c.kind,
        0 | 1 | 2 | 4 | 5 | 12 | 13 | 16 | 24 | CINDER | SPIRAL | FIGHT | 39 | 47 | ROCK | 23
    ));
    assert!(
        s.x[HORN] == 0 && s.x[FAN] == 0 && s.x[LETTER] == 0 && s.x[ASH] == 0 && s.x[PAPER] == 0
    );
    s.x[DUPLICATE] = s.x[DUPLICATE].saturating_sub(1);
    let mut cnt = 0;
    for n in 0..times {
        if n > 0 {
            add(&mut s.h, k);
            s.x[E] += price(c, s, k)
        }
        let out = play_inner(g, s, a);
        if out.state.won() {
            return out;
        }
        assert_eq!(out.cost, 0);
        s = out.state;
        if s.x[FORK] == CINDER {
            s.x[FORK] = 0;
            cnt += 1
        } else {
            assert!(out.draw == 0 && s.x[CHOICE] == 0);
            take(&mut s.r, k);
        }
        // Iron Wave still grants block on replay even after the first hit kills.
        if c.target == 1 && s.x[loc(HP, j)] == 0 && !matches!(c.kind, 5 | 47) {
            break;
        }
    }
    let mut z = Move::new(s);
    if cnt == 0 {
        add(&mut z.state.r, k)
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
    ethereal(c) || matches!(c.kind, 61..=63) || (s.x[GHOST + j / 8] & (1 << (j % 8))) != 0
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
