"""Unassisted official SN Act 1 production and source-world receipts."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from datetime import datetime
from functools import partial
import gzip
import json
import os
from pathlib import Path
import sys
from time import perf_counter, time_ns

from ceiling01_capture import dependencies
from ceiling02_binding import Difference
import ceiling02_pair
from ceiling02_pair import JsonPipe, Official, payload_hash
from ceiling02_paths import CEILING1_OUT, CEILING03, OUT, PREVIOUS, RAW, REPO, checked, digest, pin, read, save
from ceiling1_panel import BOSSES

PILOT = tuple(range(4197172000, 4197172012))
FORMAL = tuple(range(4197173000, 4197173240))
SCORE_SCRIPT = Path(ceiling02_pair.__file__)


def source_plan():
    path = OUT / "source-plan.json"
    normal = sorted(FORMAL, key=lambda seed: digest(["rep16-ceiling2-source", seed]))
    prior = set()
    for folder, name in ((PREVIOUS, "world-plan.json"), (CEILING03, "fresh-plan.json"), (CEILING1_OUT, "source-plan.json")):
        prior.update(read(folder / name)["sources"])
    assert not (prior & set([*PILOT, *FORMAL])) and not (set(PILOT) & set(FORMAL))
    plan = {"pilot": list(PILOT), "sources": normal, "source_identity": "C2A{source}",
            "order": "digest ordered independently of policy results; prefix of common ordered sources",
            "encounters": list(BOSSES), "production": "each frozen source policy independently until Boss or true death",
            "selection": "separate per-origin encounter strata retain earliest natural arrivals; no success filters",
            "slots_per_origin_boss": 16, "jbs": "0.3 frozen JB-114 with 5C outside",
            "sns": "official EMA CPU FP32, Advisor 32 tables, CEILING-1 flags"}
    if not path.is_file():
        save(path, dict(plan, frozen_at=datetime.now().astimezone().isoformat()))
    current = read(path)
    assert all(current[k] == v for k,v in plan.items())
    return current


def official_terminal(frame):
    from spire.schema import G, SeatCol, Table, TerminalReason

    reason = TerminalReason(int(frame.gvals[G.TERMINAL_REASON])).name
    status = "death" if reason == "DEATH" else "nondeath_terminal"
    hp = int(frame.table(Table.SEATS)[0, SeatCol.HP])
    return {"status": status, "reason": reason, "hp": 0 if status == "death" else hp}


def scorer(directory):
    # The scorer inherits no host proof or seed variables and receives only the
    # official public packet, previous public action, and decision index.
    environment = {key: value for key, value in os.environ.items() if not key.startswith("CEILING02_HOST_")}
    return JsonPipe([sys.executable, "-u", SCORE_SCRIPT, "--score"], directory / "score.stderr.log", environment)


def official_source(seed, directory, replay=None, act_to_boss=True):
    from spire.schema import G

    begun = perf_counter()
    directory.mkdir(parents=True)
    steps = []
    infer = 0.0
    state = initial = None
    end = {"status": "unresolved"}
    raw_observations = directory / "observations.public.jsonl.gz"
    try:
        with ExitStack() as ctx:
            host = ctx.enter_context(Official(seed, directory))
            score = ctx.enter_context(scorer(directory)) if replay is None else None
            archive = ctx.enter_context(gzip.open(raw_observations, "wt", compresslevel=1, encoding="utf8"))
            frame = host.reset()
            previous = -1
            while len(steps) < 1100:
                if frame.is_terminal:
                    end = official_terminal(frame)
                    break
                state = host.state(frame)
                assert frame.hdraw is None and state["seed"] == f"C2A{seed}" and state["ascension"] == 10
                if initial is None:
                    initial = {"public": payload_hash(frame), "native": digest(state)}
                if act_to_boss and state["room"] in BOSSES and bool(frame.gvals[G.IN_COMBAT]):
                    end = {"status": "boss_entrance", "encounter": state["room"], "floor": state["floor"],
                           "public": payload_hash(frame), "native": digest(state), "decision": state["decision"]}
                    save(directory / "boss-root.private.json.gz", state)
                    break
                i = len(steps)
                public_hash = payload_hash(frame)
                if replay is None:
                    scores = score.ask({"frame": bytes(frame.payload).hex(), "previous": previous, "decision": i})
                    if "error" in scores:
                        raise Difference("sn_official_policy_refused", decision=state["decision"], detail=scores)
                    infer += scores["cpu_wall_s"]
                    row = scores["row"]
                else:
                    expected = replay["steps"][i]
                    if expected["public"] != public_hash or expected["native"] != digest(state):
                        raise Difference("source_cold_native_delta", step=i, decision=state["decision"])
                    row = expected["row"]
                    scores = None
                binding = state["proof"]["actions"][row]
                assert binding["row"] == row
                archive.write(json.dumps({"frame": bytes(frame.payload).hex(), "previous": previous,
                                          "decision": i, "row": row}, separators=(",", ":")) + "\n")
                steps.append({"row": row, "public": public_hash, "native": digest(state), "decision": state["decision"],
                              "room": state["room"], "floor": state["floor"], "action": binding, "scores": scores})
                frame = host.step(binding)
                previous = row
            original_step_s = host.execution_s
        if replay is not None and (end != replay["end"] or len(steps) != len(replay["steps"])):
            raise Difference("source_cold_terminal_delta", actual=end, expected=replay["end"],
                             actual_steps=len(steps), expected_steps=len(replay["steps"]))
    except Difference as exc:
        end = {"status": exc.category, "first_difference": exc.evidence}
        original_step_s = 0 if "host" not in locals() else host.execution_s
    except Exception as exc:
        end = {"status": "official_interface_exception", "error": type(exc).__name__, "detail": str(exc)[:1000]}
        original_step_s = 0 if "host" not in locals() else host.execution_s
    result = {"seed": seed, "end": end, "initial": initial, "steps": steps,
              "cost": {"inference_s": infer, "original_step_s": original_step_s, "wall_s": perf_counter() - begun}}
    save(directory / "receipt.private.json.gz", result)
    return result


def run_set(seeds, name, workers):
    dependencies()
    folder = RAW / "sn-sources" / name
    folder.mkdir(parents=True, exist_ok=True)
    start = perf_counter()

    def one(seed):
        recipe = folder / str(seed)
        summary = recipe / "result.json"
        if summary.is_file():
            return read(summary)
        # Evidence directories are unique if resuming an interrupted assignment.
        attempt = recipe / f"attempt-{time_ns()}"
        raw = official_source(seed, attempt / "sn")
        if raw["end"]["status"] in {"boss_entrance", "death"}:
            proof = official_source(seed, attempt / "cold", replay=raw)
        else:
            proof = None
        result = {"seed": seed, "end": raw["end"], "steps": len(raw["steps"]), "cost": raw["cost"],
                  "cold_cost": None if proof is None else proof["cost"],
                  "cold_verified": proof is not None and proof["end"] == raw["end"] and len(proof["steps"]) == len(raw["steps"]),
                  "cold_status": None if proof is None else proof["end"],
                  "tape": pin(attempt / "sn/receipt.private.json.gz"),
                  "assets": [pin(p) for p in attempt.glob("*/*") if p.is_file()]}
        save(summary, result)
        print(name, seed, raw["end"]["status"], raw["end"].get("encounter"), len(raw["steps"]),
              "cold=" + str(result["cold_verified"]), flush=True)
        return result

    with ThreadPoolExecutor(workers) as pool:
        results = list(pool.map(one, seeds))
    save(OUT / f"sn-{name}.json", {"assigned": len(seeds), "wall_s": perf_counter() - start,
                                   "workers": workers, "results": results})


if __name__ == "__main__":
    command, *args = sys.argv[1:]
    plan = source_plan()
    if command == "pilot":
        run_set(plan["pilot"], "pilot", 6)
    elif command == "formal":
        scale = read(OUT / "scale.json")
        assert scale["source_order_sha256"] == digest(plan)
        run_set(scale["sources"], "formal", scale["workers"])
    else:
        raise ValueError(command)
