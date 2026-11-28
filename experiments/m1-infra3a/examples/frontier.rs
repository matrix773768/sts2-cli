use infra3a::belief::public_root;
use std::{hint::black_box, time::Instant};
fn main() {
    let root = public_root();
    let menu = root.legal();
    let draws: Vec<_> = menu
        .iter()
        .enumerate()
        .filter(|(_, a)| matches!(a, sts2_core::Action::PlayCard { hand_index: 3, .. }))
        .map(|(i, _)| i)
        .collect();
    let start = Instant::now();
    let mut children = 0usize;
    let mut unresolved = 0;
    let mut physical = 0;
    let repeats = 100;
    for _ in 0..repeats {
        for edge in black_box(root.expand_many()) {
            children += edge.children.len();
            unresolved += edge.unresolved;
            physical += edge.denominator - edge.unresolved;
        }
    }
    let full_ns = start.elapsed().as_nanos();
    let start = Instant::now();
    let mut outcomes = 0;
    for i in 0..repeats {
        for index in &draws {
            let edge = root.expand(*index);
            assert!(edge.sample(i as u64).is_some());
            outcomes += edge.children.len();
        }
    }
    println!(
        "{}",
        serde_json::json!({"repeats":repeats,"all_logical":repeats*menu.len(),"all_outcomes":children,
        "all_physical":physical,"unresolved_world_slots":unresolved,"all_ns":full_ns as u64,
        "draw_logical":repeats*draws.len(),"draw_outcomes":outcomes,"draw_ns":start.elapsed().as_nanos() as u64})
    );
}
