use crate::policy::public_board;
use serde_json::{json, Value};
use std::{hint::black_box, time::Instant};
use sts2_core::{
    apply, legal_actions,
    run_manager::{Phase, RunAction, RunManager},
    Action, CombatState,
};

/// Internal hypothesis; the policy only sees public_board and the menu.
#[derive(Clone)]
pub struct SampleNode(CombatState);
impl SampleNode {
    pub fn root(s: &CombatState, public_seed: u64) -> Self {
        let mut sim = s.clone();
        sts2_core::blindfold::blindfold_root(&mut sim, public_seed);
        Self(sim)
    }
    pub fn legal(&self) -> Vec<Action> {
        legal_actions(&self.0).into_vec()
    }
    pub fn expand(&self, action: Action) -> Self {
        let mut child = self.clone();
        let result = apply(&mut child.0, action);
        assert!(!matches!(
            result,
            sts2_core::StepResult::IllegalPlay | sts2_core::StepResult::InvalidTarget
        ));
        child
    }
    pub fn observe(&self) -> Value {
        public_board(&self.0)
    }
}
pub fn map_fork(rm: &RunManager, menu: &[RunAction]) -> Value {
    let origin = (
        rm.run_state.total_floor,
        rm.run_state.current_hp,
        rm.get_available_actions(),
    );
    let mut paths = Vec::new();
    for action in [menu[0], menu[1], menu[0]] {
        let mut child = rm.clone();
        let mut a = action;
        for _ in 0..80 {
            let result = child.take_action(a);
            assert!(matches!(
                result,
                sts2_core::run_manager::ActionResult::Advanced
                    | sts2_core::run_manager::ActionResult::RunOver
            ));
            if child.phase() == Phase::Combat || child.is_over() {
                break;
            }
            child.bind_pending_event();
            let m = child.get_available_actions();
            if m.is_empty() {
                break;
            }
            a = m[crate::policy::choose("B", &crate::policy::observe(&child, &m), 0).0];
        }
        paths.push(json!([
            format!("{action:?}"),
            child.run_state.total_floor,
            child.combat.as_ref().map(public_board)
        ]));
    }
    assert_eq!(paths[0], paths[2]);
    assert_eq!(
        origin,
        (
            rm.run_state.total_floor,
            rm.run_state.current_hp,
            rm.get_available_actions()
        )
    );
    json!({"map_paths":paths})
}
fn times(mut run: impl FnMut()) -> [u64; 2] {
    let mut v = Vec::new();
    for _ in 0..31 {
        let t = Instant::now();
        for _ in 0..32 {
            run();
        }
        v.push(t.elapsed().as_nanos() as u64 / 32);
    }
    v.sort_unstable();
    [v[15], v[29]]
}
fn clone_and_drop<T: Clone>(source: &T) -> [[u64; 2]; 2] {
    let mut copies = Vec::with_capacity(16);
    let mut clone = Vec::new();
    let mut release = Vec::new();
    for _ in 0..31 {
        let t = Instant::now();
        for _ in 0..16 {
            copies.push(black_box(source).clone());
        }
        clone.push(t.elapsed().as_nanos() as u64 / 16);
        let t = Instant::now();
        black_box(&mut copies).clear();
        release.push(t.elapsed().as_nanos() as u64 / 16);
    }
    clone.sort_unstable();
    release.sort_unstable();
    [[clone[15], clone[29]], [release[15], release[29]]]
}
pub fn measure(rm: &RunManager) -> Value {
    let s = rm.combat.as_ref().unwrap();
    let root = SampleNode::root(s, 301);
    let board = root.observe();
    let actions = root.legal();
    let a = actions
        .iter()
        .find(|a| matches!(a, Action::PlayCard { .. }))
        .unwrap_or(&actions[0])
        .clone();
    let child = root.expand(a.clone());
    let replies = child.legal();
    let mut direct = 0;
    let mut replay = 0;
    for b in &replies {
        let x = child.expand(b.clone()).observe();
        direct += 1;
        let y = root.expand(a.clone()).expand(b.clone()).observe();
        replay += 2;
        assert_eq!(x, y);
    }
    assert_eq!(board, root.observe());
    let mut changed = s.clone();
    if changed.player.pinned_top.is_empty() && changed.player.pinned_bottom.is_empty() {
        changed.player.draw.reverse();
    }
    changed.rng = sts2_core::dotnet_rng::Rng::new(999);
    changed.run_rng.reseed_combat_streams(999, 8);
    let mut variant = rm.clone();
    variant.combat = Some(changed.clone());
    variant.run_state.generated_rooms.reverse();
    variant.run_state.pending_rewards.clear();
    variant.run_state.rng.reseed_combat_streams(189, 3);
    let menu = rm.get_available_actions();
    assert_eq!(menu, variant.get_available_actions());
    let factual = crate::policy::observe(rm, &menu);
    let alternative = crate::policy::observe(&variant, &menu);
    assert_eq!(factual, alternative);
    for mode in ["A", "B", "C"] {
        assert_eq!(
            crate::policy::choose(mode, &factual, 5),
            crate::policy::choose(mode, &alternative, 5)
        );
    }
    for seed in 0..16 {
        let left = SampleNode::root(s, seed);
        let right = SampleNode::root(&changed, seed);
        for action in &actions {
            assert_eq!(
                left.expand(action.clone()).observe(),
                right.expand(action.clone()).observe()
            );
        }
    }
    let other = SampleNode::root(&changed, 301);
    assert_eq!(other.legal(), actions);
    for b in &actions {
        assert_eq!(
            root.expand(b.clone()).observe(),
            other.expand(b.clone()).observe()
        );
    }
    let direct_ns = times(|| {
        let p = root.expand(a.clone());
        for b in &replies {
            black_box(p.expand(b.clone()));
        }
    });
    let replay_ns = times(|| {
        for b in &replies {
            black_box(root.expand(a.clone()).expand(b.clone()));
        }
    });
    let mut scratch = s.clone();
    let restore = times(|| {
        scratch.clone_from(s);
        black_box(&scratch);
    });
    let mut rv = rm.clone();
    let run_restore = times(|| {
        rv.clone_from(rm);
        black_box(&rv);
    });
    #[cfg(feature = "meter")]
    let allocations = json!({"combat":crate::meter::allocated(||s.clone()),"run":crate::meter::allocated(||rm.clone())});
    #[cfg(not(feature = "meter"))]
    let allocations = Value::Null;
    json!({"combat_split_clone_drop_ns":clone_and_drop(s),"run_split_clone_drop_ns":clone_and_drop(rm),"paired_search_seeds":16,"restore_ns":restore,"run_restore_ns":run_restore,"alloc_count_bytes":allocations,"act":rm.run_state.act_index,"deck":rm.run_state.master_deck.len(),"floor":rm.run_state.total_floor,"root_actions":actions.len(),"reply_count":replies.len(),"direct_calls":direct+1,"replay_calls":replay,"direct_ns":direct_ns,"replay_ns":replay_ns,"combat_clone_drop_ns":times(||{black_box(s.clone());}),"run_clone_drop_ns":times(||{black_box(rm.clone());}),"observe_ns":times(||{black_box(public_board(s));}),"heuristic_hash_ns":times(||{black_box(sts2_core::hashing::search_hash(s));}),"combat_inline_bytes":std::mem::size_of_val(s),"run_inline_bytes":std::mem::size_of_val(rm)})
}

pub fn action_cost(
    rm: &RunManager,
    menu: &[RunAction],
    idx: usize,
    bins: &mut std::collections::BTreeMap<String, Vec<u64>>,
) {
    let a = menu[idx];
    let label = match (a, rm.combat.as_ref()) {
        (RunAction::PlayCard { hand_idx, .. }, Some(s)) => format!(
            "card/{:?}",
            sts2_core::card_by_uid(&s.cards, s.player.hand[hand_idx])
                .unwrap()
                .card_id
        ),
        _ => format!("{a:?}").split([' ', '{']).next().unwrap().into(),
    };
    for level in 0..3 {
        let mut copy = rm.clone();
        let t = Instant::now();
        if level > 0 {
            let m = copy.get_available_actions();
            assert_eq!(m[idx], a);
            if level == 2 {
                black_box(crate::policy::observe(&copy, &m));
                if copy.phase() == Phase::Combat {
                    black_box(public_board(copy.combat.as_ref().unwrap()));
                }
            }
        }
        black_box(copy.take_action(a));
        let dt = t.elapsed().as_nanos() as u64;
        bins.entry(format!("{level}/{label}")).or_default().push(dt);
    }
}
