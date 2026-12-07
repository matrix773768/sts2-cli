"""Select the existing v0.114.0 rules in a private copy of the frozen collector."""
import os
import shutil
import subprocess
import sys
from time import perf_counter, time_ns

from ceiling02_paths import ASSET, CEILING0, CEILING01, DEPS, OUT, P5C, RAW, REPO, SEED_PREFIX, checked, pin, read, save

ORIGINAL = ASSET / "engine-builds/infra-fast-1/first/compact-source/rep12f-v1"
CORE = ASSET / "engine-builds/rep12a1-v1/simulation"
ENGINE = RAW / "rust/engine"


def replace_once(source, before, after):
    if source.count(before) != 1:
        raise ValueError(f"versioned overlay anchor count: {before}")
    return source.replace(before, after)


def rust(mode):
    if mode not in {"collector", "auditor", "rules"}:
        raise ValueError(mode)
    started = perf_counter()
    dest = RAW / "rust"
    shutil.copytree(ORIGINAL, ENGINE, dirs_exist_ok=True)
    source = checked(read(P5C / "build.json")["modified"])[0]
    shutil.copyfile(source, ENGINE / "src/bin/collect.rs")
    setup = (ORIGINAL / "src/setup.rs").read_text(encoding="utf8")
    setup = replace_once(setup, "GameVersion::V0_113_0", "GameVersion::V0_114_0")
    setup = replace_once(setup, 'format!("INFRA3A{seed}")', f'format!("{SEED_PREFIX}{{seed}}")')
    (ENGINE / "src/setup.rs").write_text(setup, encoding="utf8", newline="\n")
    target = dest / "target"
    bins = next((REPO.parent / "infra3a-tools/build-rustup/toolchains").glob("*/bin"))
    tool = REPO.parent / "infra3a-tools"
    linker = next(bins.parent.rglob("*gcc.exe"))
    env = dict(os.environ, PATH=str(bins) + os.pathsep + os.environ["PATH"], CARGO_TARGET_DIR=str(target),
               CARGO_HOME=str(tool / "build-cargo"), CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(linker))
    if mode == "auditor":
        sources = [CEILING0 / "native_private.inc.rs", CEILING01 / "native_state.inc.rs", OUT / "native_audit.inc.rs"]
        (ENGINE / "src/environment.rs").write_bytes((ORIGINAL / "src/environment.rs").read_bytes() + b"\n" +
                                                   b"\n".join(p.read_bytes() for p in sources))
        shutil.copyfile(OUT / "native_audit.rs", ENGINE / "src/bin/ceiling02_audit.rs")
        (ENGINE / "Cargo.toml").write_bytes((ORIGINAL / "Cargo.toml").read_bytes() +
           b'\n[[bin]]\nname="ceiling02_audit"\npath="src/bin/ceiling02_audit.rs"\nrequired-features=["rep3-probe"]\n')
    if mode == "rules":
        shutil.copyfile(OUT / "rule_fixture.rs", ENGINE / "src/bin/ceiling02_rules.rs")
        (ENGINE / "Cargo.toml").write_bytes((ORIGINAL / "Cargo.toml").read_bytes() +
           b'\n[[bin]]\nname="ceiling02_rules"\npath="src/bin/ceiling02_rules.rs"\nrequired-features=["rep3-probe"]\n')
    name = {"collector": "rep12f", "auditor": "ceiling02_audit", "rules": "ceiling02_rules"}[mode]
    argv = [bins / "cargo.exe", "--config", tool / "local.toml", "build", "--offline", "--release", "-j", "10",
            "--features", "rep3-probe", "--bin", name, "--manifest-path", ENGINE / "Cargo.toml"]
    log = dest / f"{mode}-{time_ns()}.log"
    with log.open("wb") as stream:
        result = subprocess.run(argv, cwd=REPO, env=env, stdout=stream, stderr=subprocess.STDOUT, timeout=360,
                                creationflags=subprocess.CREATE_NO_WINDOW)
    receipt = {"exit": result.returncode, "declared_rules": "v0.114.0", "namespace": SEED_PREFIX,
               "setup": pin(ENGINE / "src/setup.rs"), "collector_source": pin(source),
               "rules": pin(CORE / "crates/sts2-core/src/game_version.rs"), "log": pin(log),
               "wall_s": perf_counter() - started}
    if result.returncode == 0:
        exe = dest / "published" / f"ceiling02-{mode}-{time_ns()}.exe"
        exe.parent.mkdir(exist_ok=True)
        shutil.copyfile(target / f"release/{name}.exe", exe)
        receipt["binary"] = pin(exe)
    save(OUT / f"build-{mode}.json", receipt)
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
        shutil.copyfile(OUT / "RuleFixture.cs", protocol.with_name("RuleFixture.cs"))
    encoder = "        _enc.EncodeDecision(decision, _episodeId, _stepId, autoSteps);"
    probe = "        HistoricalCapture.BeforeDecision(decision);\n"
    if mode == "c-host":
        shutil.copyfile(OUT / "TurnProof.cs", protocol.with_name("TurnProof.cs"))
        probe = "        TurnProof.Install();\n" + probe
    protocol.write_text(replace_once(body, encoder, probe + encoder),
                        encoding="utf8", newline="\n")
    capture = (CEILING01 / "HistoricalCapture.cs").read_text(encoding="utf8")
    capture = replace_once(capture, "        LiveHotRootProbe.Capture(decision, combat);\n", "")
    capture = capture.replace("CEILING01_HOST_", "CEILING02_HOST_")
    capture = replace_once(capture, "            sequence = decision.Sequence,",
                           "            proof = NativeProof.Extra(decision, combat),\n"
                           "            sequence = decision.Sequence,")
    protocol.with_name("HistoricalCapture.cs").write_text(capture, encoding="utf8", newline="\n")
    shutil.copyfile(OUT / "NativeProof.cs", protocol.with_name("NativeProof.cs"))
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
