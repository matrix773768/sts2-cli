//! Independent synthetic curriculum. No panel seed, deck, move or outcome enters this path.
fn opening(r: &mut Stream) -> (Game, State) {
    let (mut g, mut s) = template(r);
    let (enemy, n, hp) = [
        (100, 1, 50),
        (101, 1, 50),
        (102, 1, 65),
        (103, 1, 64),
        (104, 1, 66),
        (105, 3, 24),
        (107, 3, 29),
        (110, 2, 39),
        (111, 1, 51),
        (112, 1, 68),
        (114, 2, 38),
        (115, 3, 28),
        (116, 2, 42),
        (118, 1, 77),
        (124, 2, 36),
        (125, 1, 66),
        (126, 1, 65),
        (127, 3, 29),
    ][r.below(18) as usize];
    g.enemy = enemy;
    s.x = [0; KEYS];
    s.x[18] = 3;
    s.x[12] = match enemy {
        111 | 118 | 124 | 126 => 0,
        _ => r.below(3) as u8,
    };
    for j in 0..n {
        s.x[j] = hp / 2 + r.below(hp as u64) as u8;
        if r.below(6) == 0 {
            s.x[6 + j] = 2
        }
    }
    if r.below(3) == 0 {
        s.x[17] = 1 + r.below(4) as u8;
    }
    if r.below(7) == 0 {
        s.x[15] = 1;
    }
    // Fog's token can populate Dazed in the discard pile. Reserve legal status slots.
    g.n = 9;
    g.cards[7] = Card {
        kind: 33,
        ..Default::default()
    };
    g.cards[8] = Card {
        kind: 25,
        energy: 1,
        ..Default::default()
    };
    g.cards[5] = Card {
        kind: 6,
        up: 0,
        energy: 1,
        hit: 9,
        block: 0,
        target: 1,
    };
    g.cards[6] = Card {
        kind: 12,
        up: 0,
        energy: 1,
        hit: 5,
        block: 0,
        target: 1,
    };
    for k in 5..7 {
        if r.below(4) != 0 {
            if r.below(2) == 0 {
                s.h += one(k)
            } else {
                s.b += one(k)
            }
        }
    }
    g.check_table(SCHEMA).unwrap();
    (g, s)
}
fn parent_features(g: &Game, s: State) -> Feature {
    let m = Move {
        state: s,
        draw: 0,
        after: TYPES,
        intents: 0,
        turn: false,
        cost: 0,
    };
    numeric(g, m, read_acc(g, &s, seed_mem(&s), true))
}
fn examples(n: u64, salt: u64, file: &str, reps: u64) {
    use std::io::BufWriter;
    let mut dest = BufWriter::new(std::fs::File::create_new(file).unwrap());
    let mut r = stream(0, salt, 0);
    let (mut rows, mut cuts) = (0, 0);
    for id in 0..n {
        let (g, s) = opening(&mut r);
        let ctx = begin(&g, &s);
        let mut p = Propose::new(&g, s);
        let mut state = s;
        let mut cache = HashMap::<State, Front>::default();
        for phase in 0..3 {
            let Some(menu) = inventory(&mut p, state, 3, 180) else {
                break;
            };
            let parent = parent_features(&g, state);
            let ticket = r.word();
            let mut set = Vec::new();
            for f in menu.iter().copied().filter(|f| !f.m.state.won()) {
                let mut x = numeric(&g, f.m, read_acc(&g, &f.m.state, f.carry, true));
                x[..40].copy_from_slice(&ctx);
                let mut total = 0;
                let mut ok = true;
                for i in 0..reps {
                    let mut rng = stream(i, ticket, 12);
                    let mut t = draw(&g, f.m, &mut p.w, &mut rng);
                    // Unbounded HP curriculum only. Retire long artificial episodes before
                    // a growing attack could overflow the engine's per-hit / turn byte.
                    for _ in 0..32 {
                        if t.won() {
                            break;
                        }
                        if t.x[12] > 12 || telegraph(&g, &t).0 > 145 {
                            break;
                        }
                        let q = if let Some(&q) = cache.get(&t) {
                            q
                        } else {
                            let Some(q) = cheap10(&mut p, t) else { break };
                            cache.insert(t, q);
                            q
                        };
                        total += q.spent;
                        t = draw(&g, q.m, &mut p.w, &mut rng);
                    }
                    if !t.won() {
                        ok = false;
                        cuts += 1;
                        break;
                    }
                }
                if ok {
                    set.push((x, f.spent, total as f32 / reps as f32))
                }
            }
            for (x, fee, y) in set {
                for v in [id as f32, phase as f32, fee as f32, y]
                    .iter()
                    .chain(&parent[341..])
                    .chain(&x)
                {
                    dest.write_all(&v.to_le_bytes()).unwrap();
                }
                rows += 1;
            }
            let next = menu[r.below(menu.len() as u64) as usize];
            state = draw(&g, next.m, &mut p.w, &mut r);
            if state.won() {
                break;
            }
        }
    }
    dest.flush().unwrap();
    println!("S {n} {rows} {cuts}");
}
