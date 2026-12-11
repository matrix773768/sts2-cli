use serde::Serialize;
use serde_json::{Value,json};
use std::sync::OnceLock;

#[link(name="kernel32")]
unsafe extern "system" {
    fn GetCurrentThread() -> isize;
    fn QueryThreadCycleTime(thread:isize,cycles:*mut u64)->i32;
}

pub fn cycles() -> u64 {
    let mut cycles=0;
    assert_ne!(unsafe {QueryThreadCycleTime(GetCurrentThread(),&mut cycles)},0);
    cycles
}

pub fn queue_enabled() -> bool {
    static SETTING:OnceLock<bool>=OnceLock::new();
    *SETTING.get_or_init(||std::env::var("TP71_QUEUE").as_deref()==Ok("1"))
}

pub fn trace_enabled() -> bool {
    static SETTING:OnceLock<bool>=OnceLock::new();
    *SETTING.get_or_init(||std::env::var("TP71_TRACE").as_deref()==Ok("1"))
}

#[derive(Default,Serialize)]
pub struct SearchTrace {
    // Rows align with the frozen prefixes and admitted endpoint arrays.
    pub barrier_at:Vec<usize>,
    pub admitted_at:Vec<usize>,
    pub duplicate_at:Vec<usize>,
}

pub fn root(step:usize, board:impl Serialize, mask:Option<usize>, search:SearchTrace,
    cpu_ns:u64, cycles:u64, encodes:u64, forwards:u64)->Value {
    json!({"step":step,"board":board,"mask":mask,"search":search,"cpu_ns":cpu_ns,
        "thread_cycles":cycles,"branch_encodes":encodes,"branch_forwards":forwards})
}
