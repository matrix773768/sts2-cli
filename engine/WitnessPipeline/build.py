"""Build the versioned production collector from the frozen REP-9B event engine."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "BossCourse"))
from events import EVENT_BUILD
from common import assets, REPO
from native import edit

BUILD = assets.resolve("engine-builds/rep9b1-p1-v1")
EXE = BUILD / "target/release/rep4a1.exe"


def build():
    engine = BUILD / "engine"
    shutil.copytree(EVENT_BUILD / "engine", engine, dirs_exist_ok=True)
    frame = engine / "src/entity_input/frame.rs"
    edit(frame, "pub struct Frame {", "#[derive(Clone)]\npub struct Frame {")
    src = engine / "src/bin/collect.rs"
    edit(src, "    for job in jobs.as_array().unwrap() {",
         "    let mut resident = None;\n    for job in jobs.as_array().unwrap() {")
    edit(src, "        let mut d = Driver::new(seed);\n        let mut frame = d.observe();", "")
    edit(src, '        if let Some(prefix) = job["prefix"].as_array() {', '''
        let cache = practice && job["resident"] == true && job["prefix"].is_array();
        let identity = ["seed","prefix","pct","assist","act","floor","room","boss","enc"]
            .map(|field| &job[field]);
        let hit = cache && resident.as_ref().is_some_and(
            |(key,_,_,_): &([&Value;9],Driver,spire_engine::entity_input::Frame,Vec<Value>)| key == &identity);
        let (mut d, mut frame) = if hit {
            let (_,driver,frame,assists) = resident.as_ref().unwrap();
            interventions = assists.clone();
            (driver.clone(), frame.clone())
        } else {
            let mut d = Driver::new(seed);
            let mut frame = d.observe();
        if let Some(prefix) = job["prefix"].as_array() {''')
    edit(src, '        if let Some(variant)=job["practice_build"].as_u64(){', '''
            if cache {resident = Some((identity,d.clone(),frame.clone(),interventions.clone()));}
            (d,frame)
        };
        if let Some(variant)=job["practice_build"].as_u64(){''')
    # Intern the complete JSON value, including all dynamic fields. Order matches v0.1.
    edit(src, "pub fn run(a:", (HERE / "compact.rs").read_text(encoding="utf-8-sig") + "\npub fn run(a:")
    edit(src, "        report.push(row);", '''
        row["prefix_transitions"] = json!(if hit {0} else {job["prefix"].as_array().map_or(0,Vec::len)});
        row["resident_hit"] = json!(hit);
        if witness { pack_witness(&mut row); }
        report.push(row);''')
    edit(src, '    save(&work.join("episodes.json"), &json!(report))', '''
    let mut output = BufWriter::new(fs::File::create(work.join("episodes.json")).unwrap());
    serde_json::to_writer(&mut output,&report).unwrap();
    output.flush().unwrap();''')
    infra = REPO.parent / "infra3a-tools"
    binaries = next((infra / "build-rustup/toolchains").glob("*/bin"))
    env = dict(os.environ, PATH=str(binaries)+os.pathsep+os.environ["PATH"],
               CARGO_HOME=str(infra/"build-cargo"), CARGO_TARGET_DIR=str(BUILD/"target"),
               CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(binaries.parent.rglob("*gcc.exe"))))
    subprocess.run([binaries/"cargo.exe","--config",infra/"local.toml","build","--offline",
                    "--release","--features","rep3-probe","--bin","rep4a1",
                    "--manifest-path",engine/"Cargo.toml"],env=env,check=True)


if __name__ == "__main__":
    build()
