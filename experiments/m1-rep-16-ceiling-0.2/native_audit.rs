//! Small offline wire exposing both the public decision and proof-only physical state.
use serde_json::{json, Value};
use spire_engine::entity_input::{Driver, Frame};
use std::io::{self, BufRead, Write};

fn state(driver: &Driver, frame: &Frame, tick: usize) -> Value {
    let v = frame.view();
    let moves: Vec<_> = v.offers.map_moves.iter().map(|&(col, i)| (col,v.map[i].0)).collect();
    let actions: Vec<_> = (0..v.menu.len()).filter_map(|i| frame.native_index(i))
        .map(|i| json!({"id": i, "debug": format!("{:?}",v.menu[i]), "deck_position":v.targets[i]}))
        .collect();
    json!({"step": tick, "run": v.run, "board": v.combat, "menu": actions,
        "map_moves": moves, "choice_positions": v.offers.choice_positions,
        "prefer_relic": v.offers.relic, "grant": v.offers.grant, "grant_bounds": v.offers.grant_bounds,
        "private": driver.environment().ceiling02_audit(tick == 0)})
}

fn send(out: &mut impl Write, row: &Value) -> io::Result<()> {
    writeln!(out,"{}",serde_json::to_string(row).unwrap())?;
    out.flush()
}

fn main() -> io::Result<()> {
    let stdin = io::stdin();
    let mut lines = stdin.lock().lines();
    let mut out = io::stdout().lock();
    let request: Value = serde_json::from_str(&lines.next().expect("seed command")?).unwrap();
    let mut driver = Driver::new(request["seed"].as_u64().unwrap() as u32);
    let mut frame = driver.observe();
    let mut tick = 0;
    send(&mut out,&state(&driver,&frame,tick))?;
    for line in lines {
        let request: Value = serde_json::from_str(&line?).unwrap();
        let native = request["action"].as_u64().unwrap() as usize;
        let row = (0..frame.view().menu.len()).find(|&i| frame.native_index(i)==Some(native));
        if let Some(row) = row {
            match driver.step(&frame,row) {
                Ok(next) => {
                    frame = next;
                    tick += 1;
                    send(&mut out,&state(&driver,&frame,tick))?;
                }
                Err(error) => {send(&mut out,&json!({"error": format!("{error:?}"), "step":tick, "id":native}))?; break;}
            }
        } else {
            send(&mut out,&json!({"error":"absent_native_action", "step":tick, "id":native}))?;
            break;
        }
    }
    Ok(())
}
