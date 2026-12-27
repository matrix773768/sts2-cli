use crate::*;
// Action 0 ends the turn. 1+4*k+j selects a type (k), then a target (j).
// 65..80 select from discard, 81 closes an optional selection, 82 uses the ampoule.
pub fn legal(g: &Game, s: State, buf: &mut [u8; 96]) -> usize {
    let mut n = 0;
    if s.x[CHOICE] == OFFER_CHOICE {
        buf[..4].copy_from_slice(&[98, 99, 100, 101]);
        return 4;
    }
    if s.x[REFLECTED] > 0 || s.x[ROLL_PENDING] != 0 {
        buf[0] = 0;
        return 1;
    }
    if s.x[STAMPEDE] == 2 && s.x[CHOICE] == 0 {
        buf[0] = 0;
        return 1;
    }
    if s.x[CHOICE] == SEEK_OFFER {
        for j in 0..g.n {
            if s.x[SEEK_SLOTS..SEEK_SLOTS + 3].contains(&(j as u8 + 1)) {
                buf[n] = 65 + j as u8;
                n += 1
            }
        }
        assert!(n > 0);
        return n;
    }
    if s.x[CHOICE] == INSANITY {
        for j in 0..g.n {
            if touchable(g, &s, j) {
                buf[n] = 65 + j as u8;
                n += 1
            }
        }
        return n;
    }
    if s.x[CHOICE] == UPGRADE_CHOICE {
        for j in 0..g.n {
            if count(s.h, j) > 0 && upgrade_target(g, j).is_some() {
                buf[n] = 65 + j as u8;
                n += 1
            }
        }
        assert!(n > 0);
        return n;
    }
    if s.x[CHOICE] == SELECT_GHOST {
        for j in 0..g.n {
            if count(s.h, j) > 0 && !ghosted(g.cards[j], s, j) {
                buf[n] = 65 + j as u8;
                n += 1
            }
        }
        return n;
    }
    if s.x[CHOICE] != 0 {
        let items = if matches!(
            s.x[CHOICE],
            ASH_CHOICE | THROW | PUT_HAND | CHOOSE_FUEL | REDRAW
        ) {
            s.h
        } else if matches!(s.x[CHOICE], CLEANSE | FORESEE) {
            s.b
        } else {
            s.r
        };
        for j in 0..g.n {
            if count(items, j) != 0 {
                buf[n] = 65 + j as u8;
                n += 1
            }
        }
        if !matches!(
            s.x[CHOICE],
            9 | MEMORY_CHOICE | CLEANSE | THROW | PUT_HAND | FORESEE | CHOOSE_FUEL
        ) {
            buf[n] = 81;
            n += 1
        }
        return n;
    }
    for k in 0..g.n {
        let c = printed(g, s, k);
        if unplayable(c) || locked(g, s, c) {
            continue;
        }
        let free = s.x[CHEAP] == k as u8 + 1;
        if free && grant_cost(s, c) <= s.x[E] {
            if c.target != 1 {
                buf[n] = 88;
                n += 1
            } else {
                for j in 0..5 {
                    if s.x[loc(HP, j)] > 0 {
                        buf[n] = if j == 4 {
                            120
                        } else if j == 3 {
                            93
                        } else {
                            88 + j as u8
                        };
                        n += 1
                    }
                }
            }
        }
        if count(s.h, k) <= u8::from(free) || price(c, s, k) > s.x[E] {
            continue;
        }
        let a = 1 + 4 * k as u8;
        if c.target != 1 {
            buf[n] = a;
            n += 1
        } else {
            for j in 0..5 {
                if s.x[loc(HP, j)] > 0 {
                    buf[n] = if j == 4 { 102 + k as u8 } else { a + j as u8 };
                    n += 1
                }
            }
        }
    }
    n = drink_menu(s, buf, n);
    buf[n] = 0;
    n + 1
}
pub fn auditor_menu(g: &Game, s: State, v: &mut [u8; 96]) -> usize {
    if s.x[REFLECTED] > 0 || s.x[ROLL_PENDING] != 0 {
        v[0] = 0;
        return 1;
    }
    let mut n = 0;
    if s.x[CHOICE] == OFFER_CHOICE {
        for i in (0..=3).rev() {
            v[n] = 98 + i;
            n += 1;
        }
        return n;
    }
    if s.x[EXTRA_HP] > 0 && s.x[CHOICE] == 0 && s.x[STAMPEDE] != 2 {
        for k in 0..g.n {
            let c = printed(g, s, k);
            let free = s.x[CHEAP] == k as u8 + 1;
            if c.target != 1 || locked(g, s, c) || unplayable(c) {
                continue;
            }
            if free && grant_cost(s, c) <= s.x[E] {
                v[n] = 120;
                n += 1
            }
            if count(s.h, k) > u8::from(free) && price(c, s, k) <= s.x[E] {
                v[n] = 102 + k as u8;
                n += 1
            }
        }
        for (i, code) in [(POT, 118), (SECOND_POTION, 119)] {
            if matches!(s.x[i], 2 | 25 | 26 | 37 | 39 | 48) {
                v[n] = code;
                n += 1
            }
        }
    }
    for a in (0u8..=97).rev() {
        if s.x[STAMPEDE] == 2 && s.x[CHOICE] == 0 && a != 0 {
            continue;
        }
        let enabled = match a {
            0 => s.x[CHOICE] == 0,
            81 => !matches!(
                s.x[CHOICE],
                0 | 9 | 10 | 12 | 13 | 14 | 15 | 16 | 17 | INSANITY | SEEK_OFFER | PUT_HAND
            ),
            82 | 83 => {
                s.x[CHOICE] == 0
                    && s.x[POT] != 0
                    && (a == 83 || !matches!(s.x[POT], 2 | 25 | 26 | 37 | 39 | 48 | FAIRY))
            }
            84..=86 => {
                s.x[CHOICE] == 0
                    && matches!(s.x[POT], 2 | 25 | 26 | 37 | 39 | 48)
                    && s.x[(a - 84) as usize] != 0
            }
            92 => {
                s.x[CHOICE] == 0 && matches!(s.x[POT], 2 | 25 | 26 | 37 | 39 | 48) && s.x[57] != 0
            }
            93 => {
                s.x[CHOICE] == 0
                    && s.x[CHEAP] != 0
                    && s.x[57] != 0
                    && grant_cost(s, g.cards[s.x[CHEAP] as usize - 1]) <= s.x[E]
                    && g.cards[s.x[CHEAP] as usize - 1].target == 1
            }
            87 | 91 => {
                s.x[CHOICE] == 0
                    && (pair(s.x[POT]).is_some()
                        || s.x[SECOND_POTION] != 0
                            && (a == 91
                                || !matches!(
                                    s.x[SECOND_POTION],
                                    2 | 25 | 26 | 37 | 39 | 48 | FAIRY
                                )))
            }
            94..=97 => {
                s.x[CHOICE] == 0
                    && matches!(s.x[SECOND_POTION], 2 | 25 | 26 | 37 | 39 | 48)
                    && s.x[loc(HP, (a - 94) as usize)] != 0
            }
            88..=90 => {
                s.x[CHOICE] == 0 && s.x[CHEAP] > 0 && {
                    let card = g.cards[s.x[CHEAP] as usize - 1];
                    grant_cost(s, card) <= s.x[E]
                        && !locked(g, s, card)
                        && (if card.target == 1 {
                            s.x[(a - 88) as usize] > 0
                        } else {
                            a == 88
                        })
                }
            }
            65..=80 if s.x[CHOICE] == SEEK_OFFER => (0..3).any(|i| s.x[SEEK_SLOTS + i] == a - 64),
            65..=80 if s.x[CHOICE] == INSANITY => touchable(g, &s, (a - 65) as usize),
            65..=80 if s.x[CHOICE] == 17 => {
                let j = (a - 65) as usize;
                count(s.h, j) != 0
                    && g.cards[j].up == 0
                    && g.cards[..g.n]
                        .iter()
                        .any(|c| c.kind == g.cards[j].kind && c.up != 0)
            }
            65..=80 if s.x[CHOICE] == 15 => {
                let j = (a - 65) as usize;
                count(s.h, j) != 0 && !ghosted(g.cards[j], s, j)
            }
            65..=80 => {
                s.x[CHOICE] != 0
                    && count(
                        if matches!(s.x[CHOICE], 11 | 13 | 16 | REDRAW | PUT_HAND) {
                            s.h
                        } else if matches!(s.x[CHOICE], 12 | 14) {
                            s.b
                        } else {
                            s.r
                        },
                        a as usize - 65,
                    ) > 0
            }
            _ => {
                let j = ((a - 1) % 4) as usize;
                let k = ((a - 1) / 4) as usize;
                let c = printed(g, s, k);
                s.x[CHOICE] == 0
                    && k < g.n
                    && !locked(g, s, c)
                    && !matches!(
                        c.kind,
                        3 | 33 | 36 | 53 | INFECTION | INJURY | SADNESS | VOID8
                    )
                    && s.x[E] >= price(c, s, k)
                    && count(s.h, k) > u8::from(s.x[CHEAP] == k as u8 + 1)
                    && if c.target != 1 {
                        j == 0
                    } else {
                        j < 4 && s.x[loc(HP, j)] > 0
                    }
            }
        };
        if enabled {
            v[n] = a;
            n += 1
        }
    }
    n
}
