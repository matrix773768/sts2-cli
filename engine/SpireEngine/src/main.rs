use spire_engine::{
    inference::Lightweight,
    production::{core, fork_map, run_batch},
};
use std::{env, fs::OpenOptions, io::BufWriter};
fn main() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<_> = env::args().skip(1).collect();
    if args.len() < 3 {
        return Err("usage: spire-engine core|run|fork|bench NEW_OUTPUT SEED [SEED ...]".into());
    }
    let seeds = args[2..]
        .iter()
        .map(|s| s.parse())
        .collect::<Result<Vec<u32>, _>>()?;
    let mut w = BufWriter::new(
        OpenOptions::new()
            .create_new(true)
            .write(true)
            .open(&args[1])?,
    );
    let result = match args[0].as_str() {
        "core" if seeds.len() == 1 => core(seeds[0], &mut w)?,
        "bench" if seeds.len() == 1 => {
            let v = spire_engine::benchmark::profile(seeds[0])?;
            serde_json::to_writer_pretty(&mut w, &v)?;
            use std::io::Write;
            w.flush()?;
            v
        }
        "fork" if seeds.len() == 1 => {
            let v = fork_map(seeds[0])?;
            serde_json::to_writer(&mut w, &v)?;
            use std::io::Write;
            w.flush()?;
            serde_json::json!({"fork_verified":true})
        }
        "run" => run_batch(&seeds, &Lightweight, &Lightweight, 4000, &mut w)?,
        _ => return Err("invalid command or seed count".into()),
    };
    println!("{result}");
    Ok(())
}
