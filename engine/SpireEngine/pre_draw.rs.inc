if state.round > 1 && ENGINE_PAUSE.with(|flag| flag.get()) {
        ENGINE_DRAW.with(|slot| slot.set(Some((draw_count, side_fired))));
        return StepResult::PendingChoice;
    }
    engine_resume_draw(state, draw_count, side_fired)
}

thread_local! {
    static ENGINE_PAUSE: std::cell::Cell<bool> = const { std::cell::Cell::new(false) };
    static ENGINE_DRAW: std::cell::Cell<Option<(i32, bool)>> = const { std::cell::Cell::new(None) };
}

/// Scope suspension to one synchronous search edge. The true run never enters this scope.
pub fn engine_step(state: &mut CombatState, action: crate::Action) -> (StepResult, Option<(i32, bool)>) {
    struct Reset;
    impl Drop for Reset {
        fn drop(&mut self) {
            ENGINE_PAUSE.with(|flag| flag.set(false));
            ENGINE_DRAW.with(|slot| slot.set(None));
        }
    }
    assert!(!ENGINE_PAUSE.with(|flag| flag.replace(true)));
    let _reset = Reset;
    let result = crate::apply(state, action);
    (result, ENGINE_DRAW.with(|slot| slot.take()))
}

pub fn engine_resume_draw(state: &mut CombatState, draw_count: i32, side_fired: bool) -> StepResult {
