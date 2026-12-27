//! Public C entity stream. Build canonical per-menu row ids once. A parent is
//! immutable across siblings. No per-candidate copies of the frozen row vectors.
#![allow(dead_code)]
mod value;
use std::{
    fs::File,
    hint::black_box,
    io::{BufWriter, Read, Write},
    time::Instant,
};
use value::{Feature, Head, Stem};
type Row = [f32; 96];

#[derive(Clone)]
struct Memory {
    x: Feature,
    sizes: [i32; 5],
}
impl Memory {
    fn new() -> Self {
        Self {
            x: [0.; 357],
            sizes: [0; 5],
        }
    }
    fn add(&mut self, g: usize, r: &Row, w: f32) {
        match g {
            0 => {
                for i in 0..96 {
                    self.x[40 + i] += r[i] * w;
                }
            }
            1..=5 => {
                self.sizes[g - 1] += w as i32;
                self.x[335 + g] = f32::from(self.sizes[g - 1] > 0);
                for i in 0..40 {
                    self.x[96 + 40 * g + i] += r[i] * w;
                }
            }
            6 => {
                for i in 0..40 {
                    self.x[i] += r[i] * w;
                }
            }
            _ => panic!(),
        }
    }
    fn build(ids: &[usize], rows: &[(usize, Row)]) -> Self {
        let mut m = Self::new();
        for &k in ids {
            m.add(rows[k].0, &rows[k].1, 1.);
        }
        m
    }
    fn apply(&mut self, delta: &[(usize, f32)], rows: &[(usize, Row)]) {
        for &(k, w) in delta {
            self.add(rows[k].0, &rows[k].1, w);
        }
    }
}

fn difference(parent: &[usize], child: &[usize], delta: &mut Vec<(usize, f32)>) {
    delta.clear();
    let (mut i, mut j) = (0, 0);
    while i < parent.len() || j < child.len() {
        let a = parent.get(i).copied().unwrap_or(usize::MAX);
        let b = child.get(j).copied().unwrap_or(usize::MAX);
        if a < b {
            delta.push((a, -1.));
        }
        if a > b {
            delta.push((b, 1.));
        }
        i += usize::from(a <= b);
        j += usize::from(b <= a);
    }
}

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let net = Head::load(&a[1], b'C');
    let stem = Stem::load(&a[2]);
    let mut data = std::io::Cursor::new(std::fs::read(&a[3]).unwrap());
    let mut out = BufWriter::new(File::create_new(&a[4]).unwrap());
    fn u(r: &mut impl Read) -> usize {
        let mut b = [0; 4];
        r.read_exact(&mut b).unwrap();
        u32::from_le_bytes(b) as usize
    }
    fn vec16(r: &mut impl Read) -> [f32; 16] {
        std::array::from_fn(|_| f32::from_bits(u(r) as u32))
    }
    let repeat = 32;
    let bank: Vec<_> = (0..u(&mut data))
        .map(|_| (u(&mut data), vec16(&mut data)))
        .collect();
    let mut rows = vec![(0, [0.; 96]); bank.len()];
    let mut stamps = vec![0; bank.len()];
    for id in 1..=u(&mut data) {
        let n = u(&mut data);
        let packets: Vec<_> = (0..=n)
            .map(|_| {
                let v = vec16(&mut data);
                let ix: Vec<usize> = (0..u(&mut data)).map(|_| u(&mut data)).collect();
                assert!(ix.windows(2).all(|w| w[0] <= w[1]));
                (v, ix)
            })
            .collect();
        let mut states = 0;
        let mut changes = 0;
        let mut cache = 0;
        let mut prep = Vec::new();
        let start = Instant::now();
        for (_, ix) in &packets {
            for &k in ix {
                if stamps[k] != id {
                    stamps[k] = id;
                    rows[k] = (bank[k].0, stem.encode(&bank[k].1));
                    cache += 1;
                }
            }
        }
        let initial = Memory::build(&packets[0].1, &rows);
        let c = net.context(&initial.x);
        let prices = net.resource(&c, &packets[0].0);
        let cold = start.elapsed().as_nanos();
        let mut delta = vec![];
        for (r, ix) in &packets[1..] {
            let mut all = Memory::build(ix, &rows);
            let mut child = initial.clone();
            difference(&packets[0].1, ix, &mut delta);
            child.apply(&delta, &rows);
            assert_eq!(all.sizes, child.sizes);
            assert_eq!(all.x[..40], initial.x[..40]);
            all.x[341..].copy_from_slice(r);
            child.x[341..].copy_from_slice(r);
            let mut local = 0.;
            for j in 0..16 {
                local += prices[j] * (r[j] - packets[0].0[j]);
            }
            let full = net.signed(&c, &all.x);
            let inc = net.signed(&c, &child.x);
            let error = all
                .x
                .iter()
                .zip(child.x.iter())
                .map(|(x, y)| (x - y).abs())
                .fold(0f32, f32::max);
            assert!(error < 0.002 && (full - inc).abs() < 0.002);
            for v in [full, inc, local, error] {
                out.write_all(&v.to_le_bytes()).unwrap();
            }
            states += ix.len();
            changes += delta.len();
            prep.push(delta.clone());
        }
        let mut ns = [0u128; 4];
        for rep in 0..repeat {
            for m in 0..4 {
                let mode = (rep + m + id) % 4;
                let now = Instant::now();
                for (j, (r, ix)) in packets[1..].iter().enumerate() {
                    let mut h = if mode == 0 {
                        Memory::build(black_box(ix), &rows)
                    } else {
                        let mut b = initial.clone();
                        if mode == 1 {
                            difference(black_box(&packets[0].1), ix, &mut delta);
                            b.apply(&delta, &rows);
                        } else {
                            b.apply(black_box(&prep[j]), &rows);
                        }
                        b
                    };
                    h.x[341..].copy_from_slice(r);
                    if mode == 3 {
                        black_box(&h);
                    } else {
                        black_box(net.signed(&c, &h.x));
                    }
                }
                ns[mode] += now.elapsed().as_nanos();
            }
        }
        let d = repeat as u128;
        println!(
            "{} {n} {states} {changes} {cache} {cold} {} {} {} {}",
            id - 1,
            ns[0] / d,
            ns[1] / d,
            ns[2] / d,
            ns[3] / d
        );
    }
    assert_eq!(data.position(), data.get_ref().len() as u64);
    out.flush().unwrap();
}

#[test]
fn genuine_multiset_delta() {
    let mut out = vec![];
    difference(&[1, 1, 3, 5, 8, 8], &[1, 2, 5, 8], &mut out);
    assert_eq!(out, [(1, -1.), (2, 1.), (3, -1.), (8, -1.)]);
    difference(&[], &[], &mut out);
    assert!(out.is_empty());
}

#[test]
fn signed_reversal() {
    let hp = [5., 6.];
    let loss = [-3., 0.];
    assert!(hp[0] - loss[0] > hp[1] - loss[1]);
    assert!(hp[0] - f32::max(0., loss[0]) < hp[1] - loss[1]);
}
