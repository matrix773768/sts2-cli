use std::collections::BTreeMap;
use sts2_core::{blindfold::blindfold_root, cards, run_rng_set::RunRngSet, CardUid, CombatState};

fn uid(n: u32) -> CardUid {
    CardUid::new(n).unwrap()
}

fn main() {
    let mut root = CombatState::default();
    root.player.draw = [5, 3, 1, 4, 2].into_iter().map(uid).collect();
    root.player.hand = [8, 7].into_iter().map(uid).collect();
    cards::pin_top(&mut root.player, uid(5));
    cards::pin_bottom(&mut root.player, uid(2));
    let mut other = root.clone();
    other.player.draw.swap(1, 3);
    let mut histogram = BTreeMap::new();
    for key in 0..256 {
        let mut a = root.clone();
        let mut b = other.clone();
        for world in [&mut a, &mut b] {
            world.run_rng = RunRngSet::new_for(world.game_version, key);
            blindfold_root(world, key);
            assert_eq!(world.player.hand, root.player.hand);
            assert_eq!(world.player.pinned_top, root.player.pinned_top);
            assert_eq!(world.player.pinned_bottom, root.player.pinned_bottom);
            assert_eq!(world.player.draw[0], uid(5));
            assert_eq!(world.player.draw[4], uid(2));
            let mut middle = world.player.draw[1..4].to_vec();
            middle.sort_unstable();
            assert_eq!(middle, [uid(1),uid(3),uid(4)]);
        }
        assert_eq!(a.player.draw,b.player.draw);
        *histogram.entry(a.player.draw[1..4].to_vec()).or_insert(0) += 1;
    }
    assert_eq!(histogram.len(),6);
    println!("256 paired keys, unchanged hand, top and bottom, all six middle permutations: {histogram:?}");
}
