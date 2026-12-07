"""Build a separate official Advisor host with a local recovery-only seed transport."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
from time import perf_counter, time_ns

from ceiling01_paths import CEILING0, DEPS, OUT, RAW, REPO, pin, read, save
from ceiling0_sn import CLR9

SOURCE = DEPS / "v2.2-host-advisor9"
DOTNET = Path("C:/Program Files/dotnet/dotnet.exe")
GAME_1131 = "62ecbe91093e1fa862de4329aac865209dcb297804caf0f0520d92d8c0b4a9c3"


def patch(root):
    protocol = root / "SpireHost.Obs/Protocol/ProtocolServer.cs"
    body = protocol.read_text(encoding="utf8")
    start = "        if (c.SeedPresent)\n"
    capture = "        _enc.EncodeDecision(decision, _episodeId, _stepId, autoSteps);"
    assert body.count(start) == body.count(capture) == 1
    body = body.replace(start, "        if (HistoricalCapture.Seed is string archivedSeed)\n"
                        "        {\n            seed = archivedSeed;\n        }\n        else if (c.SeedPresent)\n")
    body = body.replace(capture, "        HistoricalCapture.BeforeDecision(decision);\n" + capture)
    protocol.write_text(body, encoding="utf8")
    for name in ("HistoricalCapture.cs", "LiveHotRootProbe.cs"):
        shutil.copyfile(OUT / name, protocol.with_name(name))
    return protocol


def run(mode):
    if mode not in {"control-1140", "root-capture-1140", "oracle-1140", "abi-1131"}:
        raise ValueError(mode)
    root = RAW / "hosts" / mode
    shutil.copytree(SOURCE, root, dirs_exist_ok=True, ignore=shutil.ignore_patterns("out", "obj", "bin"))
    protocol = patch(root)
    managed = root / "game/sts2.dll"
    official = read(CEILING0 / "sn-host-advisor9.json")
    assert pin(managed)["sha256"] == official["game"]["sha256"]
    report = {"mode": mode, "recovery_only": True, "timestamps": [], "protocol": pin(protocol)}
    out = OUT / f"host-{mode}.json"
    env = dict(os.environ, DOTNET_CLI_HOME=str(root / "dotnet-home"),
               DOTNET_CLI_TELEMETRY_OPTOUT="1", MSBUILDDISABLENODEREUSE="1")
    common = ["-c", "Release", "--source", DEPS / "nuget", "-m:1", "-nodeReuse:false",
              "-p:UseSharedCompilation=false", "-p:NuGetAudit=false"]

    def step(label, args, timeout=360):
        log = root / f"{label}-{time_ns()}.log"
        started = perf_counter()
        with log.open("wb") as sink:
            try:
                code = subprocess.run([str(arg) for arg in args], cwd=root, env=env, stdout=sink,
                    stderr=subprocess.STDOUT, timeout=timeout, creationflags=subprocess.CREATE_NO_WINDOW).returncode
            except subprocess.TimeoutExpired:
                code = 124
        report["timestamps"].append({"step": label, "exit": code, "wall_s": perf_counter() - started, "log": pin(log)})
        save(out, report)
        print(label, code, log, flush=True)
        return code == 0

    if mode == "abi-1131":
        shutil.copyfile(REPO.parent / "sts2-cli/lib/sts2.dll", managed)
        assert pin(managed)["sha256"] == GAME_1131
        report["compile_reference_only"] = True
        report["resources"] = "v0.114.0 auxiliary references, no attempt to boot with mixed resources"
        report["managed"] = pin(managed)
        if not step("publicizer-build", [DOTNET, "build", "tools/Publicizer/Publicizer.csproj", *common]):
            return
        if not step("publicize", [CLR9, root / "out/bin/Publicizer/release/Publicizer.dll", managed,
                    root / "publicized/sts2.dll", "--expect-sha256", GAME_1131]):
            return
    else:
        report["managed"] = pin(managed)
        report["release_info"] = pin(root / "game/release_info.json")
        report["localization"] = pin(root / "game/fair-localization-eng.json")
    if step("host-build", [DOTNET, "build", "SpireHost/SpireHost.csproj", *common]):
        report["host"] = pin(root / "out/bin/SpireHost/release/SpireHost.dll")
    save(out, report)


if __name__ == "__main__":
    run(sys.argv[1])
