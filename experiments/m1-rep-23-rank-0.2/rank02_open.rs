use serde_json::{json, Value};
use std::io::{self, BufRead, Write};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut stdout = io::BufWriter::new(io::stdout().lock());
    for line in io::stdin().lock().lines() {
        let data: Value = serde_json::from_str(&line?)?;
        let seed = u32::try_from(data["seed"].as_u64().ok_or("rank02_seed")?)?;
        let blocks = data["blocks"].as_array().ok_or("rank02_blocks")?;
        let result = spire_engine::outer_build::rank02_open_batch(seed, &data["template"], blocks);
        let row = result.unwrap_or_else(|error| json!({"error":error}));
        serde_json::to_writer(&mut stdout, &row)?;
        stdout.write_all(b"\n")?;
        stdout.flush()?;
    }
    Ok(())
}
