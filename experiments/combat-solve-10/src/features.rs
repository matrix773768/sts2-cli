const NX: usize = 22;
const NH: usize = 32;
#[derive(Default)]
pub(super) struct Net {
    w: Vec<f64>,
}
impl Net {
    pub(super) fn load(x: &mut Tokens) -> Self {
        let w = (0..(NX + 2) * NH + 1).map(|_| num(x)).collect();
        Self { w }
    }
    fn estimate(&self, v: &[i32; NX]) -> i64 {
        let mut y = self.w[(NX + 2) * NH];
        for j in 0..NH {
            let mut t = self.w[NX * NH + j];
            for k in 0..NX {
                t += self.w[j * NX + k] * v[k] as f64;
            }
            y += t.max(0.) * self.w[(NX + 1) * NH + j];
        }
        (y.clamp(0., 300.) * 1000.).round() as i64
    }
}
fn features(g: &Game, m: Move) -> [i32; NX] {
    let s = m.state;
    let (hit, block) = telegraph(g, &s);
    let x = &s.x;
    let mut alive = 0;
    let mut small = 999;
    let mut vul = 0;
    let mut weak = 0;
    for j in 0..5 {
        if x[HP[j]] > 0 {
            alive += 1;
            small = small.min(i32::from(x[HP[j]]));
            vul += x[VUL[j]].min(3) as i32;
            weak += x[WEAK[j]].min(3) as i32;
        }
    }
    let sums = |mut bag: u128| {
        let (mut n, mut dmg, mut armor, mut atk) = (0, 0, 0, 0);
        while bag != 0 {
            let k = bag.trailing_zeros() as usize / 8;
            let amount = (bag >> (k * 8) & 255) as i32;
            bag &= !(255u128 << (8 * k));
            if k >= g.n {
                continue;
            }
            let c = g.cards[k];
            n += amount;
            dmg += amount * c.hit as i32;
            armor += amount * c.block as i32;
            atk += amount * (c.hit > 0) as i32;
        }
        (n, dmg, armor, atk)
    };
    let hand = sums(s.h);
    let bag = sums(s.b);
    let disc = sums(s.r);
    let n = (hand.0 + bag.0 + disc.0).max(1);
    let h = living(&s);
    [
        h,
        alive,
        small.min(150),
        vul,
        weak,
        x[17] as i32,
        x[15] as i32,
        hit as i32,
        block as i32,
        x[18] as i32,
        m.draw as i32,
        m.turn as i32,
        hand.0,
        hand.1,
        hand.2,
        hand.3,
        bag.0,
        bag.1,
        bag.2,
        disc.0,
        10 * (hand.1 + bag.1 + disc.1) / n,
        10 * (hand.2 + bag.2 + disc.2) / n,
    ]
}
fn cheap10(p: &mut Propose, s: State) -> Option<Front> {
    p.style = 2;
    p.greedy(s, 180).map(|v| boundary(p.game, s, v))
}
fn template(r: &mut Stream) -> (Game, State) {
    let mut g = Game {
        enemy: 103 + r.below(3) as u8,
        n: 5,
        ..Default::default()
    };
    for (k, (kind, up, energy, hit, block, target)) in [
        (0, 0, 1, 6, 0, 1),
        (1, 0, 1, 0, 5, 0),
        (2, 0, 2, 8, 0, 1),
        (0, 1, 1, 9, 0, 1),
        (1, 1, 1, 0, 8, 0),
    ]
    .into_iter()
    .enumerate()
    {
        g.cards[k] = Card {
            kind,
            up,
            energy,
            hit,
            block,
            target,
        };
    }
    let mut s = State::default();
    let multi = g.enemy == 105;
    let enemies = if multi { 2 + r.below(2) } else { 1 };
    for j in 0..enemies as usize {
        s.x[j] = 1 + r.below(if multi { 27 } else { 80 }) as u8;
        if r.below(5) == 0 {
            s.x[6 + j] = 1 + r.below(2) as u8;
        }
    }
    s.x[12] = r.below(3) as u8;
    s.x[18] = 3;
    if r.below(4) == 0 {
        s.x[17] = 1 + r.below(4) as u8
    }
    if r.below(5) == 0 {
        s.x[15] = 1
    }
    let count = 8 + r.below(6);
    for k in 0..count {
        let j = match k {
            0 => 0,
            1 => 1,
            2 => 2,
            3 => 0,
            4 => 1,
            5 => 0,
            _ => [0, 0, 1, 1, 3, 4][r.below(6) as usize],
        };
        if j == 0 || j == 3 {
            g.strikes += 1
        }
        s.b += one(j);
    }
    for _ in 0..5 {
        let mut t = r.below(s.b.to_le_bytes().into_iter().map(u64::from).sum());
        for j in 0..5 {
            let n = ((s.b >> (j * 8)) & 255) as u64;
            if t < n {
                s.b -= one(j);
                s.h += one(j);
                break;
            }
            t -= n;
        }
    }
    (g, s)
}
pub(super) fn synthetic(n: usize, salt: u64) {
    let mut r = stream(0, salt, 0);
    for id in 0..n {
        let (g, s) = template(&mut r);
        let mut p = Propose::new(&g, s);
        let menu = inventory(&mut p, s, 4, 180).unwrap();
        for path in 0..2 {
            let mut f = menu[if path == 0 {
                0
            } else {
                r.below(menu.len() as u64) as usize
            }];
            let mut paid = 0;
            let mut marks = Vec::new();
            let mut closed = false;
            for _ in 0..36 {
                paid += f.spent;
                if !f.m.state.won() {
                    marks.push((features(&g, f.m), paid));
                }
                let z = draw(&g, f.m, &mut p.w, &mut r);
                if z.won() {
                    closed = true;
                    break;
                }
                f = cheap10(&mut p, z).unwrap()
            }
            if closed {
                for (v, t) in marks {
                    print!("S {id} {} {}", g.enemy, paid - t);
                    for k in v {
                        print!(" {k}")
                    }
                    println!();
                }
            } else {
                println!("X {id}")
            }
        }
    }
}
