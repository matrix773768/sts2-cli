"""Build isolated search and numeric probes. Frozen workers and crates remain usable."""
import os
import json
import shutil
import subprocess
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
ROOT = REPO.parent
sys.path.insert(0, str(REPO / "tools"))
import research_assets as assets
BUILD = assets.resolve("engine-builds/rep7a1")
LOG = assets.resolve("experiment-logs/rep7a1")
OUT = REPO / "experiments/m1-rep-7a1"

def edit(p, a, b):
    s=p.read_text(encoding="utf8")
    if s.count(a)!=1:raise ValueError((p,a))
    p.write_text(s.replace(a,b),encoding="utf8")

def stage_search(engine):
    shutil.copyfile(HERE.parent/"TacticalLabels/search.rs",engine/"src/tactical_labels.rs")
    search=engine/"src/tactical_labels.rs"
    edit(search,"fn guard(b: &Board, m: &Move) -> bool {","fn legacy_context(b: &Board) -> bool {")
    edit(search,"    match m {\n        Move::Core(Action::PlayCard { hand_index, .. }) => {",
         "    true\n}\n"+(HERE/"action_guard.rs").read_text()+"\nfn legacy_action(b:&Board,m:&Move)->bool {\n    match m {\n        Move::Core(Action::PlayCard { hand_index, .. }) => {")
    edit(search,"pub fn main() {",(HERE/"prefix.rs").read_text(encoding="utf8")+"\npub fn main() {")
    # Existing code has two independent expansion algorithms, each using its own parent.
    src=search.read_text()
    assert src.count("guard(&parent.board, m)")==2
    search.write_text(src.replace("guard(&parent.board, m)","guard(&parent.state, &parent.board, m)"))
    edit(search,"guard(&nodes[p].board, &m)","guard(&nodes[p].state, &nodes[p].board, &m)")
    edit(search,"guard(&b, &m)","guard(&s, &b, &m)")
    edit(search,'        r["job"] = job;','        if job["prefix_audit"]==true {r["before_draw"]=draw_prefixes(truth,belt,&r["edges"]);}\n        r["job"] = job;')

def check_pins():
    pins=json.loads((OUT/"native-source-pins.json").read_bytes())
    for relative,expected in pins.items():
        if assets.sha(ROOT/relative)!=expected:
            raise ValueError(f"frozen mechanism source changed: {relative}")

def build():
    check_pins()
    LOG.mkdir(parents=True,exist_ok=True)
    upstream=ROOT/"fw5-build"
    BUILD.mkdir(parents=True,exist_ok=True)
    engine=BUILD/"spire-engine"
    shutil.copytree(ROOT/"rep6b-work/engine",engine,dirs_exist_ok=True)
    for name in ("sts2-core","sts2-content","sts2-srchash"):
        shutil.copytree(upstream/"crates"/name,BUILD/"crates"/name,dirs_exist_ok=True)
    shutil.copyfile(upstream/"Cargo.toml",BUILD/"Cargo.toml")
    shutil.copyfile(upstream/"Cargo.lock",BUILD/"Cargo.lock")
    manifest=engine/"Cargo.toml"
    s=manifest.read_text().replace(upstream.as_posix()+"/crates","../crates")
    manifest.write_text(s+'\n[[bin]]\nname="probe7a1"\npath="src/bin/probe7a1.rs"\n')
    with (engine/"src/lib.rs").open("a") as f:f.write("\npub mod tactical_labels;\n")
    stage_search(engine)
    (engine/"src/bin/probe7a1.rs").write_text("fn main(){spire_engine::tactical_labels::main()}")
    content=BUILD/"crates/sts2-content/src"
    with (content/"lib.rs").open("a") as f:f.write("\npub mod observed_draw;\n")
    shutil.copyfile(HERE/"observed_draw.rs",content/"observed_draw.rs")
    for card in ("pommel_strike","shrug_it_off"):
        edit(content/f"cards/ironclad/{card}.rs","let _ = sts2_core::cards::draw_via_state(",
             "crate::observed_draw::observe(state);\n    let _ = sts2_core::cards::draw_via_state(")
    collect=engine/"src/bin/collect.rs"
    edit(collect,'detailed.push(json!({"board":v.combat,',
         '''let typed=spire_engine::capacity::input::Input::build(&p,&net.0.forms,true);
                let nums:Vec<_>=typed.num.iter().map(|x|x.to_vec()).collect();
                detailed.push(json!({"native_numeric":nums,"board":v.combat,''')
    compile_bins(manifest,["probe7a1","rep4a1"])

def compile_bins(manifest,bins):
    tools=ROOT/"infra3a-tools";bindir=next((tools/"build-rustup/toolchains").glob("*/bin"))
    env=dict(os.environ,PATH=str(bindir)+os.pathsep+os.environ["PATH"],CARGO_HOME=str(tools/"build-cargo"),
             CARGO_TARGET_DIR=str(BUILD/"target"),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bindir.parent.rglob("*gcc.exe"))))
    subprocess.run([bindir/"cargo.exe","--config",tools/"local.toml","build","--offline","--release",
                    "--features","rep3-probe",*[v for name in bins for v in ("--bin",name)],"--manifest-path",manifest],env=env,check=True)

if __name__=="__main__":build()
