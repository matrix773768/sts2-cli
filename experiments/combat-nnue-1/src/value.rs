//! Fixed-layout CPU readout shared by the signed and cumulative-payment experiments.
use std::{
    fs,
    io::{Cursor, Read},
};
pub type Feature = [f32; 357];

struct Linear<const I: usize, const O: usize> {
    w: Vec<[f32; O]>,
    b: [f32; O],
}
fn floats<const N: usize>(r: &mut Cursor<Vec<u8>>) -> [f32; N] {
    std::array::from_fn(|_| {
        let mut b = [0; 4];
        r.read_exact(&mut b).unwrap();
        let v = f32::from_le_bytes(b);
        assert!(v.is_finite());
        v
    })
}
impl<const I: usize, const O: usize> Linear<I, O> {
    fn load(r: &mut Cursor<Vec<u8>>) -> Self {
        Self {
            w: (0..I).map(|_| floats(r)).collect(),
            b: floats(r),
        }
    }
    #[inline]
    fn run(&self, x: &[f32]) -> [f32; O] {
        assert_eq!(x.len(), I);
        let mut y = self.b;
        for (&a, row) in x.iter().zip(self.w.iter()) {
            for j in 0..O {
                y[j] += a * row[j];
            }
        }
        y
    }
}

pub struct Head {
    arm: u8,
    mean: Feature,
    inv: Feature,
    context: Linear<40, 32>,
    mix: Linear<32, 64>,
    player: Linear<80, 32>,
    query: Linear<16, 4>,
    cross: Linear<8, 32>,
    enemy: Linear<72, 16>,
    hidden: Linear<80, 32>,
    value: Linear<32, 1>,
    local: Linear<48, 32>,
    prices: Linear<32, 16>,
}
#[derive(Clone, Copy)]
pub struct Context {
    v: [f32; 32],
    bias: [f32; 32],
    gain: [f32; 32],
}
impl Head {
    pub fn load(file: &str, objective: u8) -> Self {
        let mut r = Cursor::new(fs::read(file).unwrap());
        let mut h = [0; 5];
        r.read_exact(&mut h).unwrap();
        assert!(&h[..3] == b"NN1" && h[3] == objective && b"ABC".contains(&h[4]));
        let net = Self {
            arm: h[4],
            mean: floats(&mut r),
            inv: floats(&mut r),
            context: Linear::load(&mut r),
            mix: Linear::load(&mut r),
            player: Linear::load(&mut r),
            query: Linear::load(&mut r),
            cross: Linear::load(&mut r),
            enemy: Linear::load(&mut r),
            hidden: Linear::load(&mut r),
            value: Linear::load(&mut r),
            local: Linear::load(&mut r),
            prices: Linear::load(&mut r),
        };
        assert_eq!(r.position(), r.get_ref().len() as u64);
        net
    }
    #[inline]
    fn norm<const N: usize>(&self, x: &Feature, i: usize) -> [f32; N] {
        std::array::from_fn(|j| ((x[i + j] - self.mean[i + j]) * self.inv[i + j]).clamp(-8., 8.))
    }
    pub fn context(&self, x: &Feature) -> Context {
        let v = self.context.run(&self.norm::<40>(x, 0));
        let mut c = Context {
            v: v.map(|k| k.max(0.)),
            bias: v,
            gain: [1.; 32],
        };
        if self.arm != b'A' {
            let a = self.mix.run(&c.v);
            for j in 0..32 {
                c.bias[j] = a[32 + j];
                c.gain[j] += 0.25 * a[j].clamp(-2., 2.);
            }
        }
        c
    }
    pub fn resource(&self, c: &Context, r: &[f32]) -> [f32; 16] {
        let mut x = [0.; 48];
        x[..32].copy_from_slice(&c.v);
        x[32..].copy_from_slice(r);
        self.prices
            .run(&self.local.run(&x).map(|k| k.max(0.)))
            .map(|v| 8. * v)
    }
    // The caller supplies one immutable context for exactly this battle.
    pub fn signed(&self, c: &Context, x: &Feature) -> f32 {
        let r = self.norm::<16>(x, 341);
        let mut h = [0.; 80];
        h[..64].copy_from_slice(&self.norm::<64>(x, 40));
        h[64..].copy_from_slice(&r);
        let mut z = self.player.run(&h);
        for i in 0..32 {
            z[i] = z[i] * c.gain[i] + c.bias[i]
        }
        if self.arm == b'C' {
            let q = self.query.run(&r).map(|v| v.clamp(-2., 2.));
            let a = self.norm::<32>(x, 104);
            let mut u = [0.; 8];
            for i in 0..8 {
                for j in 0..4 {
                    u[i] += a[4 * i + j] * q[j]
                }
            }
            let t = self.cross.run(&u);
            for i in 0..32 {
                z[i] += t[i]
            }
        }
        h[..64].fill(0.);
        let mut e = [0.; 72];
        for i in 0..32 {
            h[i] = z[i].max(0.);
            e[40 + i] = h[i]
        }
        for j in 0..5 {
            if x[336 + j] == 0. {
                continue;
            }
            e[..40].copy_from_slice(&self.norm::<40>(x, 136 + 40 * j));
            let a = self.enemy.run(&e);
            for i in 0..16 {
                h[32 + i] += a[i].max(0.);
                h[48 + i] = h[48 + i].max(a[i]);
            }
        }
        self.value.run(&self.hidden.run(&h).map(|v| v.max(0.)))[0] * 8.
    }
    pub fn payment(&self, c: &Context, x: &Feature) -> i64 {
        let y = self.signed(c, x);
        assert!(y.is_finite());
        (y.max(0.) * 1000.).round() as i64
    }
}

// The general C encoder runs once per new public row, outside hot accumulator updates.
pub struct Stem {
    embedding: Vec<[f32; 16]>,
    first: Linear<60, 40>,
    second: Linear<40, 40>,
    part: Linear<40, 40>,
}
fn silu(t: f32) -> f32 {
    t / (1. + (-t).exp())
}
impl Stem {
    pub fn load(file: &str) -> Self {
        let mut r = Cursor::new(fs::read(file).unwrap());
        let s = Self {
            embedding: (0..8192).map(|_| floats(&mut r)).collect(),
            first: Linear::load(&mut r),
            second: Linear::load(&mut r),
            part: Linear::load(&mut r),
        };
        assert_eq!(r.position(), r.get_ref().len() as u64);
        s
    }
    pub fn encode(&self, t: &[f32; 16]) -> [f32; 96] {
        let mut a = [0.; 60];
        for j in 0..3 {
            a[j * 16..j * 16 + 16].copy_from_slice(&self.embedding[t[j + 1] as usize]);
        }
        a[48..].copy_from_slice(&t[4..]);
        let x = self.second.run(&self.first.run(&a).map(silu));
        let h = self.part.run(&x).map(silu);
        let mut v = [0.; 96];
        v[..40].copy_from_slice(&x);
        v[40..64].copy_from_slice(&h[..24]);
        for i in 0..8 {
            for j in 0..4 {
                v[64 + 4 * i + j] = h[i] * x[8 + j];
            }
        }
        v
    }
}
