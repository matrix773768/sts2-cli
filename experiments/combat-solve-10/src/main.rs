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
    include!("features.rs");
    include!("search.rs");
}
fn main() {
    let mut net = solver::Net::default();
    for line in io::stdin().lock().lines() {
        let text = line.unwrap();
        let mut it = text.split_whitespace();
        let cmd = it.next().unwrap();
        match cmd {
            "generate" => solver::synthetic(num(&mut it), num(&mut it)),
            "weights" => {
                net = solver::Net::load(&mut it);
            }
            _ => {
                let g = load_game(&mut it);
                g.check_table(SCHEMA).unwrap();
                let s = read_state(&mut it);
                if cmd == "exact" {
                    assert_eq!(s.x[121], 0);
                } else {
                    assert!(matches!(cmd, "price" | "online"));
                    assert!(s.x[121] == 0 || (s.x[120] > 0 && s.x[120] <= s.x[121]));
                }
                solver::run(&net, cmd, &g, s, &mut it);
            }
        }
        assert!(it.next().is_none());
        println!("end");
        io::stdout().flush().unwrap();
    }
}
