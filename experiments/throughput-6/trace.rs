//! Diagnostic timestamps on the same Windows QPC clock as the direct host.
use serde::Serialize;
use std::sync::OnceLock;

#[link(name = "kernel32")]
unsafe extern "system" {
    fn QueryPerformanceCounter(value: *mut i64) -> i32;
}

pub fn now() -> i64 {
    static TRACE: OnceLock<bool> = OnceLock::new();
    if !*TRACE.get_or_init(|| std::env::var_os("TP6_TRACE").is_some()) {
        return 0;
    }
    let mut time = 0;
    assert_ne!(unsafe { QueryPerformanceCounter(&mut time) }, 0);
    time
}

#[derive(Default, Serialize)]
pub struct Lookup {
    pub sequence: u32,
    pub request_ready: i64,
    pub queued: i64,
    pub send_start: i64,
    pub reply_received: i64,
    pub resume_queued: i64,
    pub resumed: i64,
}
