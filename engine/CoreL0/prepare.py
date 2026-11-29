"""Assemble the pinned simulator and install CORE binaries into a new, independent build."""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

PIN = "e02ad61da33e1b0f6fdae1fd9cf7f92fd5e27c61"
parser = argparse.ArgumentParser()
parser.add_argument("infra", type=Path)
parser.add_argument("upstream_source", type=Path)
parser.add_argument("build", type=Path)
args = parser.parse_args()
infra, source, build = (getattr(args, k).resolve() for k in ("infra","upstream_source","build"))
if subprocess.check_output(["git","-C",infra,"rev-parse","HEAD"],text=True).strip() != PIN:
    raise ValueError("INFRA checkout must be at " + PIN)
if subprocess.check_output(["git","-C",infra,"status","--porcelain","--","engine/SpireEngine"]):
    raise ValueError("INFRA engine checkout differs from frozen source")
if build.exists():
    raise FileExistsError(build)
subprocess.run([sys.executable,"-B",infra/"engine/SpireEngine/prepare.py",source,build],check=True)
dest = build/"spire-engine/src/bin"
(dest/"l0").mkdir(parents=True)
src = Path(__file__).resolve().parent
for filename in ["main.rs","encode.rs","network.rs"]:
    shutil.copyfile(src/filename,dest/"l0"/filename)
shutil.copyfile(src/"full.rs",dest/"full.rs")
