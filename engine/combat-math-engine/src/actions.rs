use crate::*;
pub fn play(g: &Game, s: State, act: u8) -> Move {
    if s.x[CHOICE] == OFFER_CHOICE {
        return choose_offer(g, s, act).expect("checked candidate");
    }
    if forced_only(&s) {
        event(Event::ForcedResume);
    }
    if s.x[REFLECTED] > 0 {
        assert_eq!(act, 0);
        let mut z = Move::new(s);
        z.cost = s.x[REFLECTED];
        z.state.x[REFLECTED] = 0;
        return z;
    }
    if s.x[DEFER] > 0 {
        assert_eq!(act, 0);
        assert_eq!(s.x[STAMPEDE], 2);
        let mut z = s;
        z.x[DEFER] = 0;
        let mut o = if z.won() {
            Move::new(z)
        } else {
            end_turn(g, z)
        };
        o.cost += s.x[DEFER];
        return o;
    }
    if (1..=64).contains(&act) {
        let k = ((act - 1) / 4) as usize;
        if s.x[DUPLICATE] > 0 || g.cards[k].kind == SPIRAL || s.x[TWICE] > 0 && g.cards[k].hit != 0
        {
            return repeat_card(g, s, act, k);
        }
    }
    let mut o = play_inner(g, s, act);
    if (g.enemy == 115 && o.state.x[2] == 0) || (g.enemy == 116 && o.state.x[1] == 0) {
        o.state.x[GRIP] = 0
    }
    if g.enemy == 113 {
        if o.state.x[FORK] == SURPRISE {
            o.state.x[NEST] = o.draw;
            o.draw = 1;
        }
        // Heist creates reward gold. The in-combat wallet stays debited.
    }
    if o.state.x[FORK] == BROOD {
        o.state.x[NEST] = o.draw;
        o.draw = 1
    }
    if !o.turn && o.cost > 0 {
        hurt_now(&mut o.state.x)
    }
    if g.enemy == FOG {
        collapse(g, &mut o.state)
    }
    o
}
pub(crate) fn play_inner(g: &Game, s: State, act: u8) -> Move {
    if act == 0 {
        event(Event::End);
        if auto_check(g, s) {
            let mut m = Move::new(s);
            m.draw = 1;
            m.state.x[STAMPEDE] = 2;
            m.state.x[FORK] = POST_PLAY;
            return m;
        }
        return end_turn(g, s);
    }
    let mut o = Move::new(s);
    let z = &mut o.state;
    if (82..88).contains(&act) || act == 91 || act == 92 || (94..=97).contains(&act) {
        consume(g, &mut o, act);
        collapse(g, &mut o.state);
        return o;
    }
    if (65..82).contains(&act) {
        event(Event::ResumeChoice);
        if act == 81 {
            if (1..=3).contains(&s.x[CHOICE]) {
                z.x[D] += z.x[RAGE]
            }
            z.x[CHOICE] = 0;
            fan(z);
            return o;
        }
        let k = act as usize - 65;
        if z.x[CHOICE] == UPGRADE_CHOICE {
            forge_one(g, z, k);
            return o;
        }
        if z.x[CHOICE] == CHOOSE_FUEL {
            consume_fuel(g, &mut o, k);
            return o;
        }
        if z.x[CHOICE] == THROW {
            z.x[D] += z.x[RAGE];
            fan(z);
            take(&mut z.h, k);
            add(&mut z.r, k);
            add(&mut z.r, z.x[WAIT] as usize - 1);
            z.x[CHOICE] = 0;
            z.x[WAIT] = 0;
            return o;
        }
        if z.x[CHOICE] == ASH_CHOICE {
            take(&mut z.h, k);
            z.x[USED] = 1;
            if z.h == 0 {
                z.x[CHOICE] = 0
            }
            return o;
        }
        if z.x[CHOICE] == SELECT_GHOST {
            mark_ethereal(g, z, k);
            return o;
        }
        if z.x[CHOICE] == FORESEE {
            extract(z, k);
            return o;
        }
        if z.x[CHOICE] == CLEANSE {
            clean_card(z, k);
            return o;
        }
        if z.x[CHOICE] == MEMORY_CHOICE {
            memory(z, k);
            return o;
        }
        take(&mut z.r, k);
        if z.x[CHOICE] == 9 {
            add(&mut z.b, k);
            push_top(z, k);
            z.x[CHOICE] = 0;
            z.x[D] += z.x[RAGE];
            add(&mut z.r, z.x[WAIT] as usize - 1);
            z.x[WAIT] = 0;
        } else {
            add(&mut z.h, k);
            z.x[CHOICE] -= 1;
            if z.r == 0 || size(z.h) == 10 {
                z.x[CHOICE] = 0
            }
        }
        if z.x[CHOICE] == 0 {
            if (1..=3).contains(&s.x[CHOICE]) {
                z.x[D] += z.x[RAGE]
            }
            fan(z)
        }
        return o;
    }
    let cheap = act >= 88;
    let (k, j) = if cheap {
        (
            s.x[CHEAP] as usize - 1,
            if act == 93 { 3 } else { (act - 88) as usize },
        )
    } else {
        ((act as usize - 1) / 4, (act as usize - 1) % 4)
    };
    let c = printed(g, s, k);
    let id = if c.kind == SALE { 0 } else { c.kind };

    let rule = recipe(c);
    let mut op = effect(
        id,
        c.up,
        price(c, s, k),
        c.hit,
        c.block,
        s.x[loc(VUL, j)] > 0,
    );
    let mut id = id;
    if let Some(r) = rule {
        assert_eq!(
            (r.fee, r.strike, r.guard, r.target),
            (c.energy, c.hit, c.block, c.target)
        );
        count_recipe(c);
        id = 250;
        op = Effect {
            fee: price(c, s, k),
            base: r.strike,
            guard: r.guard + if r.discard { size(s.r) } else { 0 },
            hits: r.hits,
            ..Effect::default()
        };
    }
    take(&mut z.h, k);
    if cheap {
        z.x[E] -= grant_cost(s, c);
        z.x[CHEAP] = 0
    } else {
        z.x[E] -= op.fee
    }
    expire_grant(z, k);
    let original = after_use(g, z, k);
    let k = hone(g, z, original);
    if c.hit > 0 {
        z.x[NEXT_FREE] = z.x[NEXT_FREE].saturating_sub(1)
    }
    let delayed = rule.is_some_and(|r| r.random != 0);
    if !delayed
        && (z.h == 0 || !(matches!(id, BURNING_PACT | BRAND) || (id == TRUE_GRIT && c.up != 0)))
    {
        watch_card(z, c)
    }
    let after_thorns = !delayed && g.enemy == 105 && c.hit != 0 && id != 44;
    if after_thorns {
        z.x[D] -= z.x[RAGE]
    }
    if z.x[FROST] > 0 && matches!(id, 8 | 37 | 49 | SHAWL) {
        z.x[FROST] = 0;
        z.x[D] += 7
    }
    if z.x[RIPPLE] == 1 && c.hit != 0 {
        z.x[RIPPLE] = 2
    }
    if g.enemy == 120 {
        z.x[SLOW] += 1
    }
    if g.enemy == 114 && skill(c) && z.x[30] > 0 {
        z.x[30] += 1;
        if z.x[30] == 11 {
            z.x[D] += 7;
            z.x[30] = 1
        }
    }
    if g.enemy == 111 && s.x[PH] != 0 && skill(c) {
        z.x[GATE] = 1
    }
    let shield = if id == SECOND_WIND {
        0
    } else if op.guard > 0 {
        op.guard + s.x[DEX] + if matches!(id, 1 | 35) { s.x[FAST] } else { 0 }
    } else {
        0
    };
    let frail = (g.enemy == 18 && s.x[PH] == 2) || s.x[FRAIL] != 0;
    let shield = if frail && shield > 0 && z.x[BRACE] != 0 {
        z.x[BRACE] = 0;
        (shield as u16 * 6 / 4) as u8
    } else if frail {
        shield * 3 / 4
    } else {
        shield
    };
    let times = if id == 15 && s.x[USED] > 0 { 2 } else { 1 };
    if z.x[HOLD_BLOCK] != 0 || z.x[ATTEMPT] != 0 || z.x[BLOCK_HIT] != 0 {
        card_gain(z, shield, times);
        if z.won() {
            return o;
        }
    } else {
        let block = times * shield;
        if block > 0 && z.x[BRACE] > 0 {
            z.x[D] += block;
            z.x[BRACE] = 0
        }
        z.x[D] += block;
    }
    if id == 30 {
        o.cost += 1
    }
    if matches!(id, 31 | WALL) {
        o.cost += 2
    }
    if id == BRAND {
        o.cost += 1
    }
    if id == OFFER {
        o.cost += 6
    }
    if o.cost > 0 {
        o.cost = pay(&mut z.x, o.cost);
        if o.cost > 0 {
            impact(z)
        }
        if defeated(&z.x) {
            return o;
        }
        if z.x[PUZZLE] > 0 {
            z.x[PUZZLE] = 0;
            if z.x[NO_DRAW] == 0 {
                o.draw += 3
            }
        }
        burn(z);
        // Pay deferred Rupture only after the source resolves. Its own hits read s.
        if id != BRAND || z.h == 0 {
            z.x[STR] += s.x[BLOOD]
        }
    }
    if let Some(r) = rule {
        if r.random != 0 {
            assert!(!g.razor);
            z.x[FORK] = SWORD;
            o.draw = 1;
            o.after = k;
            return o;
        }
    }
    if id == HAVOC || id == SWORD {
        if g.razor && id == SWORD {
            z.x[PRE_SWORD] = 1 + c.up
        }
        z.x[FORK] = id;
        o.draw = 1;
        o.after = k;
        fan(z);
        return o;
    }
    let hits = if id == FIEND {
        size(z.h)
    } else if id == THRASH {
        2
    } else if id == TEAR {
        s.x[INJURIES]
    } else if id == PACT && s.x[ASH] < 4 {
        0
    } else if id == FLAME {
        4 + c.up
    } else if id == WIND {
        s.x[E]
    } else if id == 50 && z.x[WOUNDED] == 2 {
        2 + c.up
    } else if id == 39 {
        3 + c.up
    } else if id == FIGHT {
        2
    } else {
        op.hits
    };
    let hits = if s.x[STEW] > 0 && has_strike(s, k) {
        assert!(matches!(id, 0 | 12 | 13));
        2 * hits
    } else {
        hits
    };
    if id == FIEND {
        if z.x[ASH] != 0 {
            z.x[ASH] += size(z.h);
        }
        z.h = 0
    }
    if c.hit > 0 {
        let mut raw = (if id == SLAM {
            s.x[D]
        } else if id == MIND {
            size(s.b)
        } else {
            op.base
        }) as u16
            + s.x[STR] as u16
            + s.x[VIGOR] as u16;
        if id != PACT || hits != 0 {
            z.x[VIGOR] = 0;
        }
        if s.x[DUMMY] > 0 && has_strike(s, k) {
            raw += 3
        }
        if s.x[CANNON] > 0 && c.up > 0 {
            raw += 3
        }
        if id == 13 {
            raw += (2 + c.up as u16) * g.strikes as u16
        }
        if id == 48 {
            raw += (3 + c.up as u16) * (s.x[ASH] - 1) as u16
        }
        if id == 38 {
            raw += (2 + c.up as u16) * s.x[loc(VUL, j)] as u16
        }
        if id == 17 || rule.is_some_and(|r| r.grow != 0) {
            raw += s.x[RAMP] as u16
        }
        let mul = if (g.enemy == 103 && s.x[PH] != 0) || (g.enemy == 110 && s.x[SLIME] != 0) {
            70
        } else if s.x[PW] != 0 {
            75
        } else {
            100
        };
        for target in 0..4 {
            if z.x[loc(HP, target)] == 0 || target != j && c.target != 2 {
                continue;
            }
            let vul = if s.x[loc(VUL, target)] != 0 { 3 } else { 2 };
            let hit = if vul == 3 && (s.x[PAPER_PHROG] > 0 || s.x[CRUEL] > 0) {
                (raw as u32 * mul as u32 * (6 + s.x[PAPER_PHROG] + s.x[CRUEL]) as u32 / 400)
                    .min(255) as u8
            } else if g.enemy == 120 {
                let boost = 10 + s.x[SLOW] as u32;
                (raw as u32 * mul as u32 * vul as u32 * boost / 2000).min(255) as u8
            } else if id == THRASH {
                ((raw as u32 * 100 + fold_units(s) as u32) * mul as u32 * vul as u32 / 20000)
                    .min(255) as u8
            } else {
                strike_points(raw, mul as u32, vul == 3)
            };
            for done in 0..hits {
                if z.x[loc(HP, target)] == 0 {
                    break;
                }
                event(Event::Hit);
                z.hit(target, hit);
                if g.enemy == PHROG && s.x[PH] < 2 && z.x[0] == 0 {
                    if id == WIND {
                        z.x[29] = (hits - done - 1) * u8::try_from(raw).unwrap()
                    }
                    if id == 23 {
                        z.x[30] = 1
                    }
                }
                if g.enemy == 105 && spines(s.x[PH], target) {
                    if z.x[D] < 2 {
                        impact(z)
                    }
                    o.cost += 2u8.saturating_sub(z.x[D]);
                    z.x[D] = z.x[D].saturating_sub(2);
                }
            }
            if id == FISTS {
                z.x[D] += hit
            }
            if z.x[loc(HP, target)] > 0 {
                if id == MANGLE {
                    if z.x[GATE] > 0 && matches!(g.enemy, 0 | 18) {
                        z.x[GATE] -= 1
                    } else {
                        z.x[DRAIN + target] += 10 + 5 * c.up
                    }
                }
                if id == 45 {
                    if z.x[GATE] > 0 && matches!(g.enemy, 0 | 18) {
                        z.x[GATE] -= 1
                    } else {
                        z.x[loc(WEAK, target)] += 1 + c.up
                    }
                }
                if id == 24 {
                    if z.x[GATE] > 0 && matches!(g.enemy, 0 | 18) {
                        z.x[GATE] -= 1
                    } else {
                        z.x[loc(WEAK, target)] += 1 + c.up
                    }
                }
                let v = if id == 29 {
                    s.x[loc(VUL, target)]
                } else {
                    op.vulnerable
                };
                if v > 0 {
                    if z.x[GATE] > 0 && matches!(g.enemy, 0 | 18) {
                        z.x[GATE] -= 1
                    } else {
                        z.x[loc(VUL, target)] += v;
                        o.draw += s.x[VICIOUS]
                    }
                }
            }
        }
    }
    if g.enemy == GARDEN && c.hit > 0 {
        skittish(s, z)
    }
    if after_thorns {
        z.x[D] += z.x[RAGE]
    }
    if g.enemy == PHROG && s.x[PH] < 2 && s.x[0] > 0 && z.x[0] == 0 {
        z.x[FORK] = BROOD
    }
    if g.enemy == 113 && s.x[0] > 0 && z.x[0] == 0 {
        z.x[FORK] = SURPRISE
    }
    collapse(g, z);
    for j in 0..3 {
        if s.x[j] > 0 && z.x[j] == 0 {
            dispatch(z, Signal::Died(g.enemy));
        }
    }
    if z.won() {
        return o;
    }
    if s.x[HORN] > 0 && c.hit > 0 && s.x[loc(HP, j)] > 0 && z.x[loc(HP, j)] == 0 {
        assert_eq!(c.target, 1);
        assert_eq!(s.x[NO_DRAW], 0);
        z.x[E] += 1;
        fan(z);
        z.x[FORK] = ON_KILL;
        o.after = k;
        o.draw = 1;
        return o;
    }
    let mut exhaust = false;
    match id {
        250 => {
            let r = rule.unwrap();
            if r.add > 0 {
                z.x[r.lane] += r.add;
                return o;
            }
            if r.grow > 0 {
                z.x[RAMP] += r.grow
            }
        }
        0 | 1 | 2 | 4 | 5 | 11 | 12 | 13 | 15 | 23 | 24 | 27 | 30 | 31 | 35 | 38 | 39 | 50 => (),
        SLAM | FLAME | HOWL | MANGLE | PACT | TEAR => (),
        BLADE => {
            z.x[FORK] = DIRECT_FORK;
            exhaust = true;
        }
        FIEND => exhaust = true,
        THRASH | PILLAGE => {
            z.x[FORK] = if id == THRASH {
                THRASH_FORK
            } else {
                PILLAGE_FORK
            };
            o.after = k;
            o.draw = 1;
            fan(z);
            return o;
        }
        FEEL_NO_PAIN => {
            z.x[PAIN] += 3 + c.up;
            return o;
        }
        WALL | ROCK => (),
        COLOSSUS => z.x[GIANT] += 1,
        ONE_TWO => z.x[TWICE] += 1 + c.up,
        PRIMAL => boulders(g, z),
        CASCADE => {
            let n = s.x[E] + c.up;
            if n > 0 {
                assert!(n <= 4);
                z.x[ORDER_N] = n;
                z.x[FORK] = CASCADE;
                o.draw = 1;
                o.after = k;
                return o;
            }
        }
        ARMAMENTS => forge(g, z, k, c.up > 0),
        DRUM => o.draw = 2,
        STONE_ARMOR => {
            z.x[PLATE] += 4 + 2 * c.up;
            return o;
        }
        DEMON_FORM => {
            z.x[FORM] += 3 + c.up;
            return o;
        }
        PYRE => {
            z.x[BONUS_ENERGY] += 1 + c.up;
            return o;
        }
        CRUELTY => {
            z.x[CRUEL] += 1 + c.up;
            return o;
        }
        RUPTURE => {
            z.x[BLOOD] += 1 + c.up;
            return o;
        }
        ENTRY => exhaust = true,
        FINESSE | FLASH => o.draw = 1,
        IMPATIENT => {
            if !(0..g.n).any(|j| count(z.h, j) > 0 && g.cards[j].hit > 0) {
                o.draw = 2 + c.up
            }
        }
        MASTER => {
            exhaust = true;
            o.draw = 3 + c.up
        }
        MIND | LAST_GUARD | LAST_STRIKE | FISTS => (),
        PRODUCE => {
            exhaust = true;
            z.x[E] += 2 + c.up
        }
        PROLONG => {
            z.x[BANK] += z.x[D];
            exhaust = c.up == 0
        }
        PROWESS => {
            z.x[STR] += 1 + c.up;
            z.x[DEX] += 1 + c.up;
            return o;
        }
        SCRAWL => {
            exhaust = true;
            o.draw = 10 - size(z.h)
        }
        SHOCK => {
            exhaust = true;
            shockwave(g, z, 3 + 2 * c.up)
        }
        ETERNAL => {
            z.x[PLATE] += 9 + 3 * c.up;
            return o;
        }
        PERSIST => {
            z.x[HOLD_BLOCK] = 1;
            return o;
        }
        DOUBLE_GUARD => {
            z.x[DOUBLE_FIRST] = 1;
            return o;
        }
        RETALIATE => {
            z.x[BLOCK_HIT] += 6 + 2 * c.up;
            return o;
        }
        FASTEN => {
            z.x[FAST] += 4 + 2 * c.up;
            return o;
        }
        OFFER => {
            o.draw = 3 + 2 * c.up;
            z.x[E] += 2;
            exhaust = true
        }
        DOMINATE => {
            if matches!(g.enemy, 0 | 18) && z.x[GATE] > 0 {
                z.x[GATE] -= 1
            } else {
                z.x[loc(VUL, j)] += 1 + c.up
            }
            z.x[STR] += z.x[loc(VUL, j)];
            exhaust = true
        }
        RITUAL_CARD => {
            if z.x[USED] != 0 {
                z.x[E] += 3 + c.up
            }
            exhaust = true
        }
        SECOND_WIND => sweep(g, z, c),
        FLAME_BARRIER => z.x[HEAT] += 4 + 2 * c.up,
        TRUE_GRIT if c.up == 0 && z.h != 0 => {
            z.x[FORK] = TRUE_GRIT;
            o.after = k;
            o.draw = 1;
            return o;
        }
        BURNING_PACT | BRAND | TRUE_GRIT => {
            if z.h != 0 {
                z.x[CHOICE] = CHOOSE_FUEL;
                z.x[WAIT] = k as u8 + 1;
                if size(z.h) == 1 {
                    let j = z.h.trailing_zeros() as usize / 8;
                    consume_fuel(g, &mut o, j);
                    return o;
                }
            } else if id == BURNING_PACT {
                o.draw = 2 + c.up
            } else if id == BRAND {
                z.x[STR] += 1 + c.up
            }
        }
        HUNGER => {
            z.x[VICIOUS] += 1 + c.up;
            return o;
        }
        WIND | SPIRAL | CLASH | EPIC | DAGGER | GHOST_STRIKE | GHOST_DEFEND => (),
        GHOST_ANGER => add(&mut z.r, k),
        SCULPT => sculpt(g, z, k),
        FIGHT => {
            z.x[STR] += 3 + c.up;
            if z.x[loc(HP, j)] > 0 {
                z.x[FOE_STR + j] += 1
            }
        }
        PLAN_CARD => discount_hand(g, z),
        SHAWL => {
            z.x[MANTLE] += 7 + 3 * c.up;
            z.x[CONSEQUENCE] += 1;
            return o;
        }
        44 => {
            z.x[WAIT] = k as u8 + 1;
            z.x[CHOICE] = THROW;
            if z.x[NO_DRAW] != 0 {
                after_throw(z)
            } else {
                o.draw = 1
            }
            return o;
        }
        45 => dark(z),
        41 => {
            exhaust = true;
            if matches!(g.enemy, 0 | 18) && z.x[GATE] > 0 {
                z.x[GATE] -= 1
            } else {
                z.x[loc(VUL, j)] += 3 + c.up
            }
        }
        CINDER => {
            if z.h != 0 {
                z.x[FORK] = id;
                o.draw = 1;
                o.after = k;
                fan(z);
                return o;
            }
        }
        26 => {
            z.x[STR] += 3 + c.up;
            z.x[SETUP] += 3 + c.up
        }
        28 => z.x[RAGE] += 3 + 2 * c.up,
        29 => exhaust = true,
        32 => {
            if matches!(g.enemy, 0 | 18) && z.x[GATE] > 0 {
                z.x[GATE] -= 1
            } else {
                z.x[loc(VUL, j)] += 1 + c.up
            }
        }
        34 => summon(z, k, c),
        6 | 7 => o.draw = op.draw,
        25 => {
            o.draw = 1;
            exhaust = true
        }
        8 => {
            z.x[STR] += 2 + c.up;
            return o;
        }
        9 => exhaust = true,
        10 => {
            o.cost = 3;
            z.x[E] += 2 + c.up;
            burn(z);
            z.x[STR] += z.x[BLOOD]
        }
        37 => {
            z.x[INFERNO] += 6 + 3 * c.up;
            z.x[BURN] += 1;
            return o;
        }
        14 => add(&mut z.r, original),
        16 | 46 => z.x[KEEP] += 1,
        47 => z.x[NEXT_FREE] += 1,
        48 => (),
        49 => {
            z.x[STAMPEDE] = 1;
            return o;
        }
        17 => z.x[RAMP] += 5 + 5 * c.up,
        18 => {
            if z.x[NO_DRAW] == 0 {
                o.draw = 3 + c.up
            }
            z.x[NO_DRAW] += 1
        }
        19 => {
            if z.r != 0 {
                if size(z.r) == 1 {
                    let k = z.r.trailing_zeros() / 8;
                    z.b += z.r;
                    z.r = 0;
                    push_top(z, k as usize);
                } else {
                    z.x[CHOICE] = 9;
                    z.x[WAIT] = k as u8 + 1;
                    z.x[D] -= z.x[RAGE]
                }
            }
        }
        20 => {
            exhaust = true;
            if z.r != 0 {
                z.x[CHOICE] = 2 + c.up;
                z.x[D] -= z.x[RAGE]
            }
        }
        _ => unreachable!(),
    }
    // Unique Sown Bash, no repeat or auto-play modifiers in this contract.
    if id == 2 && s.x[159] != 0 {
        z.x[E] += s.x[159];
        z.x[159] = 0
    }
    if z.x[CHOICE] == 0 {
        fan(z)
    }
    if id != 18 && z.x[NO_DRAW] != 0 {
        o.draw = 0
    }
    if exhaust {
        z.x[USED] = 1;
        z.x[D] += z.x[PAIN];
        let bonus = exhaust_draw(z);
        if z.x[NO_DRAW] == 0 {
            o.draw += bonus
        }
    } else if o.draw > 0 || z.x[CHOICE] != 0 {
        o.after = k
    } else {
        add(&mut z.r, k)
    }
    o
}
