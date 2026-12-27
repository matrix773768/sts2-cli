#![allow(dead_code)]
use combat_math_engine::*;
use std::{
    collections::HashMap as Map,
    io::{self, BufRead, Write},
    time::Instant,
};
include!(concat!(env!("OUT_DIR"), "/wire.rs"));
mod solver {
    include!(concat!(env!("OUT_DIR"), "/proposals.rs"));
    include!("../src/features.rs");
    include!("../src/search.rs");
    fn extra(t: &mut Data10, s: State, mut list: Vec<Front>, flag: bool) -> Vec<Front> {
        let mut p = Pool10::new(t.p.game, s);
        p.extend(6, &[]);
        let mut z = Measure {
            initial: list.len(),
            initial_ends: p.ends.len(),
            ..Default::default()
        };
        let sig = t.signals(&list, 0, 3, 0x441339);
        let n = list.len();
        expand10(
            &mut p,
            &mut list,
            n + 1,
            60,
            if flag { &sig } else { &[] },
            &mut z,
        );
        list
    }
    fn locate(menu: &[Front], a: Front) -> usize {
        menu.iter()
            .position(|f| f.len == a.len && f.path == a.path)
            .unwrap()
    }
    pub(super) fn inspect(g: &Game, s: State, x: &mut Tokens) {
        let cfg = Params::read(x);
        let root = readmenu(g, s, x);
        let net = Net::default();
        let mut a = Data10::new(g, s, &net, cfg);
        let mut b = Data10::new(g, s, &net, Params { model: 4, ..cfg });
        let mut seen = HashMap::<State, usize>::default();
        for (k, &r) in root.iter().enumerate() {
            for ticket in 0..cfg.n {
                let mut rng = stream(ticket as u64, cfg.salt, 12);
                let mut f = r;
                for _ in 0..64 {
                    let z = a.reveal(f, &mut rng);
                    if z.won() {
                        break;
                    }
                    if let Some(&id) = seen.get(&z) {
                        println!("R {k} {ticket} {id}");
                        break;
                    }
                    let menu = inventory(&mut a.p, z, cfg.width - 1, 180).unwrap();
                    if menu.len() <= 1 {
                        f = menu[0];
                        continue;
                    }
                    let id = seen.len();
                    seen.insert(z, id);
                    let mut all = extra(&mut a, z, menu.clone(), true);
                    let d = all.len();
                    let ordinary = extra(&mut b, z, menu.clone(), false);
                    let mut j = ordinary.len();
                    if j > menu.len() {
                        let o = *ordinary.last().unwrap();
                        if !all.iter().any(|f| f.path == o.path && f.len == o.len) {
                            all.push(o)
                        }
                        j = locate(&all, o) + 1;
                    } else {
                        j = 0;
                    }
                    let i = if d > menu.len() { d } else { 0 };
                    let proposed = a.decision(z, 1).unwrap().0;
                    let other = b.decision(z, 1).unwrap().0;
                    print!(
                        "S {id} {} {} {i} {j} {} {}",
                        code10(z),
                        menu.len(),
                        locate(&all, proposed),
                        locate(&all, other)
                    );
                    for &v in &all {
                        let mut totals = [0i64; 2];
                        for (t, salt) in [0x1facce, 0x8b7df1].into_iter().enumerate() {
                            for sample in 0..12 {
                                totals[t] += a.cost(v, 0, sample, salt, false);
                            }
                        }
                        print!(" {} {} {} {}", v.path, v.len, totals[0], totals[1]);
                    }
                    println!();
                    println!("R {k} {ticket} {id}");
                    break;
                }
            }
        }
        assert_eq!(a.stats.cuts + b.stats.cuts, 0);
    }
    pub(super) fn features_only(g: &Game, s: State, x: &mut Tokens) {
        let choices = readmenu(g, s, x);
        for a in choices {
            print!("F {} {}", a.spent, a.m.state.won() as u8);
            for v in features(g, a.m) {
                print!(" {v}")
            }
            println!();
        }
    }
    pub(super) fn stop(g: &Game, s: State, x: &mut Tokens) {
        let word: u128 = num(x);
        let n: u8 = num(x);
        let mut state = s;
        let mut path = 0u128;
        let mut spent = 0u32;
        for i in 0..n {
            let a = (word >> (i * 8)) as u8;
            let view = generation_view(g, &state).unwrap();
            let m = play(view.as_ref().unwrap_or(g), state, a);
            path |= (a as u128) << (i * 8);
            spent += m.cost as u32;
            state = m.state;
            if m.turn
                || m.draw > 0
                || state.won()
                || state.x[FORK] > 0
                || forced_only(&state)
                || state.x[CHOICE] > 0
            {
                println!("C {path} {} {spent} {}", i + 1, code10(state));
                return;
            }
        }
        println!("X");
    }
    pub(super) fn narrow(g: &Game, s: State, x: &mut Tokens) {
        let cfg = Params::read(x);
        let net = Net::default();
        let mut t = Data10::new(g, s, &net, cfg);
        let mut first = vec![];
        let mut p = Pool10::new(g, s);
        p.extend(cfg.open, &[]);
        p.batch(&mut first, cfg.k, &[]);
        let sig = t.signals(&first, cfg.d, cfg.ask, 0xdb5310);
        let mut flat = sig.clone();
        for q in &mut flat {
            q.before = [1; 5];
            q.damage = [0; 5];
            q.cost = 0;
        }
        for (code, feedback) in [&[][..], &sig[..], &flat[..]].into_iter().enumerate() {
            let mut q = Pool10::new(g, s);
            q.extend(cfg.open, &[]);
            let mut m = first.clone();
            let mut z = Measure {
                initial: first.len(),
                initial_ends: q.ends.len(),
                ..Default::default()
            };
            expand10(&mut q, &mut m, cfg.k + cfg.add, cfg.cap, feedback, &mut z);
            print!(
                "P {code} {} {} {} {}",
                q.nodes,
                q.ends.len(),
                z.new_ends,
                q.heap.len()
            );
            for f in m {
                print!(" {} {}", f.path, f.len)
            }
            println!();
            let mut ids = q.seen.keys().copied().map(code10).collect::<Vec<_>>();
            ids.sort_unstable();
            print!("N {code}");
            for x in ids {
                print!(" {x}")
            }
            println!();
        }
    }
}
fn main() {
    for line in io::stdin().lock().lines() {
        let text = line.unwrap();
        let mut x = text.split_whitespace();
        let cmd = x.next().unwrap();
        let g = load_game(&mut x);
        g.check_table(SCHEMA).unwrap();
        let s = read_state(&mut x);
        match cmd {
            "inspect" => solver::inspect(&g, s, &mut x),
            "stop" => solver::stop(&g, s, &mut x),
            "features" => solver::features_only(&g, s, &mut x),
            "narrow" => solver::narrow(&g, s, &mut x),
            _ => unreachable!(),
        }
        assert!(x.next().is_none());
        println!("end");
        io::stdout().flush().unwrap();
    }
}
