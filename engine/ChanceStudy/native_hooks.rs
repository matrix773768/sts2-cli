// Native short rollouts throw only at the REP-12 pre-setup, pre-draw marker.
// The caller handles this payload outside the action, without resuming it.
struct ChanceBoundary(Value);

fn chance_endpoint(state: &sts2_core::CombatState, marker: i32, _: bool) {
    if marker == -12 {
        std::panic::resume_unwind(Box::new(ChanceBoundary(
            json!(spire_engine::public::boundary_board(state))
        )));
    }
}

// Engineering-only audit. A blind speculative copy reports the first blocker
// on this action; the physical action below runs with no speculative flags.
fn classify_chance(root: &Driver, native: usize) -> &'static str {
    let mut branch = Driver::from_environment(root.environment().search_copy(129));
    let before = branch.observe();
    let Some(local) = (0..before.view().menu.len()).find(|&i| before.native_index(i) == Some(native))
        else { return "illegal"; };
    sts2_core::combat_loop::REP9B_PRE_DRAW.with(|tap|tap.set(Some(chance_endpoint)));
    sts2_core::REP12_OPEN.with(|flag|flag.set(true));
    sts2_core::REP12_SPECULATIVE.with(|flag|flag.set(true));
    let moved = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| branch.step(&before,local)));
    sts2_core::REP12_SPECULATIVE.with(|flag|flag.set(false));
    sts2_core::REP12_OPEN.with(|flag|flag.set(false));
    sts2_core::combat_loop::REP9B_PRE_DRAW.with(|tap|tap.set(None));
    sts2_core::REP12_KNOWN.with(|count|count.replace(0));
    match moved {
        Err(error) if error.is::<ChanceBoundary>() => "C",
        Err(error) if error.is::<sts2_core::OpenSettled>() => "terminal",
        Err(error) => match error.downcast_ref::<&str>() {
            Some(&"rep12-draw") => "unknown_draw",
            Some(&"rep12-chance") => "mechanism_rng",
            _ => "exception",
        },
        Ok(Ok(_)) => "deterministic",
        Ok(Err(_)) => "native_error",
    }
}
