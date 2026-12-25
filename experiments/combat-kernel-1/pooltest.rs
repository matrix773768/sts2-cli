use std::alloc::{GlobalAlloc, Layout, System};
include!("pool.rs");
fn stress() {
    for rep in 0..6 {
        reuse(rep % 2 == 0);
        let mut v = vec![];
        for align in [1, 2, 4, 8, 16, 32] {
            for n in [
                1, 7, 8, 9, 31, 32, 63, 64, 127, 128, 129, 136, 255, 512, 1024, 1040,
            ] {
                let l = Layout::from_size_align(n, align).unwrap();
                for j in 0..96 {
                    unsafe {
                        let p = std::alloc::alloc(l);
                        assert!(!p.is_null() && p as usize % align == 0);
                        std::ptr::write_bytes(p, j, n);
                        v.push((p, l, j));
                    }
                }
            }
        }
        reuse(true);
        while let Some((p, l, j)) = v.pop() {
            unsafe {
                assert!(std::slice::from_raw_parts(p, l.size())
                    .iter()
                    .all(|&x| x == j));
                std::alloc::dealloc(p, l);
                let z = std::alloc::alloc_zeroed(l);
                assert!(
                    !z.is_null()
                        && std::slice::from_raw_parts(z, l.size())
                            .iter()
                            .all(|&x| x == 0)
                );
                std::alloc::dealloc(z, l);
            }
        }
    }
    reuse(false)
}
fn main() {
    stress();
    let a = std::thread::spawn(stress);
    stress();
    a.join().unwrap();
    let mut cap = 0;
    reuse(true);
    for align in [1, 2, 4, 8, 16, 32] {
        for n in 1..=4096 {
            let l = Layout::from_size_align(n, align).unwrap();
            if let Some((i, c)) = bin(l) {
                assert!(i < 1024);
                cap += c as usize * n;
            }
        }
    }
    println!(
        "3 workers, 6 sweeps, 96 siblings per layout. Upper retained bytes per live thread: {cap}"
    );
}
