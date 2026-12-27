include!(concat!(env!("OUT_DIR"), "/core.rs"));
#[cfg(test)]
mod checks {
    use super::*;
    #[test]
    fn deterministic_prefix_ends_before_the_new_hand() {
        let mut g = Game {
            enemy: 103,
            n: 2,
            ..Default::default()
        };
        g.cards[0] = Card {
            kind: 0,
            energy: 1,
            hit: 6,
            target: 1,
            ..Default::default()
        };
        g.cards[1] = Card {
            kind: 1,
            energy: 1,
            block: 5,
            ..Default::default()
        };
        let mut s = State::default();
        s.h = one(0) + one(1);
        s.b = 4 * one(0) + 3 * one(1);
        s.x[0] = 24;
        s.x[12] = 1;
        s.x[18] = 3;
        let (m, c) = advance(&g, s, &[5, 0], true);
        assert!(m.turn && m.draw == 5 && c == 3);
        let (d, rows) = branches(&g, m, true);
        assert_eq!(d, 21);
        assert_eq!(rows.iter().map(|r| r.1).sum::<u64>(), d);
        assert!(std::panic::catch_unwind(|| advance(&g, s, &[5, 0, 1], true)).is_err());
    }
    #[test]
    fn individual_edits_can_be_strictly_worse() {
        let c = |a: bool, b: bool| {
            let price = |found: bool| {
                let second = found && b;
                5 * (i32::from(a) + i32::from(second)) + if a && second { 0 } else { 18 }
            };
            3 * price(true) + 2 * price(false)
        };
        assert_eq!(
            [
                c(false, false),
                c(true, false),
                c(false, true),
                c(true, true)
            ],
            [90, 115, 105, 76]
        )
    }
}
fn trace_step(p: &Plan, id: usize, n: usize, start: Instant) {
    println!(
        "snap {n} {} {} {} {id} {}",
        p.work,
        p.rows,
        p.arena[id].upper,
        start.elapsed().as_nanos()
    );
}
fn main() {
    for line in io::stdin().lock().lines() {
        let text = line.unwrap();
        if let Some(cmd) = text.strip_prefix("stop ") {
            solve(cmd);
            continue;
        }
        let mut words = text.split_whitespace();
        let mode = words.next().unwrap();
        let g = load_game(&mut words);
        g.check_table(SCHEMA).unwrap();
        let s = read_state(&mut words);
        match mode {
            "exact" => proposals::exact9(&g, s, &mut words),
            "online" => proposals::online9(&g, s, &mut words),
            _ => panic!("unknown request"),
        }
        assert!(words.next().is_none());
        println!("end");
        io::stdout().flush().unwrap();
    }
}
