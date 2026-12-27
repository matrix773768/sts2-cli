use crate::*;
pub(crate) fn intent_damage(i: u8, s: State, j: usize) -> (u8, u8) {
    if s.x[loc(HP, j)] == 0 {
        return (0, 0);
    }
    let m = s.x[PH] as usize;
    let k = s.x[BOOST];
    let pair = match i {
        0 | 4 | 7 | 19 => enemy_hit(i, m as u8, k, j),
        18 => [(0, 0), (6, 2), (16, 1)][m],
        100 => {
            if m == 1 {
                (0, 0)
            } else {
                (6 + k, 1)
            }
        }
        101 => [(13 + k, 1), (7 + k, 1), (0, 0)][m],
        102 => [(13 + k, 1), (2 + k, 4), (0, 0)][m],
        103 => [(0, 0), (8, 1), (14, 1)][m],
        104 => ([9, 12, 7][m] + k, 1),
        105 => [(0, 0), (4, 3), (8, 1)][(m + 2 * j) % 3],
        106 => {
            let d = slime_attack(s, j);
            (d, u8::from(d > 0))
        }
        SMALL_MIX..=MEDIUM_LEAF => thicket_attack(i, &s, j),
        SWARM => swarm_attack(&s, j),
        INK => ink_attack(s, j),
        118 => {
            if m == 0 || j == 1 {
                (0, 0)
            } else {
                (k + if m == 3 { 16 } else { 9 }, 1)
            }
        }
        117 | 129 => {
            if j == 0 {
                (
                    (if i == 129 { 9 } else { 12 }) * (s.x[PH] / 3),
                    u8::from(m >= 3),
                )
            } else {
                [(0, 0), (9, 1), (12, 1)][m % 3]
            }
        }
        107..=116 => new_attack(i, s, j),
        PHROG => worm_attack(s, j),
        STALKER | CLAM | GARDEN => dock_damage(i, m as u8, k, j),
        124 => {
            if m == 0 {
                (0, 0)
            } else if j == 0 {
                (9 + 2 * m as u8, 1)
            } else {
                (3 + 6 * (m as u8 - 1), 1)
            }
        }
        120..=123 => elite_intent(i, s),
        _ => unreachable!(),
    };
    // A positive attack reads its target-local Strength once per hit before
    // Weak, Vulnerable and temporary reductions. Zero denotes a non-attack.
    let pair = if pair.0 != 0 {
        (pair.0 + s.x[strength_lane(j)], pair.1)
    } else {
        pair
    };
    let mult = (if s.x[loc(WEAK, j)] > 0 {
        if j < 4 && s.x[DEBIL_T + j] > 0 {
            2
        } else {
            3
        }
    } else {
        4
    }) * (if s.x[PV] > 0 { 3 } else { 2 });
    let scale = if s.x[GIANT] != 0 && s.x[loc(VUL, j)] != 0 {
        16
    } else {
        8
    };
    (
        (pair.0.saturating_sub(s.x[drain_lane(j)]) as u16
            * mult
            * (if j < 4 && s.x[SHRINK8 + j] != 0 {
                7
            } else {
                10
            })
            / (10 * scale)) as u8,
        pair.1,
    )
}
pub(crate) const HOWL_WAIT: usize = 337;
pub(crate) fn end_turn(g: &Game, mut s: State) -> Move {
    s.x[DID_DOOM] = 0;
    if s.x[HOWL_WAIT] != 0 {
        let j = core::mem::take(&mut s.x[HOWL_WAIT]) as usize - 1;
        assert_eq!(g.cards[j].kind, HOWL);
        assert_eq!(s.x[CHEAP], 0);
        if s.x[ASH] > 0 {
            s.x[ASH] -= 1
        }
        // One public Howl exits Exhaust before the turn-end grants. Recycle
        // the same printed action, so the resolved instance enters discard.
        add(&mut s.h, j);
        s.x[CHEAP] = 1 + j as u8;
        event(Event::AutoPlay);
        let auto = play(g, s, 88);
        assert_eq!((auto.draw, auto.cost, auto.state.x[FORK]), (0, 0, 0));
        s = auto.state;
        if s.won() {
            let mut stop = Move::new(s);
            stop.turn = true;
            return stop;
        }
    }
    if g.enemy == 122 {
        s.x[SHELL] = 21
    }
    let prior = s;
    early_end(&mut s);
    finish_damage(g, prior, &mut s);
    if s.won() {
        let mut stop = Move::new(s);
        stop.turn = true;
        return stop;
    }
    // Arm at the start of turn end, before any block grants, in either inventory order.
    if s.x[ORICHALCUM] > 0 && armor(&s.x) == 0 {
        grant_block(&mut s, 6, false, 1)
    }
    if s.x[CLOAK] != 0 && s.h != 0 {
        let n = size(s.h);
        grant_block(&mut s, n, false, 1)
    }
    if s.x[PLATE] > 0 {
        let n = s.x[PLATE];
        grant_block(&mut s, n, false, 1);
        s.x[PLATE] -= 1
    }
    if s.x[RIPPLE] == 1 {
        grant_block(&mut s, 4, false, 1)
    }
    if s.x[RIPPLE] == 2 {
        s.x[RIPPLE] = 1
    }
    if s.x[DARK] != 0 {
        s.x[DARK] = s.x[DARK].saturating_add(1)
    }
    if s.x[PAIN] > 0 || s.x[ASHES] != 0 {
        for k in 0..g.n {
            if ghosted(g.cards[k], s, k) {
                let n = s.x[PAIN];
                let times = count(s.h, k);
                grant_block(&mut s, n, false, times);
                for _ in 0..times {
                    ashes(&mut s)
                }
            }
        }
    }
    if s.x[PARRY] != 0 && armor(&s.x) >= 10 && (0..4).filter(|&j| s.x[loc(HP, j)] > 0).count() > 1 {
        let mut m = Move::new(s);
        m.turn = true;
        m.draw = 1;
        m.state.x[FORK] = SHIELD_FORK;
        return m;
    }
    if passive(&mut s) {
        let mut m = Move::new(s);
        m.turn = true;
        m.draw = 1;
        return m;
    }
    let prior = s;
    enemy_boundary(&mut s);
    finish_damage(g, prior, &mut s);
    after_shield(g, s)
}
pub(crate) fn after_shield(g: &Game, mut s: State) -> Move {
    if s.x[POISON_T..POISON_T + 4] != [0; 4] {
        tick_poison(g, &mut s)
    }
    let mut out = Move::new(s);
    out.turn = true;
    out.draw = 5 + core::mem::take(&mut out.state.x[DRAW_SOON]);
    out.state.x[SNAP8..SNAP8 + 4].fill(0);
    if out.state.x[PLAY_NUMBER] > 0 {
        out.state.x[PLAY_NUMBER] = 1
    }
    if s.x[CLARITY] > 0 {
        out.draw += 1;
        out.state.x[CLARITY] -= 1
    }
    if s.x[PENDULUM] != 0 {
        out.state.x[PENDULUM] = 1 + s.x[PENDULUM] % 3;
        if out.state.x[PENDULUM] == 1 {
            out.draw += 1
        }
    }
    if s.x[STAMPEDE] == 2 {
        out.state.x[STAMPEDE] = 1
    }
    if out.state.won() {
        out.draw = 0;
        return out;
    }
    let mut incoming = s.x[GRIP] as u16;
    if g.enemy == PHROG {
        let k = (0..g.n).find(|&a| g.cards[a].kind == INFECTION).unwrap();
        incoming += 3 * count(s.h, k) as u16
    }
    incoming = resolve_hits(g, s, &mut out, incoming);
    if defeated(&out.state.x) {
        out.draw = 0;
        return out;
    }
    if g.enemy == 110 {
        collapse(g, &mut out.state)
    }
    out.state.x[HEAT] = 0;
    let pet = out.cost.min(s.x[PET]);
    out.cost -= pet;
    out.state.x[PET] -= pet;
    if out.state.won() {
        out.draw = 0;
        return out;
    }
    if out.state.x[PUZZLE] > 0 && out.cost > 0 {
        out.draw += 3;
        out.state.x[PUZZLE] = 0
    }
    let t = &mut out.state;
    for k in 0..g.n {
        if ghosted(g.cards[k], *t, k) {
            for _ in 0..count(t.h, k) {
                take(&mut t.h, k);
                out.draw += at_cleanup(t)
            }
        }
    }
    if t.x[KEEP] == 0 {
        t.r += t.h;
        let stay = (0..g.n)
            .filter(|&k| {
                matches!(
                    g.cards[k].kind,
                    SLEEP | RESTLESS | REAP | SADNESS | SNAKEBITE8
                ) || t.x[GLYPH + k] >> 4 == 5
            })
            .map(|k| one(k) * count(t.h, k) as u128)
            .sum::<u128>();
        t.r -= stay;
        t.h = stay
    }

    if !g.razor && t.x[EDGE + 1] != 0 {
        fold_redirect(g, t);
    }
    dispatch(t, Signal::TurnCleanup);
    let y = &mut t.x;
    retain_energy(y, &mut out.draw);
    start_guard(y, incoming);
    y[USED] = 0;
    y[NO_DRAW] = 0;
    y[KEEP] = y[KEEP].saturating_sub(1);
    y[DUPLICATE] = 0;
    for j in 0..4 {
        y[DEBIL_T + j] = y[DEBIL_T + j].saturating_sub(1);
        y[DRAIN + j] = 0;
        y[SHRINK8 + j] = y[SHRINK8 + j].saturating_sub(1);
        y[SHACKLED] = 0;
        y[loc(SHIELD, j)] = 0;
        y[loc(VUL, j)] = y[loc(VUL, j)].saturating_sub(1);
        y[loc(WEAK, j)] = y[loc(WEAK, j)].saturating_sub(1);
    }
    y[PW] = y[PW].saturating_sub(1);
    y[PV] = y[PV].saturating_sub(1);
    late_start(y);
    y[E] += core::mem::take(&mut y[PENDING_ENERGY]);
    y[E] += y[BONUS_ENERGY];
    y[STR] += y[FORM];
    if y[CLEAT] != 0 {
        y[CLEAT] = 0;
        let block = armor(y) + 14;
        set_guard(y, block)
    }
    if y[FLOWER] > 0 {
        y[FLOWER] = 1 + y[FLOWER] % 3;
        if y[FLOWER] == 1 {
            y[E] += 1
        }
    }
    let m = y[PH];
    y[PH] = (m + 1) % 3;
    match g.enemy {
        0 | 4 | 7 | 19 => {
            let (p, k, q, intents) = cycle(
                g.enemy,
                m,
                y[BOOST],
                [y[0], y[1]],
                g.enemy == 4 && y[GATE] != 0,
            );
            y[PH] = p;
            y[BOOST] = k;
            y[SHIELD..SHIELD + 2].copy_from_slice(&q);
            if g.enemy == 4 && m == 2 {
                y[PV] = 3;
                y[GATE] = 1
            }
            out.intents = intents
        }
        18 => {
            if m == 0 {
                y[SHIELD] = 10
            }
        }
        100 => {
            if m == 1 {
                y[BOOST] += 7
            }
        }
        101 => {
            if m == 1 {
                y[SHIELD] = 6
            } else if m == 2 {
                y[BOOST] += 3
            }
        }
        102 => {
            if m == 2 {
                y[BOOST] += 2;
                y[SHIELD] = 8
            }
        }
        103 => y[PH] = if m == 1 { 2 } else { 1 },
        106 => {
            y[PH] = m;
            out.intents = slime_move(g, t)
        }
        105 => (),
        SMALL_MIX..=MEDIUM_LEAF => out.intents = thicket_turn(g, t, m),
        SWARM => arm_roll(y),
        114 => out.intents = spores(y, m),
        119 => (),
        118 => out.intents = mist(g, t, m),
        117 | 129 => out.intents = twigs_and_spores(g, t, m),
        115 | 116 => {
            let lane = if g.enemy == 116 {
                if y[0] > 0 {
                    y[BOOST] += 2
                }
                1
            } else {
                2
            };
            y[PH] = 0;
            if y[lane] != 0 {
                if m == 0 {
                    y[GRIP] += 3;
                    out.intents = 6
                }
                if m == 1 {
                    y[SHIELD + lane] = 5
                }
            }
        }
        PHROG => next_brood(g, t, m),
        STALKER | CLAM | GARDEN => out.intents = dock_turn(g.enemy, s, y),
        124 => y[PH] = m + 1,
        120..=123 => elite_turn(g.enemy, y, m),
        107..=113 => {
            // The adjacent minion expires after attacking. Its draw joins the
            // next hand, but the energy grant precedes the normal refresh.
            if g.enemy == 111 && m == 2 && y[1] != 0 && y[HORN] != 0 {
                out.draw += 1
            }
            new_turn(g, t, m)
        }
        104 => {
            if m == 0 {
                y[PW] = 1
            }
            if m == 2 {
                y[BOOST] += 3
            }
            out.intents = 7 & !(1 << m)
        }
        _ => unreachable!(),
    }
    if t.won() {
        out.draw = 0;
        return out;
    }
    // End-of-side damage follows every actor's intent, including status creation.
    if t.x[DOOM_T..DOOM_T + 4] != [0; 4] {
        doom_end(g, t);
        // A side-end Doom kill stuns the corpse slugs after they acted,
        // before the next intent is committed. Resume the old telegraph.
        if g.enemy == 107 && t.x[STUN] == 1 {
            t.x[PH] = m
        }
    }
    demise_tick(g, t);
    if t.won() {
        out.draw = 0;
        return out;
    }
    reset_orb(t);
    let prior = *t;
    before_hand(g, t);
    finish_damage(g, prior, t);
    if t.won() {
        out.draw = 0;
        return out;
    }
    t.x[WOUNDED] = t.x[WOUNDED].min(1);
    if t.x[MANTLE] > 0 {
        let amount = t.x[CONSEQUENCE];
        let billed = self_cost(&mut t.x, amount);
        out.cost += billed;
        if billed > 0 {
            impact(t);
            if t.x[PUZZLE] != 0 {
                t.x[PUZZLE] = 0;
                out.draw += 3;
            }
            t.x[STR] += t.x[BLOOD];
            hurt_now(&mut t.x);
            let prior = *t;
            burn(t);
            finish_damage(g, prior, t);
        }
        grant_block(t, t.x[MANTLE], false, 1);
        collapse(g, t);
        // The registered turn-start cluster completes both charges.
        if defeated(&t.x) || (t.won() && t.x[BURN] == 0) {
            out.draw = 0;
            return out;
        }
    }
    if t.x[BURN] != 0 {
        let billed = self_cost(&mut t.x, s.x[BURN]);
        if billed > 0 {
            hurt_now(&mut t.x);
            out.cost += billed;
            impact(t);
            if t.x[PUZZLE] != 0 {
                t.x[PUZZLE] = 0;
                out.draw += 3;
            }
            t.x[STR] += t.x[BLOOD];
            let prior = *t;
            burn(t);
            finish_damage(g, prior, t);
        }
        collapse(g, t);
        if t.won() {
            out.draw = 0
        }
    }
    if out.intents != 0 && !t.won() {
        // Erase a coordinate only after the entire roll has completed.
        // Equal-weight Cartesian factors retain their original marginals.
        let x = &t.x;
        match g.enemy {
            106 if !(0..4).any(|j| x[loc(HP, j)] > 0 && x[loc(SLIME, j)] == 4) => {
                out.intents = (out.intents & 3) | ((out.intents >> 4) & 3)
            }
            115 if x[2] == 0 => out.intents = 1,
            114 | 116 if x[1] == 0 => out.intents = 1,
            SMALL_MIX..=MEDIUM_LEAF | 117 | 129 => {
                let lane = if g.enemy == SMALL_MIX { 2 } else { 1 };
                let mut mask = 0;
                for n in 0..6 {
                    if out.intents & (1 << n) == 0 {
                        continue;
                    }
                    let a = if x[lane] == 0 { 0 } else { n % 3 };
                    let b = if x[0] == 0 { 0 } else { n / 3 };
                    mask |= 1 << (a + 3 * b)
                }
                out.intents = mask;
            }
            _ => (),
        }
    }
    if g.enemy == INK && !t.won() {
        // Marginalize inactive coordinates. A turn-start reaction can remove
        // an actor after it rolled, but before the next public observation.
        out.intents = ink_turn(&mut t.x);
    }
    out
}

// Separate finite-life calibration. Admitted interactions only: physical
// Ruby hits, self damage, threshold, no recoil or ally redirects.
// Account for HP events in source order, including later hits after a revival.
pub(crate) const LIFE: usize = 120;
pub(crate) const MAX_LIFE: usize = 121;
pub(crate) const SKULL: usize = 122;
pub(crate) const TRACKED: usize = 123;
pub(crate) const VICIOUS: usize = 124;
pub(crate) const WIND: u8 = 64;
pub(crate) const HUNGER: u8 = 65;
pub(crate) const FAIRY: u8 = 23;
pub(crate) const LOSS_PENALTY: u8 = 128;
// Conditional intent choices, unblocked hit counters, decaying plate,
// and one after-attack grant per living gardener per player turn.
pub(crate) const STALKER: u8 = 125;
pub(crate) const CLAM: u8 = 126;
pub(crate) const GARDEN: u8 = 127;
pub(crate) const LAST_SWING: usize = 125;
pub(crate) const PLATED: usize = 126;
pub(crate) const STARTLED: usize = 127;
pub(crate) fn dock_damage(i: u8, m: u8, k: u8, j: usize) -> (u8, u8) {
    if i == STALKER {
        return [(14 + k, 1), (11 + k, 1), (4 + k, 2)][m as usize];
    }
    if i == CLAM {
        return if m == 0 { (11 + k, 1) } else { (0, 0) };
    }
    let p = m + [2, 0, 1, 3][j];
    let strength = 3 * (p / 4);
    [
        (5 + strength, 1),
        (7 + strength, 1),
        (1 + strength, 3),
        (0, 0),
    ][(p % 4) as usize]
}
pub(crate) fn dock_turn(i: u8, s: State, y: &mut [u8; KEYS]) -> u8 {
    let m = s.x[PH];
    if i == STALKER {
        y[FRAIL] = u8::from(m == 1);
        let options = if s.x[LAST_SWING] == m + 1 {
            7 ^ (1 << m)
        } else {
            7
        };
        y[LAST_SWING] = m + 1;
        return options;
    }
    if i == CLAM {
        if m == 1 {
            y[BOOST] += 4
        }
        y[PH] = m ^ 1;
        y[PLATED] = y[PLATED].saturating_sub(1);
        y[SHIELD] = y[PLATED].min(9)
    } else {
        y[PH] = m + 1;
        y[STARTLED] = 0
    }
    0
}
pub(crate) fn skittish(s: State, z: &mut State) {
    for j in 0..4 {
        let bit = 1 << j;
        let index = loc(HP, j);
        if z.x[STARTLED] & bit == 0 && z.x[index] > 0 && z.x[index] < s.x[index] {
            z.x[loc(SHIELD, j)] += 7;
            z.x[STARTLED] |= bit
        }
    }
}

// The defeated host remains in native slot zero. Replace that slot in
// the mathematical state: the four live spawn slots now use lanes 0..3.
pub(crate) const PHROG: u8 = 128;
pub(crate) const INFECTION: u8 = 66;
pub(crate) const BROOD: u8 = 75;
pub(crate) fn worm_attack(s: State, j: usize) -> (u8, u8) {
    let t = s.x[PH];
    if t == 1 {
        return (5, 4);
    }
    if t < 3 {
        return (0, 0);
    }
    let elapsed = t - 3 + (j % 2) as u8;
    if elapsed % 2 == 0 {
        (7 + elapsed, 1)
    } else {
        (0, 0)
    }
}
pub(crate) fn next_brood(g: &Game, s: &mut State, m: u8) {
    let k = (0..g.n).find(|&i| g.cards[i].kind == INFECTION).unwrap();
    if m == 0 {
        for _ in 0..3 {
            add(&mut s.r, k)
        }
    }
    if m >= 3 {
        for j in 0..4 {
            if s.x[loc(HP, j)] > 0 && (m - 3 + (j % 2) as u8) % 2 == 1 {
                add(&mut s.r, k)
            }
        }
    }
    s.x[PH] = if m == 1 { 0 } else { m + 1 }
}
pub(crate) fn spawn_mass(g: &Game, mut m: Move, audit: bool) -> (u64, Mass) {
    m.state.x[FORK] = 0;
    m.draw = m.state.x[NEST];
    m.state.x[NEST] = 0;
    m.state.x[PH] = 2;
    let (den, rows) = branches(g, m, audit);
    let mut all = Vec::with_capacity(rows.len() * 120);
    for (s, w) in rows {
        if audit {
            // Permutation reader by mixed radix selection without replacement.
            for rank in 0..120 {
                let mut x = rank;
                let mut choices = vec![22, 21, 20, 19, 18];
                let mut z = s;
                for i in 0..4 {
                    let d = choices.len();
                    z.x[loc(HP, i)] = choices.remove(x % d);
                    x /= d
                }
                all.push((z, w))
            }
        } else {
            for a in 18..=22 {
                for b in 18..=22 {
                    if a == b {
                        continue;
                    }
                    for c in 18..=22 {
                        if c != a && c != b {
                            for d in 18..=22 {
                                if d != a && d != b && d != c {
                                    let mut z = s;
                                    z.x[..3].copy_from_slice(&[a, b, c]);
                                    z.x[57] = d;
                                    all.push((z, w))
                                }
                            }
                        }
                    }
                }
            }
        }
    }
    if m.state.x[29] > 0 || m.state.x[30] > 0 {
        let mut joined = Vec::with_capacity(all.len());
        for (mut y, w) in all {
            for j in 0..4 {
                y.hit(j, y.x[29]);
                if y.x[loc(HP, j)] > 0 {
                    y.x[loc(VUL, j)] = y.x[30]
                }
            }
            y.x[29] = 0;
            y.x[30] = 0;
            merge(&mut joined, y, w)
        }
        return (den * 120, joined);
    }
    (den * 120, all)
}

// Single additional generated attack. All counters affecting later
// observations are public or reconstructed from observed damage events.
// The additional slots below are public counters. Slugs resume the exact
// telegraphed move after their ally dies; the telegraph is not discarded.
pub(crate) const STUN: usize = 44;
pub(crate) fn slug_stunned(wait: u8, j: usize) -> bool {
    wait == 1 || wait & (2 << j) != 0
}
pub(crate) const FRAIL: usize = 45;
pub(crate) const PET: usize = 46;
pub(crate) const CLEANSE: u8 = 12;
// Flyconid checks the latest three committed enemy moves. If the
// cooldowns mask all three branches the engine takes the first one.
pub(crate) fn spores(y: &mut [u8; KEYS], m: u8) -> u8 {
    if y[0] > 0 {
        y[BOOST] += 2
    } else {
        y[BOOST] = 0
    }
    y[FRAIL] = y[FRAIL].saturating_sub(1);
    if y[1] == 0 {
        y[PH] = 0;
        return 0;
    }
    y[28] = if m == 0 { 3 } else { y[28].saturating_sub(1) };
    y[29] = if m == 1 { 2 } else { y[29].saturating_sub(1) };
    if m == 0 {
        y[PV] += 2
    }
    if m == 1 {
        y[FRAIL] += 2
    }
    let mask = u8::from(y[28] == 0) + 2 * u8::from(y[29] == 0) + 4 * u8::from(m != 2);
    mask.max(1)
}
pub(crate) fn new_attack(i: u8, s: State, j: usize) -> (u8, u8) {
    let m = s.x[PH] as usize;
    match i {
        110 => {
            if j == 0 {
                if m == 0 {
                    (0, 0)
                } else {
                    (if m % 2 == 1 { 8 } else { 14 }, 1)
                }
            } else if m % 3 == 1 {
                (0, 0)
            } else {
                (6 + s.x[BOOST], 1)
            }
        }
        116 => {
            if j == 0 {
                (4 + s.x[BOOST], 1)
            } else {
                [(0, 0), (8, 1), (13, 1)][m]
            }
        }
        115 => {
            if j < 2 {
                (5, 1)
            } else {
                [(0, 0), (8, 1), (13, 1)][m]
            }
        }
        114 => {
            if j == 0 {
                (4 + s.x[BOOST], 1)
            } else {
                [(0, 0), (9, 1), (12, 1)][m]
            }
        }
        112 => [(7, 2), (9, 1), (18, 1)][m],
        113 => {
            if j == 0 {
                let k = s.x[BOOST];
                [(8 + k, 2), (7 + k, 2), (9 + k, 1)][m]
            } else if j == 1 && m == 4 {
                (10, 1)
            } else {
                (0, 0)
            }
        }
        111 => {
            if j == 1 || (m != 1) {
                (9, 1)
            } else {
                (6, 1)
            }
        }
        107 => {
            if slug_stunned(s.x[STUN], j) {
                (0, 0)
            } else {
                let k = s.x[BOOST];
                [(9 + k, 1), (0, 0), (3 + k, 2)][(m + j + s.x[28 + j] as usize) % 3]
            }
        }
        108 => [(0, 0), (14, 1), (5, 3)][m],
        109 => match s.x[SLIME + j] {
            5 => {
                if s.x[TRACKED] == 0 {
                    (0, 0)
                } else {
                    (1, 9)
                }
            }
            1 => {
                if m % 2 == 0 {
                    (0, 0)
                } else {
                    (16, 1)
                }
            }
            2 => (11, 1),
            4 => {
                if m % 2 == 0 {
                    (8 + s.x[BOOST], 1)
                } else {
                    (0, 0)
                }
            }
            3 => (if m % 3 == 2 { 13 } else { 6 }, 1),
            _ => unreachable!(),
        },
        _ => unreachable!(),
    }
}
pub(crate) fn new_turn(g: &Game, s: &mut State, m: u8) {
    let y = &mut s.x;
    match g.enemy {
        110 => {
            if m == 0 && y[0] > 0 {
                y[SLIME] = 1
            }
            if m % 3 == 1 && y[1] > 0 {
                y[BOOST] += 7
            }
            y[PH] = 1 + m % 6;
        }
        113 => {
            if m < 3 {
                // A dead thief does not debit the wallet, even if it still applies Weak.
                theft(y);
                if m == 1 {
                    y[PW] = 2
                }
                if m == 2 {
                    y[BOOST] += 2
                }
            } else {
                if m == 4 {
                    y[2] = 0;
                    y[WEAK + 2] = 0;
                    y[VUL + 2] = 0
                }
                y[PH] = 4;
            }
        }
        112 => y[TANGLED] = u8::from(m == 1),
        111 => {
            y[GATE] = 0;
            if m == 1 && y[SLIME] < 5 {
                y[1] = 8;
                y[DOOMED + 1] = 0;
                y[SLIME] += 1
            }
            if m == 2 {
                y[1] = 0;
                y[DOOMED + 1] = 0;
                y[VUL + 1] = 0;
                y[WEAK + 1] = 0;
                y[FOE_STR + 1] = 0
            }
            y[PH] = if m == 1 { 2 } else { 1 };
        }
        107 => {
            y[FRAIL] = y[FRAIL].saturating_sub(1);
            let wait = core::mem::take(&mut y[STUN]);
            if wait & 128 != 0 || wait == 1 {
                y[STUN] = wait & 14;
                if wait & 64 != 0 {
                    y[FRAIL] += 2
                }
                y[PH] = m
            } else {
                for j in 0..3 {
                    if y[j] == 0 {
                        continue;
                    }
                    if slug_stunned(wait, j) {
                        y[28 + j] = (y[28 + j] + 2) % 3;
                    } else if (m as usize + j + y[28 + j] as usize) % 3 == 1 {
                        y[FRAIL] += 2
                    }
                }
            }
        }
        108 => {
            if m == 0 {
                let k = (0..g.n).find(|&j| g.cards[j].kind == 33).unwrap();
                for _ in 0..5 {
                    add(&mut s.r, k)
                }
                y[PW] = 3;
            }
            y[PH] = if m == 1 { 2 } else { 1 };
        }
        109 => {
            y[PH] = (m + 1) % 6;
            y[FRAIL] = y[FRAIL].saturating_sub(1);
            if y[TRACKED] == 0 && (0..3).any(|j| y[j] > 0 && y[SLIME + j] == 5) {
                y[TRACKED] = 1;
                y[FRAIL] += 2
            }
            for j in 0..3 {
                if y[j] == 0 {
                    continue;
                }
                if y[SLIME + j] == 4 && m % 2 == 1 {
                    y[BOOST] += 3
                }
                if y[SLIME + j] == 1 && m % 2 == 0 {
                    y[SHIELD + j] = 3
                }
                if y[SLIME + j] == 3 && m % 3 != 2 {
                    y[SHIELD + j] = 6
                }
            }
        }
        _ => unreachable!(),
    }
}
// Elite-specific counters are visible or reconstructible from revealed plays.
// Unpowered damage uses the same HP cap but does not receive Slow.
pub(crate) const SHELL: usize = 64;
pub(crate) const SLOW: usize = 65;
pub(crate) const SHRIEK: usize = 66;
pub(crate) const CHARGE: usize = 67;
pub(crate) fn elite_intent(i: u8, s: State) -> (u8, u8) {
    let m = s.x[PH] as usize;
    let k = s.x[BOOST];
    match i {
        120 => {
            if m < 2 {
                (0, 0)
            } else {
                (15 + k, 1)
            }
        }
        121 => [(19 + k, 1), (4 + k, 3)][m],
        122 => [(16 + k, 1), (16 + k, 1), (11 + k, 1), (8 + k, 2)][m],
        123 => [(18 + s.x[CHARGE], 1), (4, 3), (0, 0), (0, 0)][m],
        _ => unreachable!(),
    }
}
pub(crate) fn elite_turn(i: u8, x: &mut [u8; KEYS], m: u8) {
    match i {
        120 => {
            if m == 1 {
                x[BOOST] = 10
            }
            x[PH] = (m + 1).min(2);
            x[SLOW] = 0;
        }
        121 => {
            x[BOOST] += 1;
            x[PH] = 1 - m
        }
        122 => {
            x[PH] = (m + 1) % 4;
            if m == 2 {
                x[BOOST] += 4
            }
            x[SHELL] = 21;
        }
        123 => {
            if m == 0 {
                x[CHARGE] = 0
            }
            if m == 1 {
                x[CHARGE] = 6
            }
            if m == 3 {
                x[PV] = 99
            }
            x[PH] = [1, 0, 3, 0][m as usize];
        }
        _ => unreachable!(),
    }
}

// A Cartesian product of two independent enemy states. Encode the
// consecutive CLUMP_SHOT marker separately to keep the product within six
// public observation codes. Dead lanes contribute a point mass.
pub(crate) const CLARITY: usize = 79;
pub(crate) fn twigs_and_spores(g: &Game, s: &mut State, m: u8) -> u8 {
    let y = &mut s.x;
    let m1 = m / 3;
    let mut fly = spores(y, m % 3);
    y[BOOST] = 0;
    if fly == 0 {
        fly = 1
    }
    if g.enemy == 129 {
        if y[0] == 0 {
            return fly;
        }
        if m1 == 0 {
            let k = (0..g.n).find(|&j| g.cards[j].kind == 25).unwrap();
            add(&mut s.r, k);
            add(&mut s.r, k);
            return fly << 3;
        }
        return fly;
    }
    let (rest, bite) = if y[0] == 0 {
        (true, false)
    } else if m1 == 0 {
        let k = (0..g.n).find(|&j| g.cards[j].kind == 25).unwrap();
        add(&mut s.r, k);
        (false, true)
    } else {
        (true, y[LEAF_M] == 0)
    };
    y[LEAF_M] = m1;
    let mask = u8::from(rest) * fly + u8::from(bite) * (fly << 3);
    assert!(matches!(mask.count_ones(), 1 | 2 | 4));
    mask
}

// Weighted simultaneous deal/intent reveal. Two distinct SWIPE phases
// display the same damage but have different next-state kernels. The public
// history of moves resolves which phase the actor is in.
pub(crate) const WOUNDED: usize = 80; // 0 irrelevant, 1 armed, 2 saw actual HP loss
pub(crate) const FROST: usize = 81;
pub(crate) const FOG: u8 = 118;
pub(crate) fn phase_sum(i: u8, mask: u8) -> u64 {
    if i == FOG && mask != 0 {
        assert_eq!(mask, 12);
        5
    } else {
        u64::from(mask.count_ones().max(1))
    }
}
pub(crate) fn phase_mass(i: u8, mask: u8, j: u8) -> u64 {
    if i == FOG && mask != 0 {
        match j {
            2 => 2,
            3 => 3,
            _ => unreachable!(),
        }
    } else {
        1
    }
}
pub(crate) fn mist(g: &Game, s: &mut State, m: u8) -> u8 {
    let y = &mut s.x;
    if m != 0 && y[1] > 0 {
        let j = (0..g.n).find(|&a| g.cards[a].kind == 33).unwrap();
        for _ in 0..3 {
            add(&mut s.r, j)
        }
    }
    if y[1] == 0 {
        y[FOE_STR + 1] = 0;
        y[1] = 6
    }
    if m == 1 || m == 2 {
        y[BOOST] += 1
    }
    y[PH] = if m == 2 { 3 } else { 1 };
    if m == 1 {
        12
    } else {
        0
    }
}
pub(crate) fn hurt_now(y: &mut [u8; KEYS]) {
    if y[WOUNDED] > 0 {
        y[WOUNDED] = 2
    }
}

// Inklet JAB lanes alternate. Bits in PH specify which lanes rolled
// WHIRLWIND instead of GAZE. Inactive bits are not sampled.
pub(crate) const INK: u8 = 119;
pub(crate) const SLIP: usize = 82;
pub(crate) const PLATE: usize = 83;
pub(crate) const CLEAT: usize = 84;
pub(crate) const INK_PHASE: usize = 85;
pub(crate) const DEFER: usize = 86;
pub(crate) const MARK: usize = 88;
pub(crate) const PLAN_CARD: u8 = 51;
pub(crate) const SALE: u8 = 52;
pub(crate) fn ink_attack(s: State, j: usize) -> (u8, u8) {
    let x = s.x;
    if (j == 1) == (x[INK_PHASE] > 0) {
        return (4, 1);
    }
    if (x[PH] >> j) & 1 != 0 {
        (3, 3)
    } else {
        (11, 1)
    }
}
pub(crate) fn ink_turn(y: &mut [u8; KEYS]) -> u8 {
    y[INK_PHASE] ^= 1;
    y[PH] = 0;
    let mut opts = 1u8;
    for j in 0..3 {
        if y[j] > 0 && (j == 1) != (y[INK_PHASE] > 0) {
            opts |= opts << (1 << j)
        }
    }
    opts
}
