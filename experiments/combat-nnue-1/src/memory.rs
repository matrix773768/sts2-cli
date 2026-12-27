//! Math observation adapter. Unknown stacks are public multiplicities. Every trial
//! edge carries the actual payload of the selected build, including rejected offers.
use super::value::{Context, Feature, Head};
type Zones = [u128; 3];
fn zones(s: &State) -> Zones {
    [s.h, s.b, s.r]
}
type Sum = [i32; 80];
#[cfg(any(full, snapshot))]
pub(super) type Carry = ();
#[cfg(lazy)]
pub(super) type Carry = Zones;
#[cfg(eager)]
pub(super) type Carry = Sum;

struct Base {
    zones: Zones,
    acc: Sum,
    rows: [[i32; 16]; 16],
    ctx: [f32; 40],
}
fn atom(c: Card) -> [i32; 16] {
    let hits = if c.kind == 12 {
        2
    } else {
        i32::from(c.hit > 0)
    };
    let dmg = (c.hit as i32) * hits;
    [
        1,
        dmg,
        c.block as i32,
        hits,
        c.energy.min(5) as i32,
        i32::from(c.kind == 2),
        i32::from(c.kind == 6),
        i32::from(c.energy == 0),
        c.up as i32,
        i32::from(c.target == 2),
        i32::from(c.kind == 0),
        i32::from(c.energy >= 2),
        i32::from(c.kind == 1),
        i32::from(c.hit >= 8),
        i32::from(c.kind > 12),
        i32::from(c.kind == 12),
    ]
}
impl Base {
    fn new(g: &Game, s: &State) -> Self {
        let mut b = Self {
            zones: zones(s),
            acc: [0; 80],
            rows: g.cards.map(atom),
            ctx: [0.; 40],
        };
        b.acc = b.all(b.zones);
        b.ctx[(g.enemy as usize).saturating_sub(100).min(29)] = 1.;
        for j in 0..10 {
            b.ctx[30 + j] = (b.acc[j] + b.acc[j + 16] + b.acc[j + 32]) as f32;
        }
        b
    }
    #[inline]
    fn update(&self, a: &mut Sum, old: Zones, new: Zones, dirty: Zones) {
        for z in 0..3 {
            let mut mask = dirty[z];
            while mask != 0 {
                let j = (mask.trailing_zeros() / 8) as usize;
                mask &= !(255u128 << (j * 8));
                let d = count(new[z], j) as i32 - count(old[z], j) as i32;
                if d == 0 {
                    continue;
                }
                let v = &self.rows[j];
                for i in 0..16 {
                    a[16 * z + i] += d * v[i];
                }
                // Sum of card-specific outer products across zones (8 x 4).
                let k = [
                    i32::from(z == 0),
                    i32::from(z == 1),
                    i32::from(z == 2),
                    v[4],
                ];
                for i in 0..8 {
                    for t in 0..4 {
                        a[48 + 4 * i + t] += d * v[i] * k[t]
                    }
                }
            }
        }
    }
    fn all(&self, new: Zones) -> Sum {
        let mut a = [0; 80];
        self.update(&mut a, [0; 3], new, new);
        a
    }
    fn from_base(&self, z: Zones, mask: Zones) -> Sum {
        let mut a = self.acc;
        self.update(&mut a, self.zones, z, mask);
        a
    }
}
thread_local! {static BASIS:std::cell::RefCell<Option<Base>>=const{std::cell::RefCell::new(None)};}
fn begin(g: &Game, s: &State) -> [f32; 40] {
    let b = Base::new(g, s);
    let ctx = b.ctx;
    BASIS.with(|t| *t.borrow_mut() = Some(b));
    ctx
}
fn basis<R>(f: impl FnOnce(&Base) -> R) -> R {
    BASIS.with(|t| f(t.borrow().as_ref().unwrap()))
}
#[inline]
fn changes(a: Zones, b: Zones) -> Zones {
    std::array::from_fn(|i| a[i] ^ b[i])
}
#[inline]
fn seed_mem(_s: &State) -> Carry {
    #[cfg(lazy)]
    {
        basis(|b| changes(b.zones, zones(_s)))
    }
    #[cfg(eager)]
    {
        basis(|b| b.from_base(zones(_s), changes(b.zones, zones(_s))))
    }
}
#[inline]
fn edge(_p: Carry, _a: &State, _s: &State) -> Carry {
    #[cfg(lazy)]
    {
        let d = changes(zones(_a), zones(_s));
        std::array::from_fn(|i| _p[i] | d[i])
    }
    #[cfg(eager)]
    {
        let mut a = _p;
        let (old, new) = (zones(_a), zones(_s));
        basis(|b| b.update(&mut a, old, new, changes(old, new)));
        a
    }
}
fn read_acc(g: &Game, s: &State, _c: Carry, check: bool) -> Sum {
    // Generated identities can change the card table itself. Refresh that leaf.
    if let Some(view) = generation_view(g, s).expect("generation view") {
        return Base::new(&view, s).acc;
    }
    basis(|b| {
        #[cfg(full)]
        let a = b.all(zones(s));
        #[cfg(snapshot)]
        let a = b.from_base(zones(s), changes(b.zones, zones(s)));
        #[cfg(lazy)]
        let a = b.from_base(zones(s), _c);
        #[cfg(eager)]
        let a = _c;
        if check {
            assert_eq!(a, b.all(zones(s)))
        }
        a
    })
}

fn numeric(g: &Game, m: Move, acc: Sum) -> Feature {
    let s = &m.state;
    let x = &s.x;
    let mut v = [0.; 357];
    for i in 0..48 {
        v[40 + i] = acc[i] as f32
    }
    for i in 0..32 {
        v[104 + i] = acc[48 + i] as f32
    }
    let (hit, guard) = telegraph(g, s);
    let mut small = 255u8;
    let mut vul = 0;
    let mut weak = 0;
    let mut alive = 0;
    for j in 0..5 {
        let hp = x[HP[j]];
        if hp == 0 {
            continue;
        }
        alive += 1;
        small = small.min(hp);
        let sh = x[[3, 4, 5, 58, EXTRA_HP + 1][j]];
        let d = x[VUL[j]];
        let w = x[WEAK[j]];
        vul += d as i32;
        weak += w as i32;
        v[336 + j] = 1.;
        let e = &mut v[136 + j * 40..176 + j * 40];
        e[..8].copy_from_slice(&[
            hp as f32,
            sh as f32,
            d as f32,
            w as f32,
            x[12] as f32,
            x[13] as f32,
            (hp as f32 + sh as f32 - acc[1] as f32).max(0.),
            j as f32,
        ]);
        e[8 + j] = 1.;
        e[13 + (x[12] as usize).min(6)] = 1.;
        for (i, k) in [4, 6, 9, 12, 15, 18, 24, 30, 40, 55].iter().enumerate() {
            e[20 + i] = f32::from(hp <= *k);
        }
        e[30 + (g.enemy as usize % 10)] = 1.;
    }
    let count = (acc[0] + acc[16] + acc[32]).max(1) as f32;
    let mean_hit = (acc[1] + acc[17] + acc[33]) as f32 / count;
    let mean_def = (acc[2] + acc[18] + acc[34]) as f32 / count;
    let top = |k: usize| {
        if x[k] == 0 {
            0.
        } else {
            g.cards[(x[k] - 1) as usize].hit as f32 + 1.
        }
    };
    v[88..104].copy_from_slice(&[
        x[12] as f32,
        x[13] as f32,
        x[14] as f32,
        x[16] as f32,
        x[22] as f32,
        top(23),
        top(53),
        x[CHOICE] as f32,
        x[FORK] as f32,
        m.intents as f32,
        mean_hit,
        mean_def,
        (hit as f32 - guard as f32).max(0.),
        (living(s) as f32 / (mean_hit + 1.)).min(100.),
        f32::from(x[26] > 0),
        x[121] as f32,
    ]);
    v[341..].copy_from_slice(&[
        guard as f32 / 20.,
        hit as f32 / 20.,
        x[18] as f32 / 4.,
        x[17] as f32 / 5.,
        living(s) as f32 / 60.,
        small as f32 / 40.,
        alive as f32 / 3.,
        x[15] as f32 / 3.,
        acc[1] as f32 / 20.,
        acc[2] as f32 / 20.,
        vul as f32 / 4.,
        weak as f32 / 4.,
        acc[16] as f32 / 15.,
        acc[32] as f32 / 15.,
        m.draw as f32 / 5.,
        f32::from(m.turn),
    ]);
    v
}
struct Net {
    head: Head,
    ctx: Context,
    check: bool,
    prune: bool,
    legacy: Option<Legacy>,
}
impl Net {
    fn bill(&self, g: &Game, f: Front) -> i64 {
        if let Some(old) = &self.legacy {
            return old.estimate(&features(g, f.m));
        }
        let x = numeric(g, f.m, read_acc(g, &f.m.state, f.carry, self.check));
        self.head.payment(&self.ctx, &x)
    }
}

fn dump(net: &Net, g: &Game, s: State, x: &mut Tokens) {
    let ctx = basis(|b| b.ctx);
    for f in readmenu(g, s, x) {
        if f.m.state.won() {
            println!("F {}", f.spent);
            continue;
        }
        let mut v = numeric(g, f.m, read_acc(g, &f.m.state, f.carry, true));
        v[..40].copy_from_slice(&ctx);
        print!(
            "F {} {} {}",
            f.spent,
            net.head.signed(&net.ctx, &v),
            net.bill(g, f)
        );
        for y in v {
            print!(" {y}");
        }
        println!();
    }
}

// Capture two equal-width menus from a single public frontier. No rollout data
// enters selection. The learned head can propose, never certify or prune.
fn expand_resources(net: &Net, g: &Game, s: State) {
    let mut p = Pool10::new(g, s);
    p.extend(400, &[]);
    let mut base = vec![];
    p.batch(&mut base, 8, &[]);
    let mut guided = base[..3.min(base.len())].to_vec();
    let start = Instant::now();
    let parent = parent_features(g, s);
    let prices = net.head.resource(&net.ctx, &parent[341..]);
    let mut scores = Vec::new();
    for (j, o) in p.ends.iter().enumerate() {
        let f = o.f;
        let y = if f.m.state.won() {
            f.spent as f32 - 1000.
        } else {
            let v = numeric(g, f.m, read_acc(g, &f.m.state, f.carry, false));
            let mut t = f.spent as f32;
            for k in 0..16 {
                t += prices[k] * (v[341 + k] - parent[341 + k]);
            }
            t
        };
        scores.push((y, j));
    }
    scores.sort_by(|a, b| a.0.total_cmp(&b.0));
    for (_, j) in scores {
        if guided.len() >= base.len() {
            break;
        }
        let f = p.ends[j].f;
        if guided.iter().all(|q| q.m != f.m) {
            guided.push(f);
        }
    }
    assert_eq!(guided.len(), base.len());
    println!(
        "U {} {} {} {}",
        p.nodes,
        p.edges,
        p.ends.len(),
        start.elapsed().as_nanos()
    );
    for (i, set) in [base, guided].iter().enumerate() {
        for f in set {
            println!("M {i} {} {}", f.path, f.len);
        }
    }
}
