//! Counting allocator for the single-thread diagnostic binary only.
use std::alloc::{GlobalAlloc, Layout, System};
use std::sync::atomic::{AtomicU64, Ordering::Relaxed};
struct Meter;
static BYTES: AtomicU64 = AtomicU64::new(0);
static CALLS: AtomicU64 = AtomicU64::new(0);
unsafe impl GlobalAlloc for Meter {
    unsafe fn alloc(&self, l: Layout) -> *mut u8 {
        BYTES.fetch_add(l.size() as u64, Relaxed);
        CALLS.fetch_add(1, Relaxed);
        System.alloc(l)
    }
    unsafe fn dealloc(&self, p: *mut u8, l: Layout) {
        System.dealloc(p, l)
    }
}
#[global_allocator]
static ALLOCATOR: Meter = Meter;
pub fn allocated<T>(f: impl FnOnce() -> T) -> [u64; 2] {
    let before = [CALLS.load(Relaxed), BYTES.load(Relaxed)];
    let value = f();
    let after = [CALLS.load(Relaxed), BYTES.load(Relaxed)];
    std::hint::black_box(value);
    [after[0] - before[0], after[1] - before[1]]
}
