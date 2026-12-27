//! Optional per-thread diagnostics. These counts are never read by the rules.
use crate::Card;
#[repr(usize)]
#[derive(Clone, Copy)]
pub enum Event {
    Played,
    Hit,
    RandomHit,
    EnemyDeath,
    AllyReaction,
    AutoPlay,
    ResumeChoice,
    Distribution,
    End,
    ForcedResume,
    Install,
    Retort,
    Double,
    ExhaustDraw,
    Retrieve,
    CopyAttack,
}
#[cfg(feature = "meter")]
std::thread_local! {
    static CARDS:core::cell::RefCell<[u64;512]>=const{core::cell::RefCell::new([0;512])};
    static STATS:core::cell::Cell<[u64;16]>=const{core::cell::Cell::new([0;16])};
}
#[cfg(feature = "meter")]
pub fn reset_meter() {
    CARDS.with(|x| x.borrow_mut().fill(0));
    STATS.with(|x| x.set([0; 16]));
}
#[cfg(feature = "meter")]
pub fn recipe_counts() -> [u64; 512] {
    CARDS.with(|x| *x.borrow())
}
#[cfg(feature = "meter")]
pub fn event_counts() -> [u64; 16] {
    STATS.with(|x| x.get())
}
#[inline]
pub(crate) fn event(_k: Event) {
    #[cfg(feature = "meter")]
    STATS.with(|cell| {
        let mut a = cell.get();
        a[_k as usize] += 1;
        cell.set(a)
    });
}
#[inline]
pub(crate) fn count_recipe(_c: Card) {
    #[cfg(feature = "meter")]
    CARDS.with(|v| v.borrow_mut()[2 * _c.kind as usize + _c.up as usize] += 1);
}
