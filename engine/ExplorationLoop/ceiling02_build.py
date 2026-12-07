"""Select the existing v0.114.0 rules in a private copy of the frozen collector."""
import os
import shutil
import subprocess
import sys
from time import perf_counter, time_ns

from ceiling02_paths import (ASSET, CEILING0, CEILING01, DEPS, HARD_AUDIT, OUT, P5C, PREVIOUS, RAW, REPO,
                             SEED_PREFIX, checked, pin, read, save)

ORIGINAL = ASSET / "engine-builds/infra-fast-1/first/compact-source/rep12f-v1"
CORE = ASSET / "engine-builds/rep12a1-v1/simulation"
ENGINE = RAW / "rust/engine"


def replace_once(source, before, after):
    if source.count(before) != 1:
        raise ValueError(f"versioned overlay anchor count: {before}")
    return source.replace(before, after)


def fixture_source(name):
    path = OUT / name
    return path if path.exists() else PREVIOUS / name


def rust(mode):
    label = mode
    patched = HARD_AUDIT and mode.endswith("-plating")
    if patched:
        mode = mode.removesuffix("-plating")
    if mode not in {"collector", "auditor", "rules"}:
        raise ValueError(mode)
    started = perf_counter()
    dest = RAW / ("rust-plating" if patched else "rust")
    engine = dest / "engine"
    shutil.copytree(ORIGINAL, engine, dirs_exist_ok=True)
    core = CORE
    hooks_ref = None
    manifest = (ORIGINAL / "Cargo.toml").read_bytes()
    if patched:
        from ceiling03_plating import correct_player_timing
        core = dest / "simulation"
        shutil.copytree(CORE, core, dirs_exist_ok=True, ignore=shutil.ignore_patterns("target", ".git"))
        relative = "crates/sts2-core/src/hooks.rs"
        original = (CORE / relative).read_text(encoding="utf8")
        (core / relative).write_text(correct_player_timing(original), encoding="utf8", newline="\n")
        hooks_ref = pin(core / relative)
        previous_core = CORE.as_posix().encode()
        if manifest.count(previous_core) != 2:
            raise ValueError("Expected the two Rust dependencies at the pinned simulation path")
        manifest = manifest.replace(previous_core, core.as_posix().encode())
    (engine / "Cargo.toml").write_bytes(manifest)
    source = checked(read(P5C / "build.json")["modified"])[0]
    shutil.copyfile(source, engine / "src/bin/collect.rs")
    setup = (ORIGINAL / "src/setup.rs").read_text(encoding="utf8")
    setup = replace_once(setup, "GameVersion::V0_113_0", "GameVersion::V0_114_0")
    setup = replace_once(setup, 'format!("INFRA3A{seed}")', f'format!("{SEED_PREFIX}{{seed}}")')
    (engine / "src/setup.rs").write_text(setup, encoding="utf8", newline="\n")
    target = dest / "target"
    bins = next((REPO.parent / "infra3a-tools/build-rustup/toolchains").glob("*/bin"))
    tool = REPO.parent / "infra3a-tools"
    linker = next(bins.parent.rglob("*gcc.exe"))
    env = dict(os.environ, PATH=str(bins) + os.pathsep + os.environ["PATH"], CARGO_TARGET_DIR=str(target),
               CARGO_HOME=str(tool / "build-cargo"), CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(linker))
    if mode == "auditor":
        sources = [CEILING0 / "native_private.inc.rs", CEILING01 / "native_state.inc.rs", fixture_source("native_audit.inc.rs")]
        (engine / "src/environment.rs").write_bytes((ORIGINAL / "src/environment.rs").read_bytes() + b"\n" +
                                                   b"\n".join(p.read_bytes() for p in sources))
        wire_path = engine / "src/bin/ceiling02_audit.rs"
        wire = fixture_source("native_audit.rs").read_text(encoding="utf8")
        if HARD_AUDIT:
            shutil.copyfile(fixture_source("search_probe.rs"), engine / "src/bin/ceiling03_probe.inc.rs")
            wire = replace_once(wire, "use std::io::{self, BufRead, Write};",
                'use std::io::{self, BufRead, Write};\n#[path="ceiling03_probe.inc.rs"] mod ceiling03_probe;')
            wire = replace_once(wire, '        let native = request["action"].as_u64().unwrap() as usize;',
                '        if let Some(actions) = request["probe"].as_array() {\n'
                '            send(&mut out,&ceiling03_probe::probe(&driver, actions, request["salt"].as_u64()))?;\n'
                '            continue;\n        }\n'
                '        let native = request["action"].as_u64().unwrap() as usize;')
        wire_path.write_text(wire, encoding="utf8", newline="\n")
        (engine / "Cargo.toml").write_bytes(manifest +
           b'\n[[bin]]\nname="ceiling02_audit"\npath="src/bin/ceiling02_audit.rs"\nrequired-features=["rep3-probe"]\n')
    if mode == "rules":
        shutil.copyfile(fixture_source("rule_fixture.rs"), engine / "src/bin/ceiling02_rules.rs")
        (engine / "Cargo.toml").write_bytes(manifest +
           b'\n[[bin]]\nname="ceiling02_rules"\npath="src/bin/ceiling02_rules.rs"\nrequired-features=["rep3-probe"]\n')
    name = {"collector": "rep12f", "auditor": "ceiling02_audit", "rules": "ceiling02_rules"}[mode]
    argv = [bins / "cargo.exe", "--config", tool / "local.toml", "build", "--offline", "--release", "-j", "10",
            "--features", "rep3-probe", "--bin", name, "--manifest-path", engine / "Cargo.toml"]
    log = dest / f"{label}-{time_ns()}.log"
    with log.open("wb") as stream:
        result = subprocess.run(argv, cwd=REPO, env=env, stdout=stream, stderr=subprocess.STDOUT, timeout=360,
                                creationflags=subprocess.CREATE_NO_WINDOW)
    receipt = {"exit": result.returncode, "declared_rules": "v0.114.0", "namespace": SEED_PREFIX,
               "setup": pin(engine / "src/setup.rs"), "collector_source": pin(source),
               "rules": pin(core / "crates/sts2-core/src/game_version.rs"), "log": pin(log),
               "wall_s": perf_counter() - started}
    if hooks_ref is not None:
        receipt["plating_hooks"] = hooks_ref
    if result.returncode == 0:
        exe = dest / "published" / f"ceiling02-{label}-{time_ns()}.exe"
        exe.parent.mkdir(exist_ok=True)
        shutil.copyfile(target / f"release/{name}.exe", exe)
        receipt["binary"] = pin(exe)
    save(OUT / f"build-{label}.json", receipt)
    result.check_returncode()


def host(mode):
    source = DEPS / "v2.2-host-advisor9"
    dest = RAW / ("official-host" if mode == "official" else mode)
    shutil.copytree(source, dest, dirs_exist_ok=True, ignore=shutil.ignore_patterns("out", "bin", "obj"))
    protocol = dest / "SpireHost.Obs/Protocol/ProtocolServer.cs"
    body = (source / "SpireHost.Obs/Protocol/ProtocolServer.cs").read_text(encoding="utf8")
    body = replace_once(body, "        if (c.SeedPresent)\n",
        "        if (HistoricalCapture.Seed is string archivedSeed)\n"
        "        {\n            seed = archivedSeed;\n        }\n        else if (c.SeedPresent)\n")
    body = replace_once(body, "            AutoGold = true,",
                        '            AutoGold = Environment.GetEnvironmentVariable("CEILING02_HOST_PRIVATE") is null,')
    body = replace_once(body, "                    return cmd.ActionIndex;",
                       "                    NativeProof.BeforeStep(decision, cmd.ActionIndex);\n                    return cmd.ActionIndex;")
    if mode == "rule-host":
        body = replace_once(body, "Dread = _opt.Dread };", "Dread = _opt.Dread, Scenario = RuleFixture.Read() };")
        shutil.copyfile(fixture_source("RuleFixture.cs"), protocol.with_name("RuleFixture.cs"))
    encoder = "        _enc.EncodeDecision(decision, _episodeId, _stepId, autoSteps);"
    probe = "        HistoricalCapture.BeforeDecision(decision);\n"
    if mode == "c-host":
        shutil.copyfile(fixture_source("TurnProof.cs"), protocol.with_name("TurnProof.cs"))
        probe = ("        TurnProof.Install(decision);\n" if HARD_AUDIT else "        TurnProof.Install();\n") + probe
    protocol.write_text(replace_once(body, encoder, probe + encoder),
                        encoding="utf8", newline="\n")
    capture = (CEILING01 / "HistoricalCapture.cs").read_text(encoding="utf8")
    capture = replace_once(capture, "        LiveHotRootProbe.Capture(decision, combat);\n", "")
    capture = capture.replace("CEILING01_HOST_", "CEILING02_HOST_")
    if HARD_AUDIT:
        capture = replace_once(capture, "enchantment = card.Enchantment?.Id.Entry, affliction = card.Affliction?.Id.Entry",
            "enchantment = card.Enchantment?.Id.Entry, enchantmentAmount = card.Enchantment?.Amount,\n"
            "        affliction = card.Affliction?.Id.Entry, afflictionAmount = card.Affliction?.Amount")
    capture = replace_once(capture, "            sequence = decision.Sequence,",
                           "            proof = NativeProof.Extra(decision, combat),\n"
                           "            sequence = decision.Sequence,")
    protocol.with_name("HistoricalCapture.cs").write_text(capture, encoding="utf8", newline="\n")
    native_proof = fixture_source("NativeProof.cs").read_text(encoding="utf8")
    if HARD_AUDIT:
        native_proof = replace_once(native_proof, "                id = unit.ModelId?.Entry, hp = unit.CurrentHp,",
                                    "                combat_id = unit.CombatId, id = unit.ModelId?.Entry, hp = unit.CurrentHp,")
        native_proof = replace_once(native_proof, "            selection = decision.Context is CardSelectContext s ? new",
            "            rewardOffers = decision.Context is RewardContext rewards ? rewards.Set.Rewards.Select((r, i) => new\n"
            "            { ordinal = i, item = RewardKey(r), selected = r.SuccessfullySelected }) : null,\n"
            "            selection = decision.Context is CardSelectContext s ? new")
    protocol.with_name("NativeProof.cs").write_text(native_proof, encoding="utf8", newline="\n")
    game = pin(dest / "game/sts2.dll")
    assert game["sha256"] == read(CEILING0 / "sn-host-advisor9.json")["game"]["sha256"]
    dotnet = "C:/Program Files/dotnet/dotnet.exe"
    project = dest / "SpireHost/SpireHost.csproj"
    log = dest / f"build-{time_ns()}.log"
    env = dict(os.environ, DOTNET_CLI_HOME=str(dest / "dotnet-home"), DOTNET_CLI_TELEMETRY_OPTOUT="1",
               MSBUILDDISABLENODEREUSE="1")
    begin = perf_counter()
    with log.open("wb") as stream:
        p = subprocess.run([dotnet, "build", project, "-c", "Release", "--source", DEPS / "nuget", "-m:1",
                            "-nodeReuse:false", "-p:UseSharedCompilation=false", "-p:NuGetAudit=false"],
                           cwd=dest, env=env, stdout=stream, stderr=subprocess.STDOUT, timeout=260)
    receipt = {"exit": p.returncode, "game": game, "localization": pin(dest / "game/fair-localization-eng.json"),
               "log": pin(log), "proof_hook": pin(protocol), "wall_s": perf_counter() - begin}
    if p.returncode == 0:
        binaries = dest / "published" / str(time_ns())
        shutil.copytree(dest / "out/bin/SpireHost/release", binaries)
        app = binaries / "SpireHost.dll"
        receipt["binary"] = pin(app)
        receipt["observer"] = pin(app.with_name("SpireHost.Obs.dll"))
    save(OUT / f"build-{mode}.json", receipt)
    p.check_returncode()


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode in {"official", "rule-host", "c-host"}:
        host(mode)
    else:
        rust(mode)
