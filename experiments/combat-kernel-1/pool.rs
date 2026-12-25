// Research executable only. No object, length or reference survives deallocation.
// Every allocated block originates at System with the exact requested Layout.
// No rounding, cross-thread sharing, speculative field reuse or allocator substitution
// for realloc. TLS has a const initializer and no destructor or allocator calls.
struct KernelFreeList;
type Slot = std::cell::Cell<(*mut u8, u16)>;
thread_local! {
    static ENABLED:std::cell::Cell<bool>=const{std::cell::Cell::new(false)};
    static SLOTS:[Slot;1024]=const{[const{std::cell::Cell::new((std::ptr::null_mut(),0))};1024]};
}
fn reuse(on: bool) {
    ENABLED.with(|e| e.set(on))
}
#[inline]
fn bin(l: Layout) -> Option<(usize, u16)> {
    let n = l.size();
    if !(8..=1024).contains(&n) || l.align() > 8 || !ENABLED.try_with(|e| e.get()).unwrap_or(false)
    {
        return None;
    }
    let (key, cap) = if n <= 128 {
        (n - 1, 64)
    } else if n % 8 == 0 {
        (128 + n / 8 - 1, 12)
    } else {
        return None;
    };
    Some((key * 4 + l.align().trailing_zeros() as usize, cap))
}
// SAFETY: Only the deallocated region itself is used for the next pointer.
// A size of at least eight bytes and unaligned access suffice on this x64 build.
// Cells are disjoint by (size,alignment) and thread, and neither closure allocates.
// A popped block is unlinked before returning. Allocated pointers and live Rust
// objects are never retained. Untaken raw blocks are bounded until process exit.
unsafe impl GlobalAlloc for KernelFreeList {
    unsafe fn alloc(&self, l: Layout) -> *mut u8 {
        if let Some((i, _)) = bin(l) {
            let p = SLOTS
                .try_with(|s| {
                    let (p, n) = s[i].get();
                    if n > 0 {
                        let next = std::ptr::read_unaligned(p.cast::<*mut u8>());
                        s[i].set((next, n - 1));
                    }
                    p
                })
                .unwrap_or(std::ptr::null_mut());
            if !p.is_null() {
                return p;
            }
        }
        System.alloc(l)
    }
    unsafe fn dealloc(&self, p: *mut u8, l: Layout) {
        if let Some((i, cap)) = bin(l) {
            if SLOTS
                .try_with(|s| {
                    let (old, n) = s[i].get();
                    if n >= cap {
                        return false;
                    }
                    std::ptr::write_unaligned(p.cast::<*mut u8>(), old);
                    s[i].set((p, n + 1));
                    true
                })
                .unwrap_or(false)
            {
                return;
            }
        }
        System.dealloc(p, l)
    }
    unsafe fn alloc_zeroed(&self, l: Layout) -> *mut u8 {
        System.alloc_zeroed(l)
    }
    unsafe fn realloc(&self, p: *mut u8, l: Layout, n: usize) -> *mut u8 {
        System.realloc(p, l, n)
    }
}
#[global_allocator]
static ALLOCATOR: KernelFreeList = KernelFreeList;
