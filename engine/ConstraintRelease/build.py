"""Build a separate native executable using the frozen REP-12D engine source."""

import os
import shutil
import subprocess

from contract import BUILD, EXE, HERE, OUT, PREV_BUILD, REPO, bindings, freeze, sha, write


def build():
    freeze()
    engine = BUILD / "engine"
    shutil.copytree(PREV_BUILD / "engine", engine, dirs_exist_ok=True)
    cargo = engine / "Cargo.toml"
    text = cargo.read_text(encoding="utf-8")
    assert text.count('name="rep12d"') == 1
    cargo.write_text(text.replace('name="rep12d"', 'name="rep12e"'), encoding="utf-8")
    folder = engine / "src/bin"
    collector = folder / "collect.rs"
    original = collector.read_text(encoding="utf-8")
    marker = 'if job["rep12d"].is_string() && combat && queued.is_empty()'
    assert original.count(marker) == 1
    insertion = '''if job["rep12e"].is_string() && combat && queued.is_empty()
            && steps>=job["night_forced_steps"].as_u64().unwrap_or(0) as usize {
            crs::dispatch(&d,v,a,f,r,net,&p,&pred.logits,job,steps,&mut queued,&mut expected,&mut menu_log);
        } else '''
    collector.write_text(original.replace(marker, insertion + marker) + '\n#[path="crs/mod.rs"] mod crs;\n', encoding="utf-8")
    native = folder / "crs"
    native.mkdir(exist_ok=True)
    for path in (HERE / "native").glob("*.rs"):
        shutil.copyfile(path, native / path.name)
    tools = REPO.parent / "infra3a-tools"
    bins = next((tools / "build-rustup/toolchains").glob("*/bin"))
    env = dict(os.environ, PATH=str(bins) + os.pathsep + os.environ["PATH"], CARGO_HOME=str(tools / "build-cargo"),
               CARGO_TARGET_DIR=str(BUILD / "target"), CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob("*gcc.exe"))))
    subprocess.run([bins / "cargo.exe", "--config", tools / "local.toml", "build", "--offline", "--release", "-j", "12",
                    "--features", "rep3-probe", "--bin", "rep12e", "--manifest-path", cargo], env=env, check=True)
    write(OUT / "build.json", dict(executable=bindings(EXE), baseline_source=sha(PREV_BUILD / "engine/src/bin/collect.rs"),
          sources={p.name: sha(p) for p in sorted((HERE / "native").glob("*.rs"))}, gamesource=bindings(cargo)))


if __name__ == "__main__":
    build()
