"""Build an isolated FAST-1 collector that can clone a physical search root."""
import argparse
import os
import shutil
import subprocess

from prod_paths import ASSET, BUILD, FAST, OUT, REPO, checked, pin, read, sha, write


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Expected one source anchor: {old}")
    return text.replace(old, new)


def collector(text):
    text = '''
thread_local! {
    // This map only accepts snapshots of the actual Driver, never open_plan's search copy.
    static TEMP2A_ROOTS: std::cell::RefCell<(u32, std::collections::BTreeMap<usize, Driver>)> =
        Default::default();
}
''' + text
    text = replace(text, '        let mut d = fork.as_ref().map_or_else(||Driver::new(seed),|x|x.0.clone());', '''
        let capture_roots = job["temp2a_capture"] == true;
        let physical_root = job["temp2a_root"].as_u64().map(|i| i as usize);
        let prefix_len = job["temp2a_actions"].as_array().map_or(0, Vec::len);
        if capture_roots {
            assert!(physical_root.is_none() && job["task"] == "C" && fork.is_none());
            TEMP2A_ROOTS.with(|slot| *slot.borrow_mut() = (seed, Default::default()));
        }
        let snapshot_clock = std::time::Instant::now();
        let mut d = if let Some(root) = physical_root {
            assert!(job["task"] == "C" && prefix_len > 0 && fork.is_none());
            TEMP2A_ROOTS.with(|slot| {
                let roots = slot.borrow();
                assert_eq!(roots.0, seed);
                roots.1.get(&root).expect("physical search root").clone()
            })
        } else {
            fork.as_ref().map_or_else(||Driver::new(seed), |x| x.0.clone())
        };
        let copy_ns = if physical_root.is_some() {
            snapshot_clock.elapsed().as_nanos() as u64
        } else { 0 };
        let mut capture_copy_ns = 0u64;
''')
    text = replace(text, '        if let Some(prefix) = job["prefix"].as_array() {',
                   '        if let Some(prefix) = job["prefix"].as_array().filter(|_| physical_root.is_none()) {')
    text = replace(text, 'if job["search"]==true && combat && queued.is_empty(){',
                   'if job["search"]==true && combat && queued.is_empty() && steps>=prefix_len {')
    text = replace(text, 'log["has_reference"]=json!(reference);', '''
            log["has_reference"]=json!(reference);
            if capture_roots && reference &&
                choices.iter().filter(|c| c["end"]["terminal"] != true).take(4).count() >= 4 {
                let clock = std::time::Instant::now();
                TEMP2A_ROOTS.with(|slot| {
                    assert!(slot.borrow_mut().1.insert(steps, d.clone()).is_none());
                });
                capture_copy_ns += clock.elapsed().as_nanos() as u64;
                log["temp2a_public_root"]=json!(b);
            }
''')
    text = replace(text, '        let idx=p.actions.iter().position(|a|a[2] as usize==native).unwrap_or_else(||{assert!(job["eval"]==true && job["open"]==true);idx});', '''
        if steps < prefix_len {
            native = job["temp2a_actions"][steps].as_u64().unwrap() as usize;
            if v.masked == Some(native) || native >= v.menu.len() {
                break "TEMP2AIllegalCandidate".into();
            }
        }
        let idx=p.actions.iter().position(|a|a[2] as usize==native).unwrap_or_else(||{assert!(job["eval"]==true && job["open"]==true);idx});
''')
    return replace(text, '"reached":bosses.contains(&1),"steps":steps,', '''
            "reached":bosses.contains(&1),"steps":steps,
            "temp2a": {"restore_us":replay_us,"copy_ns":copy_ns,"snapshot_ns":capture_copy_ns},
''')


def build(jobs):
    baseline = read(FAST / "build-compact.json")["O64"]
    original = ASSET / "engine-builds/infra-fast-1/first/compact-source/rep12f-v1"
    checked(dict(path=baseline["binary"], sha256=baseline["sha256"]))
    for name, expected in baseline["modified"].items():
        if sha(original / name) != expected:
            raise ValueError(f"Frozen compact source changed: {name}")
    work = BUILD / "source"
    if not work.exists():
        shutil.copytree(original, work)
    relative = "src/bin/collect.rs"
    fork = (work / relative)
    fork.write_bytes(collector((original / relative).read_text(encoding="utf-8")).encode())
    toolroot = REPO.parent / "infra3a-tools"
    bins = next((toolroot / "build-rustup/toolchains").glob("*/bin"))
    target = BUILD / "target"
    env = dict(os.environ, PATH=str(bins)+os.pathsep+os.environ["PATH"],
               CARGO_TARGET_DIR=str(target), CARGO_HOME=str(toolroot / "build-cargo"),
               CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob("*gcc.exe"))))
    subprocess.run([bins / "cargo.exe", "--config", toolroot / "local.toml", "build", "--offline",
                    "--locked", "--release", "-j", str(jobs), "--features", "rep3-probe",
                    "--bin", "rep12f", "--manifest-path", work / "Cargo.toml"], env=env, check=True)
    binary = BUILD / "bin" / "rep12f-temp2a.exe"
    binary.parent.mkdir(exist_ok=True)
    shutil.copyfile(target / "release/rep12f.exe", binary)
    write(OUT / "build.json", dict(binary=pin(binary), baseline=baseline,
                                  patched={relative: sha(fork)}, builder=sha(__file_path())), sync=True)


def __file_path():
    from pathlib import Path
    return Path(__file__)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--jobs", type=int, default=6)
    build(parser.parse_args().jobs)
