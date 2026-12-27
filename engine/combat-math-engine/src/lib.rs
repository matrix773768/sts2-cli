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
mod arrows;
pub use arrows::*;
mod afflictions;
pub use afflictions::*;
mod orbs;
pub use orbs::*;
mod cards8;
pub use cards8::*;
mod health;
pub use health::*;
mod relics;
pub use relics::*;
mod position;
pub use position::*;
mod enemies;
/// Current public attack pattern before reactions. Not an estimate of the
/// next intent and not a substitute for resolving end_turn in the rules.
pub fn telegraph(g: &Game, s: &State) -> (u16, u16) {
    let mut sum = 0;
    for j in 0..if g.enemy == SWARM { 5 } else { 4 } {
        let (d, h) = intent_damage(g.enemy, *s, j);
        sum += u16::from(d) * u16::from(h);
    }
    (sum, armor(&s.x))
}
pub(crate) use enemies::*;
mod menu;
pub use menu::*;
mod instances;
pub(crate) use instances::*;
mod actions;
pub use actions::*;
mod redraw;
pub use redraw::*;
mod thicket;
pub use thicket::*;
mod swarm;
pub use swarm::*;
mod effects;
pub use effects::can_collect;
pub(crate) use effects::*;
mod items;
pub(crate) use items::*;
pub use items::{bind_potions, SECOND_POTION};
mod listeners;
pub(crate) use listeners::*;
mod tickets;
pub use tickets::*;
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
mod relic_tests;
#[cfg(test)]
mod tests;
