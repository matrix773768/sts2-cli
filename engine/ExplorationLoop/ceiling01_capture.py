"""Offline cross-version prefix comparison with semantic action bindings."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
import re
import sys
from time import perf_counter, time_ns

from ceiling0_sn import CLR9, FLAGS
from ceiling01_paths import CEILING0, DEPS, OUT, RAW, checked, pin, read, save


def node_map(rows):
    return {(node["col"], node["row"]): (node["type"], sorted(map(tuple, node["edges"]))) for node in rows}


def rust_map(rows):
    return {tuple(coord): (point_type, sorted(tuple(rows[idx][0]) for idx in edges))
            for coord, point_type, edges in rows}


def first_map_delta(rust, managed):
    for coord in sorted(rust.keys() | managed.keys(), key=lambda c: (c[1], c[0])):
        if rust.get(coord) != managed.get(coord):
            return {"coordinate_col_row": coord, "rust": rust.get(coord), "dotnet": managed.get(coord)}
    return None


def connected_map(nodes):
    starts = [coord for coord, (kind, _) in nodes.items() if kind == "Ancient" and coord[1] == 0]
    if len(starts) != 1:
        raise ValueError("expected one start node at row zero")
    pending = list(starts)
    reached = {}
    while pending:
        coord = pending.pop()
        if coord in reached:
            continue
        reached[coord] = nodes[coord]
        pending.extend(nodes[coord][1])
    return reached


def normalized_id(value):
    return re.sub(r"[^a-z0-9]", "", value.lower()) if value else value


def rng_alignment(rust, managed):
    pattern = (r"(\w+): Rng \{ seed: \d+, base: MegaRandom \{ s0: (\d+), s1: (\d+), "
               r"s2: (\d+), s3: (\d+) \}, counter: (\d+) \}")
    streams = {normalized_id(name): dict(zip(("state0", "state1", "state2", "state3", "counter"),
                                                   map(int, terms), strict=True))
               for name, *terms in re.findall(pattern, rust)}
    aliases = {"generation": "noncombatgeneration", "treasureroomrelics": "treasureroom"}
    result = {}
    for group in ("runRng", "playerRng"):
        for name, state in managed[group].items():
            key = normalized_id(name)
            found = streams.get(aliases.get(key, key))
            result[f"{group}.{name}"] = "unmapped" if found is None else "equal" if found == state else "different"
    return result


def compare(first, managed, expected_seed, source):
    run = first["run"]
    stats = {k: v["rust"] == v["dotnet"] for k, v in resources(run, managed).items()}
    stats.update(seed=managed["seed"] == expected_seed, ascension=managed["ascension"] == 10)
    all_rust, active_rust = rust_map(first["map"]), node_map(source["active_map"])
    new = node_map(managed["map"])
    direct = first_map_delta(all_rust, new)
    connected = first_map_delta(connected_map(active_rust), connected_map(new))
    options = [normalized_id(option["relic"]) for option in managed["eventOptions"] if option["Legal"]]
    rust_options = list(map(normalized_id, source["neow_offers"]))
    menu_match = None if None in options else Counter(options) == Counter(rust_options)
    return {"coarse_matches": stats, "map_all_rows_delta": direct, "map_reachable_delta": connected,
            "opening_rng": rng_alignment(source["run_rng"], managed),
            "neow_diagnostic": {"same_legal_relic_set": menu_match,
                                "rust": source["neow_offers"], "dotnet": managed["eventOptions"]},
            "rust_floor": run["floor"], "dotnet_act_floor": managed["floor"], "rust_phase": run["phase"],
            "rust_event": run["event"], "dotnet_decision": managed["decision"], "dotnet_room": managed["room"],
            "decision_0_confirmed_unequal": connected is not None or not all(stats.values()) or menu_match is False}


def resources(run, managed):
    player = managed["player"]
    rust_slots = [None] * run["belt_capacity"]
    for slot, name in zip(run["potion_slots"], run["potions"], strict=True):
        rust_slots[slot] = normalized_id(name)
    return {
        key: {"rust": rust, "dotnet": dotnet}
        for key, rust, dotnet in (
            ("hp", run["hp"], player["hp"]),
            ("max_hp", run["max_hp"], player["maxHp"]),
            ("gold", run["gold"], player["Gold"]),
            ("deck", [(normalized_id(c["kind"]), c["level"]) for c in run["deck"]],
             [(normalized_id(c["id"]), c["upgrade"]) for c in player["deck"]]),
            ("relics", [normalized_id(name) for name, _ in run["relics"]], list(map(normalized_id, player["relics"]))),
            ("potions", rust_slots, list(map(normalized_id, player["potions"]))),
        )
    }


def move_binding(frame, coord):
    from spire.schema import ActionCol, MapNodeCol, Table, Verb
    nodes = frame.table(Table.MAP_NODES)
    found = []
    for i, action in enumerate(frame.table(Table.ACTIONS)):
        if action[ActionCol.VERB] == Verb.TRAVEL and action[ActionCol.SRC_TABLE] == Table.MAP_NODES:
            node = nodes[action[ActionCol.SRC_ROW]]
            if (node[MapNodeCol.COL], node[MapNodeCol.ROW]) == tuple(coord):
                found.append(i)
    return found


def first_combat_deltas(state, managed, source):
    board = state["board"]
    player = managed["player"]
    rust_zones = source["physical_combat"]["zones"]
    dotnet_zones = {p["zone"].lower(): [row["card"] for row in p["cards"]] for p in player["piles"]}
    fields = dict(resources(state["run"], managed), energy={"rust": board["energy"], "dotnet": player["energy"]},
                  block={"rust": board["block"], "dotnet": player["block"]})
    for zone in rust_zones.keys() & dotnet_zones.keys():
        fields[zone] = {"rust": [(normalized_id(c["kind"]), c["upgrade"]) for c in rust_zones[zone]],
                        "dotnet": [(normalized_id(c["id"]), c["upgrade"]) for c in dotnet_zones[zone]]}
    fields["opponents"] = {
        "rust": [(normalized_id(re.fullmatch(r'MonsterId\("(.*?)"\)', c["kind"])[1]), c["hp"], c["max_hp"])
                 for c in board["enemies"]],
        "dotnet": [(normalized_id(c["id"]), c["CurrentHp"], c["MaxHp"]) for c in managed["enemies"]],
    }
    return {key: pair for key, pair in fields.items() if pair["rust"] != pair["dotnet"]}


def dependencies():
    if sys.version_info < (3, 11):
        import typing
        from pip._vendor import tomli
        from typing_extensions import Self
        sys.modules.setdefault("tomllib", tomli)
        typing.Self = Self
    sys.path.insert(0, str(DEPS / "advisor-v1.7.4/server"))
    import spire
    spire.__path__.append(str(DEPS / "v2.2/py/spire"))


def boot(run, root, host, ordinal, tape):
    from spire.host import HostConfig, HostProcess
    from spire.schema import ActionCol, G, ResetFlag, Table, Verb
    expected_seed = tape["canonical_seed"]
    dest = run / f"{ordinal:02}.host.private.jsonl"
    env = dict(os.environ, CEILING01_HOST_SEED=expected_seed, CEILING01_HOST_PRIVATE=str(dest),
               DOTNET_PROCESSOR_COUNT="1")
    log = run / f"{ordinal:02}.stderr.log"
    options = [CLR9, host, "--serve", "--game-dir", root / "game", "--vocab-dir", root / "vocab"]
    cfg = HostConfig(command=tuple(map(str, options)), cwd=str(root), env=env, name=f"historical-{ordinal}",
                     start_timeout=45, reset_timeout=45, max_restarts=0, log_path=str(log))
    assert not FLAGS & int(ResetFlag.HIDDEN)
    started = perf_counter()
    vocab = read(root / "vocab/vocab.json")
    character = vocab["categories"]["character"]["entries"].index("IRONCLAD")
    executed = []
    payloads = []
    index = 0
    followed = 0
    with HostProcess(cfg) as process:
        # There is no representable 17-character RESET seed. Only the local recovery host gets it.
        frame = process.reset(None, [character], 10, flags=FLAGS & ~int(ResetFlag.AUTO_SINGLE))
        opening = None
        while len(payloads) < 8 and index < len(tape["prefix"]):
            assert not frame.is_terminal and frame.hdraw is None
            payload = bytes(frame.payload)
            payloads.append(payload.hex())
            managed = json.loads(dest.read_text(encoding="utf8").splitlines()[-1])
            actions = frame.table(Table.ACTIONS)
            assert len(actions) == len(managed["actions"])
            item = tape["prefix"][index]
            state = item["state"]
            action = next(r["action"] for r in state["actions"] if r["native_id"] == item["chosen"])
            if opening is None:
                opening = compare(state, managed, expected_seed, tape["opening_private"])
                if opening["decision_0_confirmed_unequal"]:
                    status, delta = "confirmed_opening_difference", opening
                    break
            mismatch = {key: pair for key, pair in resources(state["run"], managed).items()
                        if pair["rust"] != pair["dotnet"]}
            if mismatch:
                status, delta = "resource_difference", mismatch
                break
            if state["board"] is not None and frame.gvals[G.IN_COMBAT]:
                start = tape["first_combat"]
                assert start["index"] == index
                delta = first_combat_deltas(state, managed, start["native"])
                status = "first_combat_difference" if delta else "first_combat_partial_match"
                break
            first = re.fullmatch(r"EventChoice \{ idx: (\d+) \}", action) if index == 0 else None
            move = re.fullmatch(r"Move \{ col: (-?\d+) \}", action)
            advance = True
            if first and opening["neow_diagnostic"]["same_legal_relic_set"]:
                relic = normalized_id(tape["opening_private"]["neow_offers"][int(first[1])])
                options = [f"ChooseOption(seat 0, EventOption#{option['Index']})"
                           for option in managed["eventOptions"] if option["Legal"] and normalized_id(option["relic"]) == relic]
                rows = [i for i, text in enumerate(managed["actions"]) if text in options]
                meaning = {"neow_relic": relic}
            elif move and managed["decision"] == "Map":
                coord = dict(state["map_moves"])[int(move[1])]
                rows = move_binding(frame, coord)
                meaning = {"map_col_row": coord}
            elif move and managed["eventOptions"] and len(actions) == 1 and any(
                    opt["IsProceed"] and opt["Legal"] for opt in managed["eventOptions"]
            ) and actions[0, ActionCol.VERB] == Verb.PROCEED:
                rows, advance, meaning = [0], False, {"synthetic_ui_proceed": True}
            else:
                status, delta = "binding_unavailable", {"rust_phase": state["run"]["phase"],
                    "dotnet_decision": managed["decision"], "rust_action": action, "dotnet_legal": managed["actions"]}
                break
            if len(rows) != 1:
                status, delta = "binding_unavailable", {"found": rows, "intended": meaning,
                                                        "dotnet_legal": managed["actions"]}
                break
            row = rows[0]
            executed.append({"rust_prefix_index": index if advance else None, "dotnet_action": managed["actions"][row],
                             "actual_row": row, "binding": meaning, "public_frame": sha256(payload).hexdigest()})
            frame = process.step(row)
            index += int(advance)
            followed += int(advance)
        else:
            status, delta = "engineering_probe_cap", {}
    frames = run / f"{ordinal:02}.wire.public.json.gz"
    save(frames, payloads)
    return {"status": status, "decision_index": index, "followed_archived_actions": followed,
            "opening": opening, "difference": delta, "applied": executed, "wall_s": perf_counter() - started,
            "evidence": {"public_frames": pin(frames), "private": pin(dest),
                         "stderr": pin(log) if log.is_file() else None}}


def run():
    dependencies()
    started = perf_counter()
    receipt = read(OUT / "host-root-capture-1140.json")
    root = RAW / "hosts/root-capture-1140"
    host = checked(receipt["host"])[0]
    roster = read(checked(read(CEILING0 / "source.json")["roster"])[0])
    tapes = read(checked(read(OUT / "rust-prefix.json")["tapes"][0])[0])
    dest = RAW / "prefix-diff" / str(time_ns())
    dest.mkdir(parents=True)

    def one(item):
        ordinal, (case, tape) = item
        assert case["seed"] == tape["seed"] and case["enc"] == tape["encounter"]
        try:
            result = boot(dest, root, host, ordinal, tape)
        except Exception as exc:
            log = dest / f"{ordinal:02}.stderr.log"
            private = dest / f"{ordinal:02}.host.private.jsonl"
            return {"id": case["id"], "ordinal": ordinal, "encounter": case["enc"], "status": "host_error",
                    "error": type(exc).__name__, "detail": str(exc)[:250],
                    "private": pin(private) if private.is_file() else None,
                    "private_log": pin(log) if log.is_file() else None}
        return {"id": case["id"], "ordinal": ordinal, "encounter": case["enc"], **result}

    with ThreadPoolExecutor(8) as pool:
        rows = list(pool.map(one, enumerate(zip(roster, tapes, strict=True))))
    assert len(rows) == 24
    save(OUT / "control-prefix-diff.json", {"scope": "cross-version engineering control only; no policy inference",
         "versions": ["Rust v0.113.0", ".NET v0.114.0"],
         "applied_actions": sum(len(row.get("applied", ())) for row in rows), "matched_boss_roots": 0,
         "method": "exact public binding of Neow relic and travel coordinates; stop at first discrepancy or unknown binding",
         "host": receipt["host"], "rows": rows, "totals": Counter(row["status"] for row in rows),
         "wall_s": perf_counter() - started})
    print("Cross-version opening prefix control", Counter(row["status"] for row in rows), flush=True)


if __name__ == "__main__":
    run()
