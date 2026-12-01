"""Build the research-only native executable against the frozen local REP-6B engine."""
from pathlib import Path
import os
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
ROOT = REPO.parent
WORK = ROOT / "rep7a-work"
OUT = REPO / "experiments/m1-rep-7a"

def build():
    engine = WORK / "engine"
    shutil.copytree(ROOT / "rep6b-work/engine", engine, dirs_exist_ok=True)
    with (engine / "Cargo.toml").open("a") as f:
        f.write('\n[[bin]]\nname="rep7a"\npath="src/bin/rep7a.rs"\n')
    with (engine / "src/lib.rs").open("a") as f:
        f.write("\npub mod tactical_labels;\n")
    shutil.copyfile(HERE / "search.rs", engine / "src/tactical_labels.rs")
    (engine / "src/bin/rep7a.rs").write_text("fn main(){spire_engine::tactical_labels::main()}\n")
    tools = ROOT / "infra3a-tools"
    bindir = next((tools / "build-rustup/toolchains").glob("*/bin"))
    env = dict(os.environ, PATH=str(bindir) + os.pathsep + os.environ["PATH"],
               CARGO_HOME=str(tools / "build-cargo"), CARGO_TARGET_DIR=str(WORK / "target"),
               CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bindir.parent.rglob("*gcc.exe"))))
    subprocess.run([bindir / "cargo.exe", "--config", tools / "local.toml", "build", "--offline",
                    "--release", "--features", "rep3-probe", "--bin", "rep7a",
                    "--manifest-path", engine / "Cargo.toml"], env=env, check=True)

if __name__ == "__main__":
    build()
