"""Cold replay of the unchanged historical prefixes in the frozen Rust engine."""
from collections import Counter
import os
import re
import shutil
import subprocess
from time import perf_counter, time_ns

from ceiling01_paths import ASSET, CEILING0, OUT, RAW, REPO, checked, digest, pin, read, save

SRC = ASSET / "engine-builds/infra-fast-1/first/compact-source/rep12f-v1"


def build():
    home = RAW / "rust"
    source = home / "engine"
    shutil.copytree(SRC, source, dirs_exist_ok=True)
    shutil.copyfile(OUT / "native_prefix.rs", source / "src/bin/ceiling01_prefix.rs")
    environment = source / "src/environment.rs"
    environment.write_bytes((SRC / "src/environment.rs").read_bytes() + b"\n"
                            + (CEILING0 / "native_private.inc.rs").read_bytes() + b"\n"
                            + (OUT / "native_state.inc.rs").read_bytes())
    (source / "Cargo.toml").write_bytes((SRC / "Cargo.toml").read_bytes() +
        b'\n[[bin]]\nname="ceiling01_prefix"\npath="src/bin/ceiling01_prefix.rs"\nrequired-features=["rep3-probe"]\n')
    tools = REPO.parent / "infra3a-tools"
    bins = next((tools / "build-rustup/toolchains").glob("*/bin"))
    linker = next(bins.parent.rglob("*gcc.exe"))
    target = home / "target"
    env = dict(os.environ, PATH=str(bins) + os.pathsep + os.environ["PATH"], CARGO_TARGET_DIR=str(target),
               CARGO_HOME=str(tools / "build-cargo"), CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(linker))
    argv = [bins / "cargo.exe", "--config", tools / "local.toml", "build", "--offline", "--release",
            "-j", "10", "--features", "rep3-probe", "--bin", "ceiling01_prefix", "--manifest-path", source / "Cargo.toml"]
    log = home / "build.log"
    with log.open("wb") as out:
        result = subprocess.run(argv, env=env, cwd=REPO, stdout=out, stderr=subprocess.STDOUT, timeout=360)
    save(OUT / "rust-build.json", {"exit": result.returncode, "log": pin(log)})
    result.check_returncode()
    return target / "release/ceiling01_prefix.exe"


def run():
    exe = build()
    started = perf_counter()
    previous = read(CEILING0 / "roots.json")
    jobs = checked(previous["jobs"])[0]
    prior_private = read(checked(previous["oracle_private"])[0])
    prior_public = read(checked(previous["public"])[0])
    location = RAW / "rust" / str(time_ns())
    location.mkdir()
    paths = [location / f"prefix-tape-{i}.private.json" for i in range(2)]
    for dest in paths:
        subprocess.run([exe, jobs, dest], check=True, cwd=REPO, timeout=60)
    first, second = map(read, paths)
    assert len(first) == len(second) == 24 and first == second
    index = []
    bindings = []
    for ordinal, (row, old_phys, old_pub) in enumerate(zip(first, prior_private, prior_public, strict=True)):
        assert normalize_snapshot(row["oracle_private"]) == normalize_snapshot(old_phys["snapshot"]), ordinal
        assert row["root"]["board"] == old_pub["observation"]["board"]
        assert row["canonical_seed"].startswith("1NFRA3A") and len(row["canonical_seed"]) == 17
        index.append({"ordinal": ordinal, "encounter": row["encounter"], "prefix_decisions": len(row["prefix"]),
                      "root": digest(row["root"]), "physical": digest(normalize_snapshot(row["oracle_private"]))})
        assert len(row["bindings"]) == len(old_pub["observation"]["menu"])
        bindings.append({"ordinal": ordinal, "encounter": row["encounter"], "actions": row["bindings"]})
    dest = location / "rust-bindings.public.json"
    save(dest, bindings)
    save(OUT / "rust-prefix.json", {"status": "24 cold and historical matches", "index": index,
         "jobs": previous["jobs"], "tapes": [pin(p) for p in paths], "binary": pin(exe),
         "public_bindings": pin(dest), "binding_count": Counter(action["binding"]["verb"]
                            for root in bindings for action in root["actions"]),
         "followup_bindings": Counter(followup["binding"]["verb"] for root in bindings
                                      for action in root["actions"] for followup in action["followup"]),
         "old_comparison": "exact except process-local effect/conditional function addresses in monster debug",
         "exposure": "offline replay only; private files never supplied to a policy", "wall_s": perf_counter() - started})
    print(f"24 historical physical matches, {sum(row['prefix_decisions'] for row in index)} prefix decisions", flush=True)


def normalize_snapshot(snapshot):
    callbacks = r"(effect: |condition: (?:OwnerAware|Stateless)\()0x[0-9a-fA-F]+"
    monsters = [re.sub(callbacks, r"\1<callback-address>", s) for s in snapshot["monsters_exact_debug"]]
    return dict(snapshot, monsters_exact_debug=monsters)


if __name__ == "__main__":
    run()
