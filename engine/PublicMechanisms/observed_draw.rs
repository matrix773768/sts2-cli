use std::cell::{Cell, RefCell};
use sts2_core::CombatState;
thread_local! {
    static ARMED: Cell<bool> = const {Cell::new(false)};
    static BEFORE: RefCell<Option<CombatState>> = const {RefCell::new(None)};
}
pub fn start() { BEFORE.with(|s| s.replace(None)); ARMED.with(|a|a.set(true)); }
pub fn take()->Option<CombatState>{ ARMED.with(|a|a.set(false)); BEFORE.with(|s|s.take()) }
pub fn observe(s:&CombatState){if ARMED.with(|a|a.replace(false)){ BEFORE.with(|b|b.replace(Some(s.clone()))); }}
