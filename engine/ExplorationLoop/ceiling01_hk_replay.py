"""Validate independent potion-route replay in the existing v0.113.1 HK1A control."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
from time import perf_counter, time_ns

from ceiling0_cs import CLR, GAME_1131
from ceiling01_host import DOTNET
from ceiling01_paths import CEILING0, OUT, RAW, REPO, checked, pin, read, save


def validate_archived_choices(app, root, env):
    fixture = (REPO.parent / "sts2-cli/logs/hk1a-sample-4"
               / "ae2e131bb29b29bba4fba346debfd7537f1a8f47307706761b9ce0ba6a433e57")
    dest = root / "archived-choice"
    dest.mkdir()
    for name in ("request.json", "route-2000.json", "replay-2000.json"):
        shutil.copyfile(fixture / name, dest / name)
    request, route, previous = (dest / name for name in ("request.json", "route-2000.json", "replay-2000.json"))
    baseline = read(previous)
    valid = dest / "cold-replay.json"
    result = execute([CLR, app, "--hk1a", "replay", request, valid, 2000, route],
                     dest, dest / "cold-replay.log", 45, env)
    verified = read(valid)
    assert result["exit"] == 0 and verified["status"] == "native_win"
    assert all(verified[k] == baseline[k] for k in ("identity", "frames", "lockedHp", "hp"))
    corrupt = read(route)
    planned = [a for a in corrupt["Actions"] if a["Choice"]]
    assert len(planned) == 2
    planned[0]["Choice"]["Cards"][0]["CardId"] = "UNAVAILABLE_CHOICE_TEST"
    forged = dest / "unavailable-choice.json"
    save(forged, corrupt)
    invalid = dest / "invalid-replay.json"
    rejection = execute([CLR, app, "--hk1a", "replay", request, invalid, 2000, forged],
                        dest, dest / "invalid-replay.log", 45, env)
    assert rejection["exit"] != 0 and not invalid.is_file()
    assert b"NativeChoicePlanMismatchException" in checked(rejection["log"])[1]
    return {"status": "native_win", "encounter": "TURRET_OPERATOR_WEAK", "planned_choices": len(planned),
            "actions": len(corrupt["Actions"]), "locked_hp": verified["lockedHp"], "post_hp": verified["hp"],
            "result": result, "rejected": rejection, "assets": [pin(p) for p in (request, route, previous, valid, forged)]}


def replace_one(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


def patch(source):
    path = source / "Oracle.cs"
    original = path.read_text(encoding="utf8")
    changed = replace_one(original, "        var options = new HarnessOptions",
        "        using var request = JsonDocument.Parse(File.ReadAllBytes(input));\n"
        '        string potionPolicy = request.RootElement.TryGetProperty("potion_policy", out var p)\n'
        '            ? p.GetString() ?? throw new ArgumentException("Missing potion policy") : "Disabled";\n'
        '        if (potionPolicy is not ("Disabled" or "Smart" or "RequireAtLeastOne"))\n'
        '            throw new ArgumentException("Unsupported potion policy");\n'
        "        var options = new HarnessOptions")
    changed = replace_one(changed, 'PotionPolicy = "Disabled"', "PotionPolicy = potionPolicy")
    changed = replace_one(changed, "        var request = JsonDocument.Parse(File.ReadAllBytes(input));\n", "")
    changed = replace_one(changed, "                    else\n                        throw new InvalidOperationException($\"Unexpected action {action.Kind}\");",
        "                    else if (action.Kind == PlanActionKind.UsePotion)\n"
        "                        native = OraclePotionBinding.Resolve(player, action, target);\n"
        "                    else\n                        throw new InvalidOperationException($\"Unexpected action {action.Kind}\");")
    changed = replace_one(changed, "            var diagnostics = new List<object>();",
        "            var diagnostics = new List<object>();\n            var potionSteps = new List<object>();")
    changed = replace_one(changed, "                    var selector = new PlanDrivenCardSelector(choices);",
        "                    var selector = new PlanDrivenCardSelector(choices);\n"
        "                    var beforePotion = action.Kind == PlanActionKind.UsePotion ? Snapshot() : null;")
    changed = replace_one(changed, "                    frames.Add(outcome == HotCombatOutcome.Ongoing",
        "                    if (beforePotion is not null)\n"
        "                        potionSteps.Add(new { step = frames.Count, action.PotionSlot, action.PotionId,\n"
        "                            action.TargetCombatId, before = beforePotion, after = Snapshot(), choices });\n"
        "                    frames.Add(outcome == HotCombatOutcome.Ongoing")
    changed = replace_one(changed, "frames, diagnostics, initial, locked, callback, post,",
                         "frames, diagnostics, initial, locked, callback, post, potionSteps, potionPolicy,")
    path.write_text(changed, encoding="utf8")
    shutil.copyfile(OUT / "OraclePotionBinding.cs", source / "OraclePotionBinding.cs")
    return path


def execute(argv, cwd, log, timeout, env):
    start = perf_counter()
    with log.open("wb") as out:
        try:
            process = subprocess.run(list(map(str, argv)), cwd=cwd, env=env, stdout=out,
                                     stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW,
                                     timeout=timeout)
            code = process.returncode
        except subprocess.TimeoutExpired:
            code = 124
    return {"exit": code, "wall_s": perf_counter() - start, "log": pin(log)}


def run(reuse_build=False):
    started = perf_counter()
    build = read(REPO.parent / "sts2-cli/logs/hk1a-final-build/build.json")
    old_cs = read(CEILING0 / "cs.json")
    runtime = checked(old_cs["runtime"])[0]
    game = runtime.parent
    assert pin(game / "sts2.dll")["sha256"] == GAME_1131
    root = RAW / "hk-native-potion" / str(time_ns())
    root.mkdir(parents=True)
    env = dict(os.environ, DOTNET_CLI_HOME=str(root / "dotnet-home"), NUGET_PACKAGES=str(root / "nuget"),
               DOTNET_CLI_TELEMETRY_OPTOUT="1", MSBUILDDISABLENODEREUSE="1", DOTNET_PROCESSOR_COUNT="1")
    receipt = OUT / "hk-native-potion.json"
    report = {"scope": "v0.113.1 counterfactual engineering fixture based on an already-opened control",
              "game": pin(game / "sts2.dll"), "verified_prior_runtime": pin(runtime),
              "budget_ms": 10000, "historical_target_bosses": 0}
    if reuse_build:
        previous = read(receipt)
        app = checked(previous["harness"])[0]
        if previous.get("replay_status") == "native_win":
            previous["archived_choice_control"] = validate_archived_choices(app, root, env)
            save(receipt, previous)
            return
        report.update(build=previous["build"], patch=previous["patch"],
                      prior_replay_attempt=previous.get("solve"))
    else:
        source = root / "OfflineSearchHarness"
        origin = Path(build["tree"]) / "tools/search/OfflineSearchHarness"
        shutil.copytree(origin, source, ignore=shutil.ignore_patterns("bin", "obj"))
        report["patch"] = pin(patch(source))
        original = read(Path(build["dll"]).with_suffix(".runtimeconfig.json"))["runtimeOptions"]["configProperties"]
        packages = root / "packages"
        packages.mkdir()
        local = REPO.parent / "sts2-cli/logs/nuget-packages"
        for package in ("microsoft.netcore.app.ref", "microsoft.aspnetcore.app.ref",
                        "microsoft.netcore.app.host.win-x64", "microsoft.windowsdesktop.app.ref", "krafs.publicizer"):
            for pkg in (local / package).glob("*/*.nupkg"):
                shutil.copyfile(pkg, packages / pkg.name)
        appdir = root / "bin"
        settings = [f"-p:{key}={value}" for key, value in original.items() if key in {
            "RitsuLibDir", "RitsuLibCompatDir", "RitsuLibSharedDir", "CombatSolverDll"}]
        settings += [f"-p:Sts2DataDir={game}", f"-p:RitsuWorkshopRoot={Path(original['RitsuLibSharedDir']).parent}",
                     f"-p:CombatSolverRepositoryRoot={root}", "-p:NuGetAudit=false", "-p:UseSharedCompilation=false"]
        report["build"] = execute([DOTNET, "build", source / "OfflineSearchHarness.csproj", "-c", "Release",
            "--source", packages, "-m:1", "-nodeReuse:false", "-o", appdir, *settings], source, root / "build.log", 150, env)
        save(receipt, report)
        if report["build"]["exit"]:
            return
        app = appdir / "OfflineSearchHarness.dll"
    report["harness"] = pin(app)
    case = next(c for c in old_cs["records"] if c["encounter"] == "HAUNTED_SHIP_NORMAL")
    request = read(checked(case["root"])[0])
    assert not any(request["spec"]["potions"])
    request["spec"]["schema"] = 2
    request["spec"]["potions"] = ["FLEX_POTION", None, None]
    request["potion_policy"] = "RequireAtLeastOne"
    src = root / "request.json"
    route = root / "route.json"
    save(src, request)

    def invoke(mode, r, label=None):
        label = label or mode
        out = root / (label + ".json")
        argv = [CLR, app, "--hk1a", mode, src, out, 10000, r]
        stage = execute(argv, root, root / (label + ".log"), 45, env)
        stage["result"] = pin(out) if out.is_file() else None
        return stage, read(out) if out.is_file() else None

    report["request"] = pin(src)
    report["solve"], searched = invoke("solve", route)
    if searched and searched["route"]:
        save(route, searched["route"])
        report["route"] = pin(route)
        report["replay"], replayed = invoke("replay", route)
        if replayed:
            assert searched["identity"] == replayed["identity"]
            assert replayed["status"] == "native_win"
            assert replayed["potionSteps"]
            assert "FLEX_POTION" not in replayed["post"]["Potions"]
            report["verified_potion_steps"] = replayed["potionSteps"]
            report["replay_status"] = replayed["status"]
            report["locked_hp"] = replayed["lockedHp"]
            report["post_hp"] = replayed["hp"]
            corrupted = next(action for action in searched["route"]["Actions"] if action["PotionId"] == "FLEX_POTION")
            corrupted["PotionId"] = "DEXTERITY_POTION"
            bad_route = root / "mismatched-potion.json"
            save(bad_route, searched["route"])
            report["negative_route"] = pin(bad_route)
            report["negative_replay"], _ = invoke("replay", bad_route, "invalid-potion")
            assert report["negative_replay"]["exit"] != 0
            assert b"Potion identity mismatch in belt slot" in checked(report["negative_replay"]["log"])[1]
    report["wall_s"] = perf_counter() - started
    if report.get("replay_status") == "native_win":
        save(receipt, report)
        report["archived_choice_control"] = validate_archived_choices(app, root, env)
    save(receipt, report)
    print("HK1A v0.113.1 engineering potion replay", report.get("replay_status", "no certified route"), flush=True)


if __name__ == "__main__":
    run(sys.argv[1:] == ["--reuse-build"])
