"""Official CPU FP32 replays of already opened controls, without a private host channel."""
from hashlib import sha256
import os
import subprocess
from time import perf_counter, time_ns

from ceiling0_sn import CLR9, FLAGS
from ceiling0_sn_probe import SCORE_ATOL, library
from ceiling01_paths import CEILING0, DEPS, OUT, RAW, checked, pin, read, save


def public_body(payload, time_index, word):
    offset = time_index * word
    return payload[:offset] + payload[offset + word:]


def control(model, engine_factory, case, argv, cwd, dest):
    from spire.host import HostConfig, HostProcess
    from spire.schema import G, H, WORD, ResetFlag, SeatCol, Table
    assert model.reset_flags == FLAGS and not FLAGS & int(ResetFlag.HIDDEN)
    engine = engine_factory.from_loaded_model(model, ux_guard=False, allow_auto_switch=False)
    archived = read(checked(case["physical"])[0])
    frames = list(map(bytes.fromhex, archived["frames"]))
    reference = archived["first"]["rows"]
    env = {key: value for key, value in os.environ.items()
           if not key.startswith(("CEILING01_HOST_", "CEILING01_ORACLE_"))}
    env["DOTNET_PROCESSOR_COUNT"] = "1"
    log = dest / f"control-{case['seed']}.stderr.log"
    cfg = HostConfig(command=argv, cwd=str(cwd), env=env, name="public-score", start_timeout=45,
                     reset_timeout=45, max_restarts=0, verify_hashes=True, log_path=str(log))
    started = perf_counter()
    records = []
    previous = -1
    with HostProcess(cfg) as host:
        frame = host.reset(case["seed"], [model.vocab.id("character", "IRONCLAD")], 10, flags=FLAGS)
        for i, item in enumerate(reference):
            assert not frame.is_terminal and frame.hdraw is None
            payload = bytes(frame.payload)
            assert public_body(payload, int(H.HOST_US), WORD) == public_body(frames[i], int(H.HOST_US), WORD)
            t = perf_counter()
            scored = engine.infer(req_id=i, game="control-public", frame_bytes=payload, prev_action=previous)
            elapsed = perf_counter() - t
            assert scored["ok"] and not scored["ux_guard_enabled"]
            actual = [(a["row"], a["prob"]) for a in scored["actions"] if not a["banned"]]
            expected = [(a["row"], a["prob"]) for a in item["response"]["actions"] if not a["banned"]]
            assert len(actual) == len(expected)
            assert actual[0][0] == expected[0][0] == item["row"]
            errors = [abs(x[1] - y[1]) for x, y in zip(sorted(actual), sorted(expected), strict=True)]
            assert [x[0] for x in sorted(actual)] == [x[0] for x in sorted(expected)]
            assert max(errors, default=0) <= SCORE_ATOL
            action = frame.table(Table.ACTIONS)[item["row"]].tolist()
            assert action == item["binding"]
            records.append({"step": i, "rooted_frame": sha256(public_body(payload, int(H.HOST_US), WORD)).hexdigest(),
                            "binding": action, "row": item["row"], "max_probability_error": max(errors, default=0),
                            "scores": actual, "wall_s": elapsed})
            frame = host.step(item["row"])
            previous = item["row"]
        assert frame.hdraw is None and not frame.gvals[G.IN_COMBAT]
        assert public_body(bytes(frame.payload), int(H.HOST_US), WORD) == public_body(
            bytes.fromhex(archived["final"]), int(H.HOST_US), WORD)
        hp = int(frame.table(Table.SEATS)[0, SeatCol.HP])
        assert hp == case["hp"]
    path = dest / f"control-{case['seed']}.public.json"
    save(path, records)
    return {"seed": case["seed"], "scored": len(records), "hp": hp, "matches": len(records),
            "max_probability_error": max(r["max_probability_error"] for r in records),
            "cpu_inference_s": sum(r["wall_s"] for r in records), "wall_s": perf_counter() - started,
            "ledger": pin(path), "stderr": pin(log)}


def run():
    torch, engine, load_model = library()
    assert torch.get_float32_matmul_precision() == "highest"
    host = read(OUT / "host-control-1140.json")
    exe = checked(host["host"])[0]
    cwd = RAW / "hosts/control-1140"
    weights = read(CEILING0 / "weights-v2.2.json")
    started = perf_counter()
    model = load_model(checked(weights)[0], device=torch.device("cpu"), vocab_dir=DEPS / "advisor-v1.7.4/vocab")
    load_time = perf_counter() - started
    dest = RAW / "sn-public-control" / str(time_ns())
    dest.mkdir(parents=True)
    base = tuple(map(str, [CLR9, exe, "--serve", "--game-dir", cwd / "game", "--vocab-dir", cwd / "vocab",
                           "--max-decisions", 180, "--turn-cap", 35]))
    records = [control(model, engine, case, base, cwd, dest)
               for case in read(CEILING0 / "sn-play-advisor9.json")["records"]]
    leakage = dest / "official-leakage.log"
    environment = {key: value for key, value in os.environ.items()
                   if not key.startswith(("CEILING01_HOST_", "CEILING01_ORACLE_"))}
    with leakage.open("wb") as log:
        process = subprocess.run([CLR9, exe, "obs", "--leak-test", "--runs", "2", "--every", "3",
                                  "--reset-flags", str(FLAGS), "--game-dir", cwd / "game", "--vocab-dir", cwd / "vocab"],
                                 cwd=cwd, env=environment, stdout=log, stderr=subprocess.STDOUT,
                                 creationflags=subprocess.CREATE_NO_WINDOW, timeout=150)
    save(OUT / "sn-public-control.json", {"scope": "same official v0.114.0 engineering controls only",
         "original_v01130_paired_battles": 0, "cpu_fp32": True, "host": host["host"], "weights": weights,
         "load_s": load_time, "records": records, "wall_s": perf_counter() - started,
         "leak_test": {"exit": process.returncode, "log": pin(leakage)}})
    process.check_returncode()
    print("Official public control decisions", sum(r["scored"] for r in records), flush=True)


if __name__ == "__main__":
    run()
