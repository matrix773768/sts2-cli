// Diagnostics-only executable. Delegate every request to the original System allocator.
thread_local! {static REQUESTS:std::cell::Cell<[u64;2]>=const{std::cell::Cell::new([0,0])};}
fn allocs() -> [u64; 2] {
    REQUESTS.with(|c| c.get())
}
fn account(n: usize) {
    let _ = REQUESTS.try_with(|c| {
        let [a, b] = c.get();
        c.set([a.wrapping_add(1), b.wrapping_add(n as u64)])
    });
}
struct CounterAlloc;
unsafe impl GlobalAlloc for CounterAlloc {
    unsafe fn alloc(&self, l: Layout) -> *mut u8 {
        account(l.size());
        System.alloc(l)
    }
    unsafe fn alloc_zeroed(&self, l: Layout) -> *mut u8 {
        account(l.size());
        System.alloc_zeroed(l)
    }
    unsafe fn dealloc(&self, p: *mut u8, l: Layout) {
        System.dealloc(p, l)
    }
    unsafe fn realloc(&self, p: *mut u8, l: Layout, n: usize) -> *mut u8 {
        account(n);
        System.realloc(p, l, n)
    }
}
#[global_allocator]
static COUNTING: CounterAlloc = CounterAlloc;
