use combat_math_engine::*;
use core::mem::size_of;

fn main() -> Result<(), Fault> {
    let mut g = Game {
        enemy: 7,
        n: 2,
        ..Game::default()
    };
    g.cards[0] = Card {
        kind: 28,
        ..Default::default()
    };
    g.cards[1] = Card {
        kind: 43,
        energy: 1,
        hit: 3,
        target: 3,
        ..Default::default()
    };
    let start = g.start(SCHEMA, one(0) + one(1), 0, [3, 12, 0], 50, 12)?;
    let armed = start.play(1)?;
    let pending = armed.play(5)?;
    assert_eq!(pending.boundary(), Boundary::Chance);
    assert!(pending.menu().is_empty());
    let shot = pending.shots()?;
    let left = shot.resolve(0)?;
    assert_eq!((left.targets(), left.remaining()), (2, 2));
    let resumed = left.resolve(1)?.resolve(1)?.finish()?;
    let (den, rows) = pending.outcomes()?;
    let mut projected = Vec::new();
    for (child, n) in rows {
        let s = child.state()?;
        assert_eq!((s.x[18], s.x[19], s.r), (2, 3, one(0) + one(1)));
        projected.push((s.x[0], s.x[1], n));
        println!(
            "{:?} hp={:?} energy={} guard={} mass={n}/{den}",
            child.boundary(),
            &s.x[..2],
            s.x[18],
            s.x[19]
        );
    }
    projected.sort();
    assert_eq!(projected, [(0, 6, 189), (3, 3, 27)]);
    assert_eq!(&resumed.x[..2], &[0, 6]);
    println!(
        "state={} move={} snapshot={} shot={} game={}",
        size_of::<State>(),
        size_of::<Move>(),
        size_of::<Snapshot>(),
        size_of::<Shot>(),
        size_of::<Game>()
    );
    Ok(())
}
