//! Terminal-only version used by the opt-in REP-9B collector.
use crate::environment::Environment;

pub fn progress(env: &Environment, encounter: &str, initial_bar: i32, old: f32) -> f32 {
    use sts2_core::MonsterKind::{TestSubject, WaterfallGiant};
    let state = env.rm.combat.as_ref().expect("terminal combat");
    let value = match encounter {
        "TEST_SUBJECT_BOSS" => {
            let boss = state.creatures.iter().find(|c| c.species == Some(TestSubject)).unwrap();
            let second = sts2_core::monsters::test_subject::second_form_hp(state.ascension);
            let third = sts2_core::monsters::test_subject::third_form_hp(state.ascension);
            let first = initial_bar;
            assert!(first > 0);
            let cleared = match boss.max_hp {
                m if m == second => first,
                m if m == third => first + second,
                m if m == first => 0,
                m => panic!("unrecognized Test Subject HP bar {m}"),
            };
            (cleared + boss.max_hp - boss.current_hp.clamp(0,boss.max_hp)) as f32 /
                (first + second + third) as f32
        }
        "WATERFALL_GIANT_BOSS" if state.creatures.iter().any(|c|
            c.species == Some(WaterfallGiant) && c.max_hp == 999_999_999) => 1.,
        _ => old,
    };
    value.clamp(0.,1.)
}
