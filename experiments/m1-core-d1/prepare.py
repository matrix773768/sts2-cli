"""Assemble from the pinned git tree even when a sibling experiment is active."""
from pathlib import Path
from zipfile import ZipFile
import subprocess
import shutil
import sys

root = Path(__file__).resolve().parents[2]
build = Path(sys.argv[1]).resolve()
stage = build.with_name(build.name + "-source")
stage.mkdir()
pin = "e02ad61da33e1b0f6fdae1fd9cf7f92fd5e27c61"
archive = stage / "infra.zip"
subprocess.run(["git","-C",root,"archive",pin,"engine/SpireEngine","-o",archive],check=True)
with ZipFile(archive) as f:
    f.extractall(stage)
subprocess.run([sys.executable,"-B",stage/"engine/SpireEngine/prepare.py",root.parent/"infra3a-src",build],check=True)
src = build/"spire-engine/src"
shutil.copytree(root/"engine/CoreL0",src/"bin/l0")
with (src/"lib.rs").open("a") as f:
    f.write("\npub fn l01_board(s: &sts2_core::CombatState) -> public::Board { public::board(s) }\n")
    f.write("pub fn l01_run(r: &sts2_core::run_manager::RunManager) -> public::RunFacts { public::RunFacts::from_run(r) }\n")
shutil.copyfile(root/"experiments/m1-core-l01/synthetic.rs",src/"bin/synthetic.rs")
