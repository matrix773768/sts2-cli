//! Reconstruct natural pre-decision openings of a FULL parent. No choice generation.
use serde_json::{json, Value};
use spire_engine::{entity_input::Driver, outer_value};
use std::io::{self, BufRead, Write};

fn recover(seed: u32, tape: &[Value]) -> Value {
    let mut driver = Driver::new(seed);
    let mut frame = driver.observe();
    let mut previous = None;
    let mut roots = vec![];
    for (i, action) in tape.iter().enumerate() {
        let v = frame.view();
        if v.run.act > 1 { break; }
        let raw = action.as_u64().unwrap() as usize;
        let Some(local) = (0..v.menu.len()).find(|&k| frame.native_index(k)==Some(raw)) else {
            return json!({"error":"binding","step":i});
        };
        let current = v.combat.map(|_| (v.run.floor, driver.environment().encounter()));
        if current != previous {
            if let Some((floor, Some((enc, room, boss)))) = current {
                if matches!(room, "Elite" | "Boss") {
                    let b = v.combat.unwrap();
                    roots.push(json!({
                      "start":i,"floor":floor,"enc":enc,"room":room,"boss":boss,
                      "public":outer_value::snapshot(&driver,&frame),"entry":b.hp,
                      "before":[b.max_hp,v.run.gold,v.run.relics,v.run.potions],
                      "board":b,"menu":v.menu.iter().map(|a|format!("{a:?}")).collect::<Vec<_>>()
                    }));
                }
            }
        }
        previous = current;
        frame = match driver.step(&frame, local) {
            Ok(f) => f, Err(e) => return json!({"error":format!("{e:?}"),"step":i})
        };
    }
    json!({"roots":roots,"seed":seed})
}
fn main() {
    let mut out = io::BufWriter::new(io::stdout().lock());
    for row in io::stdin().lock().lines() {
        let q: Value = serde_json::from_str(&row.unwrap()).unwrap();
        let v = recover(q["seed"].as_u64().unwrap().try_into().unwrap(), q["tape"].as_array().unwrap());
        serde_json::to_writer(&mut out,&v).unwrap();
        writeln!(out).unwrap();
        out.flush().unwrap();
    }
}
