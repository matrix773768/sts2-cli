"""Build a timing-only copy in a new external directory. Never deploy this executable."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "TacticalLearning"))
from contract import BUILD, ROOT, assets

dest = assets.resolve("engine-builds/rep7b1-timing")
shutil.copytree(BUILD / "engine", dest / "engine")
path = dest / "engine/src/bin/collect.rs"
code = path.read_text(encoding="utf8")
for before, after in [
    ("let mut observations=vec![];", "let mut observations=vec![]; let mut times=[0u64;3];"),
    ("let pred=if let Some(pol)", "let it=std::time::Instant::now(); let pred=if let Some(pol)"),
    ('if job["audit_menu"]==true {menus.push', 'times[0]+=it.elapsed().as_nanos() as u64; if job["audit_menu"]==true {menus.push'),
    ("let enemy_ids=if", "let lt=std::time::Instant::now(); let enemy_ids=if"),
    ("let next = match d.step", "times[2]+=lt.elapsed().as_nanos() as u64; let rt=std::time::Instant::now(); let next = match d.step"),
    ('if job["observed"]==true{\n                let before', 'times[1]+=rt.elapsed().as_nanos() as u64; let lt=std::time::Instant::now(); if job["observed"]==true{\n                let before'),
    ("observations.push(observed(before,after.combat,hp_after,stable,target));", "observations.push(observed(before,after.combat,hp_after,stable,target)); times[2]+=lt.elapsed().as_nanos() as u64;"),
    ('row["observed"]=json!(observations);', 'row["profile_ns"]=json!(times); row["observed"]=json!(observations);'),
]:
    assert code.count(before) == 1, before
    code = code.replace(before, after)
path.write_text(code, encoding="utf8")
infra = ROOT / "infra3a-tools"
bin_dir = next((infra / "build-rustup/toolchains").glob("*/bin"))
env = dict(os.environ, PATH=str(bin_dir)+os.pathsep+os.environ["PATH"], CARGO_HOME=str(infra/"build-cargo"),
           CARGO_TARGET_DIR=str(dest/"target"), CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bin_dir.parent.rglob("*gcc.exe"))))
subprocess.run([bin_dir/"cargo.exe","--config",infra/"local.toml","build","--offline","--release","--features","rep3-probe",
                "--bin","rep4a1","--manifest-path",dest/"engine/Cargo.toml"],env=env,check=True)
