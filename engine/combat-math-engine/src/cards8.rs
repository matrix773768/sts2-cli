//! Reusable extra card effects. Interaction gates live in the public adapter.
use crate::*;
pub const SPORE_MIND: u8 = 133;
pub const AUTOMATION: u8 = 134;
pub const PANACHE: u8 = 135;
pub const REBOUND: u8 = 136;
pub const FEED: u8 = 137;
pub const NOT_YET: u8 = 138;
pub const OUTMANEUVER: u8 = 139;
pub const DAGGER_SPRAY: u8 = 140;
pub const BEAM_CELL: u8 = 141;
pub const EYES: u8 = 142;
pub const ENTRENCH: u8 = 143;
pub const VOLLEY: u8 = 144;
pub const HATCHET: u8 = 145;
pub const TIME_BOMB: u8 = 146;
pub const GREED: u8 = 147;
pub const RESTLESS: u8 = 148;
pub const DEFILE: u8 = 149;
pub const REAP: u8 = 150;
pub const LEADING: u8 = 151;
pub const SUCKER: u8 = 152;
pub const SLICE8: u8 = 153;
pub const FEAR8: u8 = 154;
pub const BACKSTAB: u8 = 155;
pub const HEGEMONY: u8 = 156;
pub const CELESTIAL: u8 = 157;
pub const WAH_CHO: u8 = 158;
pub const WAH_HAMMER: u8 = 159;
pub const WAH_KI: u8 = 160;
pub const SWEEP: u8 = 161;
pub const KNOW: u8 = 162;
pub const GUNK: u8 = 163;
pub const COLLISION: u8 = 164;
pub const MOURNING: u8 = 165;
pub const SORROW: u8 = 166;
pub const VITRIOL: u8 = 167;
pub const FTL: u8 = 168;
pub const SERRATED: u8 = 169;
pub const SHIV: u8 = 170;
pub const DEBRIS: u8 = 171;
pub const SADNESS: u8 = 172;
pub const SEEKER: u8 = 173;
pub const MOMENTUM: u8 = 174;
pub const TURBO8: u8 = 175;
pub const VOID8: u8 = 176;
pub const STRANGLE8: u8 = 177;
pub const FEEDING8: u8 = 178;
pub const CHO_READY8: u8 = 179;
pub const DEFY8: u8 = 180;
pub const PUTREFY8: u8 = 181;
pub const WAH_TOUCH8: u8 = 182;
pub const KI_WHIP8: u8 = 183;
pub const BOW_SMACK8: u8 = 184;
pub const WAH_BLAST8: u8 = 185;
pub const RICOCHET8: u8 = 186;
pub const RECALL8: u8 = 194;
pub const GROWTH8: u8 = 195;
pub const WAH_SWEEP8: u8 = 196;
pub const RHYTHM8: u8 = 197;
pub const GLITTER8: u8 = 198;
pub const MARCH8: u8 = 199;
pub const EXTRA_DRAWS: usize = 355;
pub const FRENZY_WAIT: usize = 343;
pub const ARROW_AIM: usize = 344;
pub const MELODY: usize = 345;
pub const SNAP8: usize = 311; // Four enemy lanes
pub const VOID_SLOT: usize = 315;
pub const PAID_ONCE: usize = 316;
pub const RESUME_SNAP: usize = 317;
pub(crate) fn tick_mark(g: &Game, old: &State, state: &mut State) {
    let before = *state;
    for j in 0..4 {
        if old.x[SNAP8 + j] > 0 && state.x[loc(HP, j)] > 0 {
            let shield = core::mem::take(&mut state.x[loc(SHIELD, j)]);
            state.hit(j, old.x[SNAP8 + j]);
            if state.x[loc(HP, j)] != 0 {
                state.x[loc(SHIELD, j)] = shield
            }
        }
    }
    finish_damage(g, before, state);
}
pub(crate) fn void_payment(s: &mut State, drawn: Bag) {
    if s.x[VOID_SLOT] != 0 {
        s.x[E] = s.x[E].saturating_sub(count(drawn, s.x[VOID_SLOT] as usize - 1))
    }
}
pub const SEEK_OFFER: u8 = 21;
pub const SEEK_SLOTS: usize = 308;
pub const DRAW_SOON: usize = 305;
pub const BARBS: usize = 306;
pub const PLAY_NUMBER: usize = 307;
pub(crate) fn insert_token(g: &Game, s: &mut State, kind: u8, n: u8, hand: bool) {
    let k = g.cards[..g.n]
        .iter()
        .position(|c| c.kind == kind)
        .expect("declared token");
    for _ in 0..n {
        if hand && size(s.h) < 10 {
            add(&mut s.h, k)
        } else {
            add(&mut s.r, k)
        }
    }
}
pub(crate) fn inflict(g: &Game, z: &mut State, j: usize, lane: usize, n: u8) {
    if z.x[loc(HP, j)] == 0 {
        return;
    }
    if matches!(g.enemy, 0 | 18) && z.x[GATE] > 0 {
        z.x[GATE] -= 1
    } else {
        z.x[loc(lane, j)] += n
    }
}
pub const LIZARD: usize = 293;
pub const RETURNING: usize = 294;
pub const BOMB_TURNS: usize = 295;
pub const BOMB_DAMAGE: usize = 296;
pub const SHRINK8: usize = 297; // 4 ordinary monster lanes
pub const SHACKLED: usize = 301;
pub const BOMB_TWO: usize = 302;
pub const BOMB_ONE: usize = 303;
pub(crate) fn return_hatchet(t: &mut State) {
    let slot = core::mem::take(&mut t.x[RETURNING]);
    if slot == 0 {
        return;
    }
    let k = usize::from(slot - 1);
    if count(t.h, k) != 0 || size(t.h) == 10 {
        return;
    }
    if count(t.b, k) != 0 {
        take(&mut t.b, k);
        // Preserve the relative order of all other public top cards.
        let mut known = vec![];
        while t.x[TOP] != 0 {
            let j = t.x[TOP];
            pop_top(t);
            if j != slot {
                known.push(j)
            }
        }
        for j in known.into_iter().rev() {
            push_top(t, usize::from(j - 1))
        }
    } else if count(t.r, k) != 0 {
        take(&mut t.r, k)
    } else if t.x[ASH] != 0 {
        t.x[ASH] -= 1
    }
    add(&mut t.h, k)
}
pub const DRAW_CYCLE: usize = 212;
pub const DRAW_METER: usize = 213;
pub const FIFTH: usize = 214;
pub const FIFTH_LEFT: usize = 215;
pub const REDIRECT: usize = 216;
pub const HOLD_TOP: usize = 217;
pub const PENDING_ENERGY: usize = 218;
pub const RANDOM_X: usize = 219;
pub(crate) fn on_draw(z: &mut State, n: u8) {
    if z.x[DRAW_CYCLE] > 0 {
        let t = z.x[DRAW_METER] + n;
        z.x[E] += z.x[DRAW_CYCLE] * (t / 10);
        z.x[DRAW_METER] = t % 10
    }
}
pub(crate) fn on_fifth(g: &Game, z: &mut State) {
    if z.x[FIFTH] == 0 {
        return;
    }
    z.x[FIFTH_LEFT] -= 1;
    if z.x[FIFTH_LEFT] == 0 {
        z.x[FIFTH_LEFT] = 5;
        let prior = *z;
        for j in 0..5 {
            z.hit(j, z.x[FIFTH])
        }
        finish_damage(g, prior, z)
    }
}
pub(crate) fn reserve_top(s: &mut State) {
    if s.x[REDIRECT] == 0 {
        return;
    }
    s.x[REDIRECT] -= 1;
    s.x[HOLD_TOP] = 1
}
pub(crate) fn dispose(s: &mut State, k: usize) {
    if s.x[HOLD_TOP] != 0 {
        s.x[HOLD_TOP] = 0;
        add(&mut s.b, k);
        push_top(s, k);
    } else {
        add(&mut s.r, k)
    }
}
pub(crate) fn on_fatal(c: Card, g: &Game, s: &mut State, j: usize) {
    if c.kind == FEED && s.x[loc(HP, j)] == 0 && !(j == 1 && matches!(g.enemy, 111 | 118)) {
        let n = 3 + c.up;
        assert!(s.x[MAX_LIFE] > 0);
        s.x[MAX_LIFE] += n;
        restore(&mut s.x, n)
    }
}
