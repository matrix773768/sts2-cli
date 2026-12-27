use crate::*;
pub fn play(g: &Game, s: State, act: u8) -> Move {
    if s.x[ROLL_PENDING] != 0 {
        assert_eq!(act, 0);
        let mut m = Move::new(s);
        m.state.x[FORK] = ROLL_GROUP;
        m.draw = 1;
        return m;
    }
    if act >= 102 {
        return fifth_play(g, s, act);
    }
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
        let mut o = if z.won() || defeated(&z.x) {
            Move::new(z)
        } else {
            end_turn(g, z)
        };
        o.cost += s.x[DEFER];
        return o;
    }
    if (1..=64).contains(&act) {
        let k = ((act - 1) / 4) as usize;
        if (s.x[STEW] != 0 && has_strike(s, k))
            || s.x[DUPLICATE] > 0
            || g.cards[k].kind == SPIRAL
            || s.x[TWICE] > 0 && g.cards[k].hit != 0
        {
            return repeat_card(g, s, act, k);
        }
    }
    let mut o = play_inner(g, s, act);
    if (1..=3).contains(&s.x[CHOICE]) && o.state.x[CHOICE] == 0 {
        o.state.x[USED] = 1;
        let extra = exhaust_draw(&mut o.state);
        if o.state.x[NO_DRAW] == 0 {
            o.draw += extra
        }
    }
    complete_event(g, s, act, &mut o);
    let slot = match act {
        1..=64 => Some((act as usize - 1) / 4),
        88..=90 | 93 => Some(s.x[CHEAP] as usize - 1),
        _ => None,
    };
    if let Some(k) = slot {
        if o.state.x[CHOICE] != 0
            && (s.x[GLYPH + k] >= 48
                || [
                    FIFTH,
                    NUNCHAKU,
                    SHURIKEN,
                    KUNAI,
                    KUSA,
                    SKILL_COUNT,
                    RING,
                    PIECE,
                    SPINNER,
                ]
                .iter()
                .any(|&j| s.x[j] != 0))
        {
            o.state.x[WAIT_RELIC] = k as u8 + 1;
        } else {
            apply_glyph(&mut o, k);
            finish_relics(&mut o.state, printed(g, s, k));
            on_fifth(g, &mut o.state)
        }
    } else if s.x[WAIT_RELIC] > 0 && o.state.x[CHOICE] == 0 {
        let k = core::mem::take(&mut o.state.x[WAIT_RELIC]) as usize - 1;
        apply_glyph(&mut o, k);
        finish_relics(&mut o.state, printed(g, s, k));
        on_fifth(g, &mut o.state)
    }
    if slot.is_some() || s.x[RESUME_SNAP] != 0 {
        if s.x[SNAP8..SNAP8 + 4] != [0; 4] {
            if o.state.x[CHOICE] != 0 {
                o.state.x[RESUME_SNAP] = 1
            } else if o.state.x[FORK] == 0 {
                o.state.x[RESUME_SNAP] = 0;
                tick_mark(g, &s, &mut o.state);
            }
        } else {
            o.state.x[RESUME_SNAP] = 0;
        }
    }
    if o.state.x[CHOICE] == 0 && !o.turn && !o.state.won() && o.state.x[NO_DRAW] == 0 {
        if let Some(k) = slot {
            if o.state.x[PIECE] != 0 && persistent(printed(g, s, k).kind) {
                o.draw += 1
            }
        }
        if o.state.x[SPINNER] != 0
            && s.h != 0
            && matches!(o.state.x[FORK], SWORD | CINDER | THRASH_FORK | PILLAGE_FORK)
        {
            o.state.x[EMPTY_AFTER] = 1;
        }
        if o.state.x[SPINNER] != 0
            && o.draw == 0
            && o.state.h == 0
            && (s.h != 0 || s.x[WAIT_RELIC] != 0)
        {
            o.draw = 1
        }
    }
    if s.x[RUINED] != 0 && o.state.x[STR] > s.x[STR] {
        o.state.x[STR] += o.state.x[STR] - s.x[STR];
        o.state.x[RUINED] = 0
    }
    if grip_dead(g, &o.state) {
        o.state.x[GRIP] = 0
    }
    if g.enemy == 113 {
        if s.x[0] > 0 && o.state.x[0] == 0 && matches!(o.state.x[FORK], CINDER | PILLAGE_FORK) {
            o.state.x[SPAWN_THEN] = o.state.x[FORK];
            o.state.x[FORK] = SURPRISE;
        }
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
    if o.state.x[KUSA_WAIT] != 0 {
        o.state.x[KUSA_WAIT] = 1 + o.draw;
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
    const LAMP: usize = 304;
    let mut m = apply_inner(g, s, act);
    if m.state.x[FORK] == SWORD && m.after < g.n {
        // The attack has begun. Later attack-count rewards do not change
        // the sampled damage or Pen Nib multiplier of this volley.
        m.state.x[AT_LAUNCH] = 1 + u8::from(s.x[NIB] == 10);
        m.state.x[LAUNCH_STR] = s.x[STR];
    }
    // Only card sources can capture. Artifact absorbs an application before
    // this test. A single capturing card can affect several powers and targets.
    if s.x[LAMP] != 0 && matches!(act,1..=64|88..=90|93) && s.x[CHOICE] == 0 {
        let y = &mut m.state.x;
        for j in 0..4 {
            if y[loc(HP, j)] == 0 {
                continue;
            }
            for i in [loc(VUL, j), loc(WEAK, j), drain_lane(j)] {
                if y[i] > s.x[i] {
                    y[i] += y[i] - s.x[i];
                    y[LAMP] = 0;
                }
            }
        }
    }
    m
}
fn apply_inner(g: &Game, s: State, act: u8) -> Move {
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
        finish_damage(g, s, &mut o.state);
        collapse(g, &mut o.state);
        return o;
    }
    if (65..82).contains(&act) {
        event(Event::ResumeChoice);
        if z.x[CHOICE] == REDRAW {
            replace_hand(&mut o, act);
            after_pick(&mut o.state);
            return o;
        }
        if z.x[CHOICE] == SEEK_OFFER {
            let j = act as usize - 65;
            let k = core::mem::take(&mut z.x[WAIT]) as usize - 1;
            z.x[SEEK_SLOTS..SEEK_SLOTS + 3].fill(0);
            extract(z, j);
            dispose(z, k);
            fan(z);
            return o;
        }
        if z.x[CHOICE] == INSANITY {
            change_price(g, z, act as usize - 65);
            after_pick(z);
            return o;
        }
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
        if matches!(z.x[CHOICE], THROW | PUT_HAND) {
            z.x[D] += z.x[RAGE];
            fan(z);
            take(&mut z.h, k);
            if z.x[CHOICE] == PUT_HAND {
                push_top(z, k);
                add(&mut z.b, k)
            } else {
                add(&mut z.r, k)
            }
            let held = z.x[WAIT] as usize - 1;
            dispose(z, held);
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
            let held = z.x[WAIT] as usize - 1;
            if z.x[AGAIN] != 0 {
                let times = core::mem::take(&mut z.x[AGAIN]);
                let a = core::mem::take(&mut z.x[REPEAT_ACT]);
                z.x[WAIT] = 0;
                fan(z);
                z.x[E] += price(g.cards[held], *z, held);
                add(&mut z.h, held);
                return copies(g, *z, a, held, times);
            }
            if z.x[PARENT] > 0 {
                let src = usize::from(z.x[PARENT] - 1);
                if src < TYPES && g.cards[src].kind == HAVOC {
                    z.x[PARENT] = 0;
                    z.x[USED] = 1;
                    let n = exhaust_draw(z);
                    if z.x[NO_DRAW] == 0 && n > 0 {
                        o.draw = n;
                        o.after = src
                    } else {
                        add(&mut z.r, src)
                    }
                } else {
                    dispose(z, held);
                    z.x[FORK] = REJOIN;
                    o.draw = 1;
                }
            } else {
                dispose(z, held)
            }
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
    let id = match c.kind {
        SALE | EXTRA_SALE => 0,
        ANGER_SALE => 14,
        _ => c.kind,
    };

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
    prepare_relics(z, c, s.x[E] - z.x[E]);
    expire_grant(z, k);
    if z.x[PLAY_NUMBER] > 0 {
        z.x[PLAY_NUMBER] = 5.min(z.x[PLAY_NUMBER] + 1)
    }
    let original = after_use(g, z, k);
    let mut k = hone(g, z, original);
    if c.hit > 0 {
        z.x[NEXT_FREE] = z.x[NEXT_FREE].saturating_sub(1)
    }
    let delayed = rule.is_some_and(|r| r.random != 0) || (id == VOLLEY && s.x[E] != 0);
    let brand_puzzle =
        id == BRAND && z.x[PUZZLE] != 0 && z.x[NO_DRAW] == 0 && z.x[BARRIER] == 0 && z.b | z.r != 0;
    if !delayed
        && !brand_puzzle
        && (z.h == 0 || !(matches!(id, BURNING_PACT | BRAND) || (id == TRUE_GRIT && c.up != 0)))
    {
        watch_card(z, c)
    }
    let after_thorns = !delayed && g.enemy == 105 && c.hit != 0 && id != 44;
    if after_thorns {
        z.x[D] -= z.x[RAGE]
    }
    if z.x[FROST] > 0 && (persistent(c.kind) || matches!(id, 8 | 37 | 49 | SHAWL)) {
        z.x[FROST] = 0;
        grant_block(z, 7, false, 1)
    }
    if z.x[RIPPLE] == 1 && c.hit != 0 {
        z.x[RIPPLE] = 2
    }
    if g.enemy == 120 {
        z.x[SLOW] += 1
    }
    if g.enemy == 114 && skill(c) && z.x[30] > 0 && z.x[SKILL_COUNT] == 0 {
        z.x[30] += 1;
        if z.x[30] == 11 {
            grant_block(z, 7, false, 1);
            z.x[30] = 1
        }
    }
    if g.enemy == 111 && s.x[PH] != 0 && skill(c) {
        z.x[GATE] = 1
    }
    // Activated note types, not the number of cards. WahCho and WahKi each carry two.
    z.x[MELODY] |= match id {
        WAH_CHO => 3,
        WAH_KI => 5,
        CHO_READY8 => 2,
        KI_WHIP8 => 4,
        WAH_HAMMER | WAH_BLAST8 | WAH_TOUCH8 | WAH_SWEEP8 => 1,
        _ => 0,
    };
    let shield = if id == SECOND_WIND {
        0
    } else if op.guard > 0 {
        op.guard
            + core::mem::take(&mut z.x[STRETCH8])
            + glyph(&s, k, 2)
            + s.x[DEX]
            + if matches!(id, 1 | 35) { s.x[FAST] } else { 0 }
    } else {
        0
    };
    let frail = (g.enemy == 18 && s.x[PH] == 2) || s.x[FRAIL] != 0;

    let times = if id == 15 && s.x[USED] > 0 {
        2
    } else if id == DOOR8 && s.x[DID_DOOM] != 0 {
        3
    } else {
        1
    };
    if id == WALL && z.x[BLOCK_HIT] > 0 { /* ordered after HP loss */
    } else if frail
        || armor(&z.x) + shield as u16 * times as u16 > 220
        || z.x[HOLD_BLOCK] != 0
        || z.x[ATTEMPT] != 0
        || z.x[BLOCK_HIT] != 0
    {
        grant_scaled(z, shield, true, times, frail);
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
    if id == 10 {
        o.cost += 3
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
        o.cost = self_cost(&mut z.x, o.cost);
        if o.cost > 0 {
            impact(z)
        }
        if defeated(&z.x) {
            return o;
        }
        if o.cost != 0 && z.x[PUZZLE] > 0 {
            z.x[PUZZLE] = 0;
            if z.x[NO_DRAW] == 0 {
                o.draw += 3
            }
        }
        if o.cost != 0 {
            burn(z);
        }
        // Pay deferred Rupture only after the source resolves. Its own hits read s.
        if o.cost != 0 && (id != BRAND || z.h == 0 && !brand_puzzle) {
            z.x[STR] += s.x[BLOOD]
        }
    }
    if id == WALL && z.x[BLOCK_HIT] > 0 {
        grant_scaled(z, shield, true, times, frail);
        if z.won() {
            return o;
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
    if id == VOLLEY {
        fan(z);
        if s.x[E] == 0 {
            add(&mut z.r, k);
            return o;
        }
        z.x[RANDOM_X] = s.x[E];
        z.x[FORK] = SWORD;
        o.draw = 1;
        o.after = k;
        return o;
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
    } else if matches!(id, THRASH | DAGGER_SPRAY | WAH_KI) {
        2
    } else if id == CELESTIAL {
        3 + c.up
    } else if id == WAH_BLAST8 {
        1 + u8::from(s.x[MELODY] & 6 != 0)
    } else if id == RHYTHM8 {
        1 + s.x[MELODY].count_ones() as u8
    } else if id == GUNK {
        3
    } else if id == TEAR {
        s.x[INJURIES]
    } else if id == PACT && s.x[ASH] < 4 {
        0
    } else if id == FLAME {
        4 + c.up
    } else if id == WIND {
        s.x[E] + s.x[CHEMICAL]
    } else if id == 50 && z.x[WOUNDED] == 2 {
        2 + c.up
    } else if id == 39 {
        3 + c.up
    } else if id == FIGHT {
        2
    } else {
        op.hits
    };
    if id == FIEND {
        if z.x[ASH] != 0 {
            z.x[ASH] += size(z.h);
        }
        z.h = 0
    }
    let no_shot = matches!(id, HOBBLE8..=RAIN8) && s.x[LODGED] != 0;
    if c.hit > 0 && !no_shot {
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
        if id == MARCH8 {
            raw += (4 + 2 * c.up as u16) * s.x[EXTRA_DRAWS].saturating_sub(1) as u16;
        }
        if id == 13 {
            raw += (2 + c.up as u16) * owned_strikes(g, &s)
        }
        if id == 48 {
            raw += (3 + c.up as u16) * (s.x[ASH] - 1) as u16
        }
        if id == 38 {
            raw += (2 + c.up as u16) * s.x[loc(VUL, j)] as u16
        }
        if id == 17 || rule.is_some_and(|r| r.grow != 0) {
            raw += growth(&s, k) as u16
        }
        raw += glyph(&s, k, 1) as u16;
        if s.x[GLYPH + k] > 0 {
            raw += s.x[LIGHTER] as u16
        }
        if s.x[TRIPLE_HIT] != 0 && (id != PACT || hits != 0) {
            raw *= 3;
            z.x[TRIPLE_HIT] -= 1
        }
        if s.x[NIB] == 10 {
            raw *= 2
        }
        let mul = if (g.enemy == 103 && s.x[PH] != 0) || (g.enemy == 110 && s.x[SLIME] != 0) {
            70
        } else if s.x[PW] != 0 {
            75
        } else {
            100
        };
        // A simultaneous pulse uses the same Shrink modifier for every
        // target. The next pulse observes the loss of its source.
        let mut shrink_pulses = hits;
        for target in 0..5 {
            if z.x[loc(HP, target)] == 0 || target != j && c.target != 2 {
                continue;
            }
            let vul = if s.x[loc(VUL, target)] != 0 { 3 } else { 2 };
            let score = |mul: u32| {
                if vul == 3
                    && (s.x[PAPER_PHROG] > 0
                        || s.x[CRUEL] > 0
                        || target < 4 && s.x[DEBIL_T + target] != 0)
                {
                    (raw as u32 * mul as u32 * vulnerability(&s, target) / 400).min(255) as u8
                } else if g.enemy == 120 {
                    let boost = 10 + s.x[SLOW] as u32;
                    (raw as u32 * mul as u32 * vul as u32 * boost / 2000).min(255) as u8
                } else if id == THRASH {
                    ((raw as u32 * 100 + fold_units(s) as u32) * mul as u32 * vul as u32 / 20000)
                        .min(255) as u8
                } else {
                    strike_points(raw, mul as u32, vul == 3)
                }
            };
            let hit = score(mul);
            let slipped = z.x[SLIP] & (1 << target) != 0;
            for done in 0..hits {
                if z.x[loc(HP, target)] == 0 {
                    break;
                }
                event(Event::Hit);
                let damage = if done >= shrink_pulses {
                    score(if s.x[PW] > 0 { 75 } else { 100 })
                } else {
                    hit
                };
                z.hit(target, damage);
                hit_counter(z, target);
                if matches!(id, HOBBLE8..=OMNI8) {
                    splash_and_stick(z, target, id, if slipped { damage.min(1) } else { damage });
                }
                if g.enemy == 110 && target == 0 && s.x[SLIME] != 0 && z.x[0] == 0 {
                    shrink_pulses = done + 1
                }
                if g.enemy == PHROG && s.x[PH] < 2 && z.x[0] == 0 {
                    if id == WIND {
                        z.x[29] = (hits - done - 1) * u8::try_from(raw).unwrap()
                    }
                    if id == 23 {
                        z.x[30] = 1
                    }
                }
                if g.enemy == 105 && spines(s.x[PH], target) {
                    let amount = 2u16.saturating_sub(armor(&z.x));
                    let left = armor(&z.x).saturating_sub(2);
                    set_guard(&mut z.x, left);
                    let paid = pay(&mut z.x, amount as u8);
                    if paid > 0 {
                        impact(z);
                        if z.x[PUZZLE] != 0 {
                            z.x[PUZZLE] = 0;
                            o.draw += 3
                        }
                        burn(z)
                    }
                    o.cost += paid;
                    if defeated(&z.x) {
                        return o;
                    }
                }
            }
            if id == FISTS {
                // Full damage includes block and overkill. The reward is
                // powered card block and observes both dexterity and Frail.
                let n = if slipped { hit.min(1) } else { hit } as u16 + s.x[DEX] as u16;
                grant_scaled(z, n.try_into().unwrap(), true, 1, frail)
            }
            if z.x[loc(HP, target)] > 0 {
                if id == MANGLE {
                    if z.x[GATE] > 0 && matches!(g.enemy, 0 | 18) {
                        z.x[GATE] -= 1
                    } else {
                        z.x[drain_lane(target)] += 10 + 5 * c.up
                    }
                }
                if id == 45 {
                    if z.x[GATE] > 0 && matches!(g.enemy, 0 | 18) {
                        z.x[GATE] -= 1
                    } else {
                        z.x[loc(WEAK, target)] += 1 + c.up
                    }
                }
                if id == 24
                    || id == SUCKER
                    || (id == EYES && intent_damage(g.enemy, s, target).1 > 0)
                {
                    if z.x[GATE] > 0 && matches!(g.enemy, 0 | 18) {
                        z.x[GATE] -= 1
                    } else {
                        z.x[loc(WEAK, target)] += 1 + c.up
                    }
                }
                let v = if id == BEAM_CELL || id == FEAR8 || id == WAH_TOUCH8 {
                    1 + c.up
                } else if id == 29 {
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
    on_fatal(c, g, z, j);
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
    let horn = if s.x[HORN] > 0 && c.hit > 0 {
        let fallen = (0..4)
            .filter(|&i| s.x[loc(HP, i)] > 0 && z.x[loc(HP, i)] == 0)
            .count() as u8;
        z.x[E] += fallen;
        if fallen > 0 && matches!(c.kind, CINDER | 19) && s.x[NO_DRAW] == 0 {
            fan(z);
            z.x[FORK] = ON_KILL;
            o.after = k;
            o.draw = 1;
            return o;
        }
        fallen
    } else {
        0
    };
    if install(z, c) {
        return o;
    }
    let mut exhaust = s.x[FORCED_EXHAUST] != 0;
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
            shockwave(g, z, 3 + 2 * c.up);
            for j in 0..5 {
                if z.x[loc(VUL, j)] > s.x[loc(VUL, j)] {
                    o.draw += s.x[VICIOUS]
                }
            }
        }
        ETERNAL => {
            z.x[PLATE] += 9 + 3 * c.up;
            return o;
        }
        FASTEN => {
            z.x[FAST] += 4 + 2 * c.up;
            return o;
        }
        OFFER => {
            o.draw += 3 + 2 * c.up;
            z.x[E] += 2;
            exhaust = true
        }
        DOMINATE => {
            if matches!(g.enemy, 0 | 18) && z.x[GATE] > 0 {
                z.x[GATE] -= 1
            } else {
                z.x[loc(VUL, j)] += 1 + c.up;
                o.draw += s.x[VICIOUS]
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
            if brand_puzzle {
                // A self-payment may replace an empty or singleton choice before the player sees it.
                z.x[CHOICE] = CHOOSE_FUEL;
                z.x[WAIT] = k as u8 + 1;
                return o;
            }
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
        SOLAR8 => {
            let (lo, carry) = z.x[STAR_LO].overflowing_add(1 + c.up);
            z.x[STAR_LO] = lo;
            z.x[STAR_HI] += u8::from(carry)
        }
        DOOR8 => (),
        PHOTON8 if z.won() => (),
        44 | PHOTON8 => {
            z.x[WAIT] = k as u8 + 1;
            z.x[CHOICE] = if id == PHOTON8 { PUT_HAND } else { THROW };
            if z.x[NO_DRAW] != 0 {
                after_throw(z)
            } else {
                o.draw = if id == PHOTON8 { 1 + c.up } else { 1 }
            }
            return o;
        }
        45 => dark(z),
        41 => {
            exhaust = true;
            if matches!(g.enemy, 0 | 18) && z.x[GATE] > 0 {
                z.x[GATE] -= 1
            } else {
                z.x[loc(VUL, j)] += 3 + c.up;
                o.draw += s.x[VICIOUS]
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
                z.x[loc(VUL, j)] += 1 + c.up;
                o.draw += s.x[VICIOUS]
            }
        }
        34 => summon(z, k, c),
        6 | 7 => o.draw += op.draw,
        25 => {
            o.draw = 1;
            exhaust = true
        }
        8 => {
            z.x[STR] += 2 + c.up;
            return o;
        }
        9 => exhaust = true,
        10 => z.x[E] += 2 + c.up,
        SPORE_MIND | FEED | SHIV | BACKSTAB | DEBRIS => exhaust = true,
        RESTLESS => {
            if z.h == 0 {
                z.x[E] += 2 + c.up;
                o.draw += 2 + c.up
            }
        }
        LEADING => insert_token(g, z, SHIV, 2, true),
        HEGEMONY => z.x[PENDING_ENERGY] += 2 + c.up,
        WAH_KI => {
            z.x[PENDING_ENERGY] += 1;
            z.x[DRAW_SOON] += 1
        }
        SWEEP => o.draw += 1,
        KNOW => {
            inflict(g, z, j, WEAK, 1);
            inflict(g, z, j, VUL, 1);
            exhaust = c.up == 0
        }
        GUNK => insert_token(g, z, 25, 1, false),
        COLLISION => insert_token(g, z, DEBRIS, 1, true),
        SEEKER => {
            if !z.won() && z.b != 0 {
                assert_eq!(z.x[TOP], 0);
                if size(z.b) == 1 {
                    z.h += z.b;
                    z.b = 0
                } else {
                    z.x[CHOICE] = SEEK_OFFER;
                    z.x[WAIT] = k as u8 + 1;
                    z.x[FORK] = SEEKER;
                    o.draw = 1;
                    return o;
                }
            }
        }
        MOMENTUM => z.x[PAID_ONCE] = 1,
        TURBO8 => {
            z.x[E] += 2 + c.up;
            insert_token(g, z, VOID8, 1, false)
        }
        FEEDING8 => {
            let n = 5 + 2 * c.up;
            z.x[STR] += n;
            z.x[FRENZY_WAIT] += n;
        }
        CHO_READY8 => z.x[ARROW_AIM] += 3 + 2 * c.up,
        DEFY8 => inflict(g, z, j, WEAK, 1),
        PUTREFY8 => {
            exhaust = true;
            inflict(g, z, j, WEAK, 2 + c.up);
            let x = z.x[loc(VUL, j)];
            inflict(g, z, j, VUL, 2 + c.up);
            if z.x[loc(VUL, j)] > x {
                o.draw += s.x[VICIOUS]
            }
        }
        WAH_TOUCH8 | BOW_SMACK8 | WAH_BLAST8 => (),
        KI_WHIP8 => z.x[PENDING_ENERGY] += 2 + c.up,
        STRANGLE8 => {
            if z.x[loc(HP, j)] > 0 {
                if matches!(g.enemy, 0 | 18) && z.x[GATE] > 0 {
                    z.x[GATE] -= 1
                } else {
                    z.x[SNAP8 + j] += 2 + c.up
                }
            }
        }
        MOURNING => {
            insert_token(g, z, SADNESS, 1, true);
            fan(z);
            o.draw += horn;
            return o;
        }
        SORROW => insert_token(g, z, SADNESS, 2, true),
        VITRIOL => {
            inflict(g, z, j, WEAK, 2 + c.up);
            insert_token(g, z, SADNESS, 1, true);
        }
        FTL => {
            if s.x[PLAY_NUMBER] <= 3 + c.up {
                o.draw += 1
            }
        }
        GREED | DEFILE | REAP | SUCKER | SLICE8 | FEAR8 | CELESTIAL | WAH_CHO | WAH_HAMMER => (),
        NOT_YET => {
            restore(&mut z.x, 10 + 3 * c.up);
            exhaust = true
        }
        HATCHET => z.x[RETURNING] = k as u8 + 1,
        TIME_BOMB => {
            z.x[BOMB_TURNS] += 1;
            z.x[BOMB_DAMAGE] = 40 + c.up * 10;
        }
        OUTMANEUVER => z.x[PENDING_ENERGY] += 2 + c.up,
        ENTRENCH => {
            let n = armor(&z.x);
            if n > 0 {
                grant_block(z, 1, false, 1);
                set_guard(&mut z.x, n * 2)
            }
        }
        EYES | BEAM_CELL | REBOUND | DAGGER_SPRAY => (),
        // Recall requires a lodged arrow. Growth requires Sadness. Both
        // dependencies are disproved by the initial support check in this domain.
        RECALL8 | GROWTH8 | WAH_SWEEP8 | RHYTHM8 | MARCH8 => (),
        GLITTER8 => {
            let value = 5 + 2 * c.up + s.x[DEX];
            z.x[BANK] += if frail { value * 3 / 4 } else { value }
        }
        HOBBLE8 => {
            if !no_shot {
                inflict(g, z, j, WEAK, c.up + 1);
                inflict(g, z, j, VUL, c.up + 1)
            }
        }
        BLOSSOM8 | HEAVY8 | RAIN8 | OMNI8 => (),
        SNAKEBITE8 => afflict(g, z, j, POISON_T, 7 + 3 * c.up),
        VENOM8 => afflict(g, z, j, POISON_T, 3 + c.up),
        BLIGHT8 => {
            let lost = s.x[loc(HP, j)].saturating_sub(z.x[loc(HP, j)]);
            let blocked = s.x[loc(SHIELD, j)].saturating_sub(z.x[loc(SHIELD, j)]);
            afflict(g, z, j, DOOM_T, lost.saturating_add(blocked))
        }
        DEBILITATE8 => afflict(g, z, j, DEBIL_T, 2 + c.up),
        ROD_CARD => z.x[ROD_LEFT] += 2,
        CHILL_CARD => {
            let n = (0..4).filter(|&j| z.x[loc(HP, j)] != 0).count() as u8;
            frost(z, n);
            exhaust = c.up == 0
        }
        COLD_CARD => frost(z, 1),
        COOL_CARD => {
            frost(z, 1);
            o.draw += 1 + c.up
        }
        BALL_CARD => channel_lightning(z),
        COMPILE_CARD => o.draw += u8::from(z.x[ORB] != 0),
        COIL_CARD => {
            if z.x[ORB] == LIGHTNING && z.x[loc(HP, j)] != 0 {
                let prior = *z;
                for _ in 0..=c.up {
                    z.hit(j, 3)
                }
                finish_damage(g, prior, z)
            }
        }
        37 => {
            z.x[INFERNO] += 6 + 3 * c.up;
            z.x[BURN] += 1;
            return o;
        }
        14 => add(
            &mut z.r,
            if c.kind == ANGER_SALE {
                if cheap {
                    s.x[CHEAP] as usize - 1
                } else {
                    ((act - 1) / 4) as usize
                }
            } else {
                original
            },
        ),
        16 | 46 => z.x[KEEP] += 1,
        47 => z.x[NEXT_FREE] += 1,
        48 => (),
        49 => {
            if z.x[STAMPEDE] != 0 {
                z.x[EXTRA_STAMP] += 1
            }
            z.x[STAMPEDE] = 1;
            return o;
        }
        17 => k = advance_instance(g, z, k, c.up),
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
    // Unique Sown Bash consumes its charge during either a voluntary or a forced play.
    if id == 2 && s.x[159] != 0 {
        z.x[E] += s.x[159];
        z.x[159] = 0
    }
    if z.x[CHOICE] == 0 {
        fan(z)
    }
    o.draw += horn;
    if id != 18 && z.x[NO_DRAW] != 0 {
        o.draw = 0
    }
    if !exhaust {
        reserve_top(z);
        if id == REBOUND {
            z.x[REDIRECT] += 1
        }
    }
    if exhaust && matches!(id, 19 | 20) && z.x[CHOICE] != 0 {
        // The source remains in play until the final recall or skip.
    } else if exhaust {
        z.x[USED] = 1;
        let bonus = exhaust_draw(z);
        if z.x[STICKS] != 0 && skill(c) {
            z.x[STICKS] = 0;
            if size(z.h) < 10 {
                add(&mut z.h, k)
            } else {
                add(&mut z.r, k)
            }
        }
        if z.x[NO_DRAW] == 0 {
            o.draw += bonus
        }
    } else if o.draw > 0 || z.x[CHOICE] != 0 {
        o.after = k
    } else {
        dispose(z, k)
    }
    o
}
