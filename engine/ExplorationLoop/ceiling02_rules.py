"""One-action rule witnesses in the original installed game and the isolated Rust rules."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import os
import subprocess
import sys
from time import perf_counter, time_ns

from ceiling0_sn import CLR9, FLAGS
from ceiling01_capture import dependencies
from ceiling02_paths import CEILING1, OUT, RAW, REPO, artifact, checked, pin, read, save


def official_case(case, directory, host):
    from spire.host import HostConfig, HostProcess
    from spire.schema import ResetFlag
    kind, amount, upgrade = case
    target_card = "MY_SHINIES" if kind == "shinies" else "STRIKE_IRONCLAD"
    root = RAW / "rule-host"
    proof = directory / "fixture.private.jsonl"
    env = dict(os.environ, CEILING02_HOST_PRIVATE=str(proof), CEILING02_RULE_FIXTURE=f"{kind},{amount},{upgrade}",
               DOTNET_PROCESSOR_COUNT="1")
    env.pop("CEILING02_HOST_SEED", None)
    log = directory / "official.log"
    args = [CLR9, host, "--serve", "--game-dir", root / "game", "--vocab-dir", root / "vocab"]
    cfg = HostConfig(command=tuple(map(str, args)), cwd=str(root), env=env, name=f"rule-{kind}-{amount}-{upgrade}",
                     log_path=str(log), start_timeout=45, reset_timeout=45, max_restarts=0)
    cid = read(root / "vocab/vocab.json")["categories"]["character"]["entries"].index("IRONCLAD")
    start = perf_counter()
    with HostProcess(cfg) as process:
        frame = process.reset(705316, [cid], 10, flags=FLAGS & ~int(ResetFlag.AUTO_SINGLE))
        assert not frame.is_terminal
        before = json.loads(proof.read_text(encoding="utf8").splitlines()[-1])
        assert before["decision"] == "Combat"
        action = max([action for action in before["proof"]["actions"]
                      if (action.get("entity") or {}).get("id") == target_card and action["verb"] == "PlayCard"],
                     key=lambda a: a["hand"])
        assert action["entity"]["level"] == upgrade
        result = process.step(action["row"])
        assert not result.is_terminal
        after = json.loads(proof.read_text(encoding="utf8").splitlines()[-1])
    old, final = (r["proof"]["enemies"][0] for r in (before, after))
    report = {"gold": before["player"]["Gold"], "hp": old["hp"], "block": old["block"],
              "hp_loss": old["hp"] - final["hp"], "block_loss": old["block"] - final["block"],
              "observed_kind": target_card, "wall_s": perf_counter() - start, "proof": pin(proof), "log": pin(log)}
    return report


def run():
    dependencies()
    host = checked(read(OUT / "build-rule-host.json")["binary"])[0]
    native = checked(read(OUT / "build-rules.json")["binary"])[0]
    fixtures = [("shinies", gold, upgrade) for gold, upgrade in ((0, 0), (24, 0), (25, 0), (25, 1), (99, 1))]
    fixtures += [("hard_to_kill", block, 0) for block in (0, 3, 6)]
    batch = RAW / "rules" / str(time_ns())
    batch.mkdir(parents=True)

    def one(item):
        i, case = item
        path = batch / f"{i:02}"
        path.mkdir()
        data = {"rule": case[0], "amount": case[1], "upgrade": case[2]}
        try:
            official = official_case(case, path, host)
            data.update({k: official[k] for k in ("gold", "hp", "block")})
            command = [native, json.dumps(data, separators=(",", ":"))]
            result = subprocess.run(command, capture_output=True, cwd=REPO, timeout=30,
                                    creationflags=subprocess.CREATE_NO_WINDOW, check=True)
            scores = [json.loads(line) for line in result.stdout.splitlines()]
            assert [row["game"] for row in scores] == ["v0.113.0", "v0.114.0"]
            matched = all(scores[1][key] == official[key] for key in ("hp_loss", "block_loss"))
            output = {"input": data, "official": official, "rust": scores, "matched": matched}
        except Exception as exc:
            output = {"input": data, "status": "fixture_error", "error": type(exc).__name__, "detail": str(exc)[:650],
                      "assets": [pin(p) for p in path.iterdir() if p.is_file()]}
        save(path / "witness.json", output)
        return output

    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(one, enumerate(fixtures)))
    save(OUT / "rules.json", {"cases": len(results), "v114_matches": sum(r.get("matched", False) for r in results),
         "scope": "synthetic treatment fixtures only; no training or natural panel selection", "records": results})
    print([r.get("matched", r.get("status")) for r in results], flush=True)


def leakage():
    from spire.schema import ResetFlag
    receipt = artifact("build-official.json") if CEILING1 else read(OUT / "build-official.json")
    binary = checked(receipt["binary"])[0]
    host = binary.parents[2] if CEILING1 else RAW / "official-host"
    log = RAW / f"official-leakage-{time_ns()}.log"
    flags = FLAGS & ~int(ResetFlag.AUTO_SINGLE)
    env = {key: value for key, value in os.environ.items()
           if not key.startswith(("CEILING02_HOST_", "CEILING02_RULE_"))}
    env["DOTNET_PROCESSOR_COUNT"] = "2"
    start = perf_counter()
    with log.open("wb") as stream:
        process = subprocess.run([CLR9, binary, "obs", "--leak-test", "--runs", "2", "--every", "3",
                                  "--reset-flags", str(flags), "--game-dir", host / "game", "--vocab-dir", host / "vocab"],
                                 cwd=host, env=env, stdout=stream, stderr=subprocess.STDOUT,
                                 creationflags=subprocess.CREATE_NO_WINDOW, timeout=150)
    save(OUT / "leakage.json", {"host": receipt["binary"], "observer": receipt["observer"], "flags": flags,
                               "exit": process.returncode, "wall_s": perf_counter() - start, "log": pin(log)})
    process.check_returncode()


if __name__ == "__main__":
    if sys.argv[1:] == ["--leak"]:
        dependencies()
        leakage()
    else:
        run()
