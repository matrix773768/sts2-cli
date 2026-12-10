// Included in the isolated capacity model. The frozen Actor remains the reference.
pub struct Tp2Options {
    pub memo: bool,
    pub encode: bool,
    pub kv: bool,
    pub vector: bool,
    pub shadow: bool,
    pub profile: bool,
    pub operators: bool,
    pub trim_context: bool,
    pub shared_map: bool,
}

pub fn tp2_options() -> &'static Tp2Options {
    static OPTIONS: std::sync::OnceLock<Tp2Options> = std::sync::OnceLock::new();
    OPTIONS.get_or_init(|| {
        let mode = std::env::var("TP2_MODE").unwrap_or_else(|_| "R".into());
        assert!(!mode.is_empty() && mode.bytes().all(|x| b"RMEKVTG".contains(&x)), "invalid TP2 mode");
        Tp2Options {
            memo: mode.contains('M'), encode: mode.contains('E'), kv: mode.contains('K'),
            vector: mode.contains('V'), shadow: std::env::var_os("TP2_SHADOW").is_some(),
            profile: std::env::var_os("TP2_PROFILE").is_some(),
            operators: std::env::var_os("TP2_OPERATORS").is_some(),
            trim_context: mode.contains('T'), shared_map: mode.contains('G'),
        }
    })
}

thread_local! { static TP2_VECTOR: Cell<u8> = const { Cell::new(0) }; }
thread_local! { static TP2_KV: Cell<bool> = const { Cell::new(false) }; }

fn tp2_operator_receipt() {
    const NAMES: [&str;7] = ["tp2_entity_projection_ns", "tp2_memory_prepare_ns",
                            "tp2_seed_roles_ns", "tp2_memory_reads_ns", "tp2_memory_updates_ns",
                            "tp2_fast_write_ns", "tp2_memory_output_ns"];
    if let Some(times) = timing_read() {
        for (name, time) in NAMES.into_iter().zip(times) { crate::perf21_clock::count(name, time); }
    }
    timing_start(false);
}

pub fn tp2_first_difference<T: serde::Serialize>(stage: &str, detail: T) -> ! {
    if let Some(path) = std::env::var_os("TP2_DIFF_DIR") {
        let file = std::path::PathBuf::from(path).join(format!("actor-first-difference-{}.json", std::process::id()));
        if let Ok(stream) = std::fs::OpenOptions::new().write(true).create_new(true).open(file) {
            let _ = serde_json::to_writer(stream, &serde_json::json!({"stage": stage, "detail": detail}));
        }
    }
    panic!("O96 research Actor differs from the reference at {stage}");
}

pub fn tp2_equal_packed(a: &Packed, b: &Packed) -> bool {
    a == b && same_bits(&a.weights, &b.weights)
}

fn same_bits(a: &[f32], b: &[f32]) -> bool {
    a.iter().map(|x| x.to_bits()).eq(b.iter().map(|x| x.to_bits()))
}

impl<const I: usize, const O: usize> Linear<I, O> {
    #[cfg(target_arch = "x86_64")]
    fn tp2_run64(&self, x: &[f32; I]) -> [f32; O] {
        if self.sparse { unsafe { self.tp2_register64::<true>(x) } }
        else { unsafe { self.tp2_register64::<false>(x) } }
    }

    // Each lane keeps the reference input order. Explicit mul/add preserves the
    // two rounding points. The caller admits only a 64-output AVX2 layer.
    #[cfg(target_arch = "x86_64")]
    #[target_feature(enable = "avx2")]
    unsafe fn tp2_register64<const SPARSE: bool>(&self, x: &[f32; I]) -> [f32; O] {
        use std::arch::x86_64::*;
        assert_eq!(O, 64);
        let load = |p: *const f32, i| unsafe { _mm256_loadu_ps(p.add(i)) };
        let b = self.bias.as_ptr();
        let (mut a0, mut a1, mut a2, mut a3) = (load(b,0), load(b,8), load(b,16), load(b,24));
        let (mut a4, mut a5, mut a6, mut a7) = (load(b,32), load(b,40), load(b,48), load(b,56));
        for (row, &v) in self.weight.iter().zip(x) {
            if SPARSE && v == 0. { continue; }
            let z = _mm256_set1_ps(v);
            let r = row.as_ptr();
            a0 = _mm256_add_ps(a0, _mm256_mul_ps(load(r,0), z));
            a1 = _mm256_add_ps(a1, _mm256_mul_ps(load(r,8), z));
            a2 = _mm256_add_ps(a2, _mm256_mul_ps(load(r,16), z));
            a3 = _mm256_add_ps(a3, _mm256_mul_ps(load(r,24), z));
            a4 = _mm256_add_ps(a4, _mm256_mul_ps(load(r,32), z));
            a5 = _mm256_add_ps(a5, _mm256_mul_ps(load(r,40), z));
            a6 = _mm256_add_ps(a6, _mm256_mul_ps(load(r,48), z));
            a7 = _mm256_add_ps(a7, _mm256_mul_ps(load(r,56), z));
        }
        let mut y = [0.; O];
        for (i, a) in [a0, a1, a2, a3, a4, a5, a6, a7].into_iter().enumerate() {
            _mm256_storeu_ps(y.as_mut_ptr().add(8*i), a);
        }
        y
    }
}

impl Memory {
    fn tp2_cached_matrix(&self, entity: Vec<Row>, slots: &mut [BaseSlot]) -> Local {
        assert_eq!(entity.len(), slots.len());
        let start = stamp();
        let scale = 1. / (entity.len().max(1) as f32).sqrt();
        let mut matrix = [[[0.; 8]; 8]; 4];
        let mut hits = 0;
        for (row, slot) in entity.iter().zip(slots) {
            let z = match slot.tp2_kv {
                Some(z) => { hits += 1; z }
                None => {
                    let z = self.kv.run(row).map(f32::tanh);
                    slot.tp2_kv = Some(z);
                    z
                }
            };
            if tp2_options().shadow {
                let reference = self.kv.run(row).map(f32::tanh);
                if !same_bits(&reference, &z) {
                    tp2_first_difference("cached_kv", (row.as_slice(), reference.to_vec(), z.to_vec()));
                }
            }
            for h in 0..4 { for i in 0..8 { for j in 0..8 {
                matrix[h][i][j] += z[32+8*h+i] * z[8*h+j];
            }}}
        }
        for head in &mut matrix { for row in head { for x in row { *x *= scale; }}}
        crate::perf21_clock::count("tp2_kv_rows", entity.len() as u64);
        crate::perf21_clock::count("tp2_kv_hits", hits);
        measured(1,start);
        let valid = vec![true; entity.len()];
        Local { entity, valid, kv: Vec::new(), matrix, scale }
    }
}
