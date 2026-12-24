//! Only read already materialized frames. Local opaque IDs never leave the derivation process.
use super::{Driver,View};
use serde_json::{json,Value};
use std::cell::RefCell;
thread_local! {
    static ACTIVE: RefCell<Option<Vec<Value>>> = const { RefCell::new(None) };
}
pub(super) fn open(active:bool) {
    if active { ACTIVE.with(|x| *x.borrow_mut()=Some(Vec::new())); }
}
pub(super) fn add(f:impl FnOnce()->Value) {
    ACTIVE.with(|x| if let Some(v)=x.borrow_mut().as_mut() { v.push(f()); });
}
pub(super) fn take()->Option<Vec<Value>> { ACTIVE.with(|x| x.borrow_mut().take()) }
pub(super) fn frame(v:View,d:&Driver)->Value {
    let ids=d.environment().por_identity();
    json!({"board":v.combat,"menu":v.menu.iter().map(|x|format!("{x:?}")).collect::<Vec<_>>(),
      "mask":v.masked,"instances":ids.0.iter().map(|x|format!("{x:?}")).collect::<Vec<_>>(),
      "enemies":ids.1.iter().map(|x|format!("{x:?}")).collect::<Vec<_>>()})
}
