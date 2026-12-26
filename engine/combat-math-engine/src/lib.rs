//! Integer combat transitions over a compact public state. No assets or I/O.
#![no_std]
#![forbid(unsafe_code)]
extern crate alloc;
#[cfg(feature = "meter")]
extern crate std;
use alloc::{vec, vec::Vec};
mod arithmetic;
pub(crate) use arithmetic::*;
mod powers;
pub use powers::*;
mod generation;
pub use generation::*;
mod position;
pub use position::*;
mod enemies;
pub(crate) use enemies::*;
mod menu;
pub use menu::*;
mod actions;
pub use actions::*;
mod effects;
pub(crate) use effects::*;
mod items;
pub(crate) use items::*;
pub use items::{bind_potions, SECOND_POTION};
mod listeners;
pub(crate) use listeners::*;
mod dealing;
pub use dealing::*;
mod chance;
pub use chance::*;
mod forced;
pub use forced::*;
mod fast;
pub use fast::*;
mod programs;
pub(crate) use programs::*;
mod events;
pub use events::*;
mod meter;
pub use meter::*;
mod api;
pub use api::*;

#[cfg(test)]
mod tests;
