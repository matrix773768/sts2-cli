"""Differential native validation and independently replayed fair policies."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from hashlib import sha256
import json
import os
import re
import subprocess
import sys
from time import perf_counter, time_ns

from ceiling0_sn import CLR9, FLAGS
from ceiling01_capture import connected_map, dependencies, first_map_delta, node_map, resources, rng_alignment
from ceiling02_binding import (Difference, canonical_native, completed_selection_wrapper, for_tape, name,
                               normalize_card, parts, same_menu)
from ceiling02_paths import CEILING0, DEPS, OUT, RAW, REPO, SEED_PREFIX, checked, digest, pin, read, save


class JsonPipe:
    def __init__(self, argv, err, env):
        self.error = err.open("wb")
        self.proc = subprocess.Popen(argv, cwd=REPO, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=self.error, creationflags=subprocess.CREATE_NO_WINDOW)
        self.err = err

    def ask(self, data):
        self.proc.stdin.write(json.dumps(data, separators=(",", ":")).encode() + b"\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if not line:
            raise Difference("worker_exit", code=self.proc.poll(), stderr=str(self.err))
        return json.loads(line)

    def __enter__(self):
        return self

    def __exit__(self, *ignored):
        self.proc.stdin.close()
        try:
            self.proc.wait(timeout=4)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        self.proc.stdout.close()
        self.error.close()


class Official:
    def __init__(self, seed, directory, turn_probe=False):
        from spire.host import HostConfig, HostProcess
        from spire.schema import ResetFlag
        path = RAW / ("c-host" if turn_probe else "official-host")
        exe = checked(read(OUT / ("build-c-host.json" if turn_probe else "build-official.json"))["binary"])[0]
        self.proof = directory / "official.private.jsonl"
        self.log = directory / "official.stderr.log"
        self.pick = directory / "replay-pick.pending"
        self.env = dict(os.environ, CEILING02_HOST_SEED=f"{SEED_PREFIX}{seed}",
                        CEILING02_HOST_PRIVATE=str(self.proof), CEILING02_HOST_PICK=str(self.pick),
                        DOTNET_PROCESSOR_COUNT="1")
        self.boundary_log = directory / "turn-boundary.private.jsonl"
        if turn_probe:
            self.env["CEILING02_HOST_C"] = str(self.boundary_log)
        args = [CLR9, exe, "--serve", "--game-dir", path / "game", "--vocab-dir", path / "vocab",
                "--max-decisions", "1400", "--turn-cap", "100"]
        self.host = HostProcess(HostConfig(command=tuple(map(str, args)), cwd=str(path), env=self.env,
            name="native-proof", start_timeout=50, reset_timeout=50, max_restarts=0, log_path=str(self.log)))
        self.character = read(path / "vocab/vocab.json")["categories"]["character"]["entries"].index("IRONCLAD")
        self.flags = FLAGS & ~int(ResetFlag.AUTO_SINGLE)

    def __enter__(self):
        return self

    def __exit__(self, *ignored):
        self.host.close()

    def reset(self):
        return self.host.reset(None, [self.character], 10, flags=self.flags)

    def step(self, binding, force=False):
        row = binding["row"]
        exact = binding.get("replay_instance") if force else None
        if exact is not None:
            self.pick.write_text(f"{row},{exact[0]},{exact[1]}", encoding="ascii")
        result = self.host.step(row)
        if self.pick.exists():
            raise Difference("original_ignored_exact_replay_card", binding=binding)
        return result

    def state(self, frame):
        from spire.schema import CardCol, CreatureCol, CreatureKind, IntentCol, Table, Zone
        if frame.is_terminal:
            raise Difference("terminal_before_expected", state=frame.gvals.tolist())
        assert frame.hdraw is None
        current = json.loads(self.proof.read_text(encoding="utf8").splitlines()[-1])
        assert len(current["proof"]["actions"]) == len(frame.table(Table.ACTIONS))
        if current["proof"]["enemies"] is not None:
            intents = frame.table(Table.INTENTS)
            current["wire_attack"] = []
            for unit in frame.table(Table.CREATURES):
                if unit[CreatureCol.KIND] != CreatureKind.ENEMY or not unit[CreatureCol.ALIVE]:
                    continue
                head, count = int(unit[CreatureCol.INTENT_OFF]), int(unit[CreatureCol.INTENT_CNT])
                current["wire_attack"].append([[int(i[IntentCol.DMG_SEAT0]), int(i[IntentCol.HITS])]
                                               for i in intents[head:head + count] if i[IntentCol.HITS] > 0])
            current["wire_cost"] = {int(r[CardCol.POS]): int(r[CardCol.ENERGY_COST])
                                    for r in frame.table(Table.CARDS) if r[CardCol.ZONE] == Zone.HAND}
        return current

    def turn_rows(self):
        if not self.boundary_log.exists():
            return []
        return [json.loads(line) for line in self.boundary_log.read_text(encoding="utf8").splitlines()]


def route_card(card, rust):
    cid = normalize_card(card["kind"] if rust else card["id"])
    raw = card.get("enchantments", "") if rust else card.get("enchantment")
    ench = name(raw) if raw and raw not in {"[]", "None"} else None
    if rust and ench:
        tagged = re.search(r'\((\w+),\s*-?\d+\)', raw)
        if tagged:
            ench = name(tagged[1])
    aff = card["affliction"]
    return cid, card["upgrade"], ench, name(aff) if aff and aff != "None" else None


def enemies(part, official):
    if official:
        rows = part["proof"]["enemies"]
        return [(name(e["id"]), e["hp"], e["maxHp"], e["block"],
                 sorted((power_id(p["id"]), p["amount"]) for p in e["powers"])) for e in rows]
    return [(monster_id(e["kind"]), e["hp"], e["max_hp"], e["block"],
             sorted((power_id(k), v) for k, v in e["powers"])) for e in part["board"]["enemies"] if e["hp"] > 0]


def monster_id(value):
    literal = re.fullmatch(r'MonsterId\("(.+)"\)', value)
    return name(literal[1] if literal else value)


def power_id(value):
    norm = name(value)
    return norm[:-5] if norm.endswith("power") else norm


def move_id(monster, move):
    # Cross-engine label normalization only, with per-enemy exceptions for
    # the observed aliases otherwise backed by state/transition comparison.
    aliases = {("shrinkerbeetle", "shrinker"): "shrink",
               ("twigslimem", "pokeypounce"): "clumpshot",
               ("bygoneeffigy", "initialsleep"): "sleep",
               ("twigslimes", "tackle"): "butt", ("leafslimes", "tackle"): "butt"}
    label = (name(move) or "").removesuffix("move")
    return aliases.get((monster_id(monster), label), label)


class StateGate:
    def __init__(self):
        self.uid = {}
        self.reverse = {}
        self.snapshots = Counter()
        self.battle_stamp = None

    def compare(self, rust, official, opening=False):
        if rust.get("error"):
            raise Difference("rust_native_step_error", **rust)
        assert rust["private"]["version"] == "v0.114.0"
        fields = resources(rust["run"], official)
        fields["deck"] = {src: [(normalize_card(card), upgrade) for card, upgrade in deck]
                          for src, deck in fields["deck"].items()}
        active = rust["board"] is not None
        if active != (official["player"]["piles"] is not None and official["proof"]["enemies"] is not None):
            raise Difference("decision_phase_difference", rust=rust["run"]["phase"], dotnet=official["decision"])
        src = rust["private"]
        rng = rng_alignment(src["combat_rng"] if active else src["run_rng"], official)
        mismatch_rng = [key for key, v in rng.items() if v != "equal"]
        if mismatch_rng:
            fields["rng_streams"] = {"rust": mismatch_rng, "dotnet": "different_or_unmapped"}
        if opening:
            m = first_map_delta(connected_map(node_map(src["opening"]["active_map"])),
                                connected_map(node_map(official["map"])))
            if m:
                raise Difference("reachable_map_difference", **m)
            n1 = sorted(map(name, src["opening"]["neow_offers"]))
            n2 = sorted(name(o["relic"] or "") for o in official["eventOptions"] if o["Legal"])
            fields["neow_relics"] = {"rust": n1, "dotnet": n2}
        if active:
            board = rust["board"]
            player = official["player"]
            proof = official["proof"]
            fields.pop("potions")
            stamp = (rust["run"]["floor"], src["encounter"])
            if self.battle_stamp != stamp:
                self.uid.clear()
                self.reverse.clear()
                self.battle_stamp = stamp
            dead = [monster_id(e["kind"]) for e in board["enemies"] if e["hp"] <= 0]
            # These ordinary-combat enemies leave the official active roster
            # on death. Retain raw tombstones in the proof file.
            if any(id not in {"corpseslug", "toadpole", "twigslimes", "leafslimes", "leafslimem", "twigslimem",
                              "nibbit", "seapunk", "phantasmalgardener"} for id in dead):
                raise Difference("unsupported_dead_slot", monsters=dead)
            fields.update({k: {"rust": a, "dotnet": b} for k, a, b in (
                ("hp", board["hp"], player["hp"]), ("max_hp", board["max_hp"], player["maxHp"]),
                ("energy", board["energy"], player["energy"]), ("block", board["block"], player["block"]),
                ("turn", board["turn"], proof["turn"]), ("round", board["round"], proof["round"]),
                ("enemies", enemies(rust, False), enemies(official, True)),
                ("monster_moves", [move_id(m["model"],m["current"]) for m,e in
                                   zip(src["monsters"], board["enemies"], strict=True) if e["hp"] > 0],
                 [move_id(m["id"],m["next"]) for m in proof["enemies"]]),
                ("player_powers", sorted((power_id(k), v) for k, v in board["powers"]),
                 sorted((power_id(p["id"]), p["amount"]) for p in proof["powers"])),
                ("potion_slots", [(s, name(n)) for s, n in zip(board["potion_slots"], board["potions"], strict=True)],
                 [(i, name(v)) for i, v in enumerate(player["potions"]) if v is not None]),
                ("choice", board["choice"] is not None, proof["selection"] is not None),
                ("attack_intents", [[e["attack"]] if e["attack"] is not None else []
                                    for e in board["enemies"] if e["hp"] > 0], official["wire_attack"]),
            )})
            costs = {i: c["cost"] for i, c in enumerate(board["hand"]) if c["base_cost"] >= 0}
            fields["comparable_hand_costs"] = {"rust": costs, "dotnet": {i: official["wire_cost"].get(i) for i in costs}}
            rust_piles = src["physical_combat"]["zones"]
            dot_piles = {p["zone"].lower(): [sl["card"] for sl in p["cards"]] for p in player["piles"]}
            for pile, cards in rust_piles.items():
                dot = dot_piles.get(pile, [])
                left = [route_card(x, True) for x in cards]
                right = [route_card(x, False) for x in dot]
                fields["pile_" + pile] = {"rust": left, "dotnet": right}
                if left == right:
                    for a, b in zip(cards, dot, strict=True):
                        p, q = a["uid"], b["instance"]
                        if q is None or q < 0:
                            raise Difference("unmapped_physical_card", pile=pile, rust=p, dotnet=q)
                        if self.uid.setdefault(p, q) != q or self.reverse.setdefault(q, p) != p:
                            raise Difference("physical_card_lineage_difference", pile=pile, rust=p, dotnet=q)
        mismatches = {k: pair for k, pair in fields.items() if pair["rust"] != pair["dotnet"]}
        if mismatches:
            raise Difference("native_state_difference", phase=rust["run"]["phase"], detail=mismatches)
        self.snapshots["battle" if active else "outside"] += 1


def score_worker():
    """This process accepts exclusively the official public frame and prior public action."""
    from ceiling0_sn_probe import library
    from spire.schema import H, WORD
    torch, factory, load_model = library()
    model = load_model(checked(read(CEILING0 / "weights-v2.2.json"))[0], device=torch.device("cpu"),
                       vocab_dir=DEPS / "advisor-v1.7.4/vocab")
    assert model.expected_n_tables == 32
    engine = factory.from_loaded_model(model, ux_guard=False, allow_auto_switch=False)
    for line in sys.stdin.buffer:
        request = json.loads(line)
        assert set(request) == {"frame", "previous", "decision"}
        payload = bytes.fromhex(request["frame"])
        assert len(payload) > int(H.HOST_US) * WORD
        begin = perf_counter()
        r = engine.infer(req_id=request["decision"], game="public", frame_bytes=payload, prev_action=request["previous"])
        if not r["ok"] or r["ux_guard_enabled"] or r["character_mismatch"]:
            print(json.dumps({"error": "official_policy_refused"}), flush=True)
            continue
        good = [a for a in r["actions"] if not a["banned"]]
        choice = r["actions"][0]
        assert not choice["banned"] and choice["prob"] == max(a["prob"] for a in good)
        print(json.dumps({"row": choice["row"], "scores": [[a["row"], a["prob"]] for a in good],
                          "cpu_wall_s": perf_counter() - begin}, separators=(",", ":")), flush=True)


def payload_hash(frame):
    from spire.schema import H, WORD
    payload = bytes(frame.payload)
    at = int(H.HOST_US) * WORD
    return sha256(payload[:at] + payload[at + WORD:]).hexdigest()


def card_at_c(card, original=False):
    if original:
        return (normalize_card(card["id"]), card["level"], name(card["affliction"]) or None,
                ((name(card["enchant"]), card["enchantAmount"]),) if card["enchant"] else ())
    return (normalize_card(card["kind"]), card["level"], None if card["affliction"] == "None" else name(card["affliction"]),
            tuple((name(n), value) for n, value in card["enchantments"]))


def c_boundary(expected, rows):
    if expected.get("terminal") is not None:
        return {"status": "terminal_route"}
    if len(rows) != 1 or expected["phase"] != "PlayerTurnStart":
        return {"status": "c_hook_no_unique_boundary", "rows": len(rows), "rust_phase": expected["phase"]}
    o = rows[0]
    fields = {k: (expected[k], o[k]) for k in ("round", "hp", "energy", "block", "gold")}
    fields["max_hp"] = (expected["max_hp"], o["maxHp"])
    fields["powers"] = (sorted((power_id(k), v) for k, v in expected["powers"]),
                       sorted((power_id(p["id"]), p["Amount"]) for p in o["powers"]))
    fields["enemy_stats"] = ([(monster_id(e["kind"]), e["hp"], e["max_hp"], e["block"],
                              sorted((power_id(k),v) for k,v in e["powers"])) for e in expected["enemies"] if e["hp"] > 0],
                             [(name(e["id"]), e["hp"], e["maxHp"], e["block"],
                              sorted((power_id(p["id"]),p["Amount"]) for p in e["powers"])) for e in o["enemies"]])
    for zone in ("hand", "discard", "exhaust", "play"):
        fields[zone] = ([card_at_c(c) for c in expected[zone]], [card_at_c(c, True) for c in o["piles"][zone]])
    draw = [card_at_c(c, True) for c in o["piles"]["draw"]]
    want = Counter(card_at_c(c) for c in expected["top"] + expected["bottom"])
    for card, count in expected["bag"]:
        want[card_at_c(card)] += count
    got = Counter(draw)
    fields["draw_multiset"] = (sorted(want.items(), key=str), sorted(got.items(), key=str))
    differences = {k: {"rust": a, "original": b} for k, (a,b) in fields.items() if a != b}
    if expected["top"] or expected["bottom"]:
        return {"status": "known_draw_order_requires_separate_proof", "differences": differences}
    return {"status": "c_fields_differ" if differences else "c_fields_match", "differences": differences,
            "fields": list(fields)}


def run_tape(entry, where, mode, cold=None):
    from spire.schema import G, SeatCol, Table, TerminalReason
    where.mkdir(parents=True)
    begin = perf_counter()
    chosen = []
    anchors = []
    wrappers = []
    mismatch = None
    terminal = None
    at = 0
    root_hash = None
    gate = StateGate()
    native = checked(read(OUT / "build-auditor.json")["binary"])[0]
    env = {k: v for k, v in os.environ.items() if not k.startswith("CEILING02_HOST_")}
    branch = mode.startswith("branch")
    c_probe = branch and (OUT / "build-c-host.json").exists() and read(OUT / "build-c-host.json")["exit"] == 0
    prefix = entry["branch_prefix"] if branch else entry["original_tape"]
    planned = entry["branch"]["actions"][int(mode[-1])] if branch else entry["jb_tape"]
    try:
        with ExitStack() as ctx:
            rust = ctx.enter_context(JsonPipe([native], where / "rust.stderr.log", env))
            host = ctx.enter_context(Official(entry["seed"], where, c_probe))
            score = None
            if mode == "sn" and cold is None:
                score = ctx.enter_context(JsonPipe([sys.executable, "-u", __file__, "--score"], where / "score.stderr.log", env))
            state = rust.ask({"seed": entry["seed"]})
            first = state["private"]["opening"]
            frame = host.reset()
            while at < len(prefix):
                o = host.state(frame)
                wrapper = completed_selection_wrapper(state, o)
                wrapper_name = "confirm_at_selection_cap"
                if (o["decision"] == "Treasure" and state["run"]["phase"] == "Rewards" and
                        any(label.startswith("Chest/") for _, label in state["run"]["rewards"])):
                    open_chest = [a["row"] for a in o["proof"]["actions"] if a["verb"] == "OpenChest"]
                    if len(open_chest) == 1:
                        wrapper, wrapper_name = open_chest[0], "open_chest_before_claim"
                if wrapper is not None:
                    anchors.append({"rust_step": state["step"], "dotnet_row": wrapper, "public": payload_hash(frame),
                                    "native_id": None, "wrapper": wrapper_name})
                    frame = host.host.step(wrapper)
                    o = host.state(frame)
                gate.compare(state, o, opening=(state["step"] == 0))
                action, advance = for_tape(state, o, first, prefix[at], gate.uid)
                digest_frame = payload_hash(frame)
                anchors.append({"rust_step": state["step"], "dotnet_row": action["row"], "public": digest_frame,
                                "native_id": prefix[at] if advance else None,
                                "physical_replay": action.get("replay_instance")})
                frame = host.step(action, force=True)
                if advance:
                    state = rust.ask({"action": prefix[at]})
                    at += 1
                if len(anchors) > len(prefix) * 3 + 10:
                    raise Difference("prefix_interface_loop")
            gate = StateGate()
            root = host.state(frame)
            gate.compare(state, root)
            assert state["private"]["encounter"][0] == entry["encounter"]
            assert name(root["room"]) == name(entry["encounter"])
            same_menu(state, root, first, gate.uid)
            root_hash = digest({"rust": state, "public": payload_hash(frame), "native_dotnet": root})
            save(where / "root-rust.private.json.gz", state)
            save(where / "root-dotnet.private.json.gz", root)
            prev = -1
            active = True
            start_combat = perf_counter()
            before_c = len(host.turn_rows()) if c_probe else 0
            while active and len(chosen) < 650:
                i = len(chosen)
                if mode != "sn" and i >= len(planned):
                    break
                current = host.state(frame)
                mapping = same_menu(state, current, first, gate.uid)
                current_hash = payload_hash(frame)
                model_info = None
                if mode != "sn":
                    native_row = planned[i]
                    if native_row not in mapping:
                        raise Difference("jb_action_unmapped", action=native_row)
                    row = mapping[native_row]["row"]
                elif cold is not None:
                    remembered = cold["moves"][i]
                    if remembered["public"] != current_hash:
                        raise Difference("sn_cold_public_frame_difference", decision=i)
                    row, native_row = remembered["row"], remembered["native"]
                    assert canonical_native(mapping, row, current) == native_row
                else:
                    model_info = score.ask({"frame": bytes(frame.payload).hex(), "previous": prev, "decision": i + len(wrappers)})
                    if "error" in model_info:
                        raise Difference("sn_scoring_error", message=model_info["error"])
                    row = model_info["row"]
                    native_row = canonical_native(mapping, row, current)
                raw = next(action for action in state["menu"] if action["id"] == native_row)
                chosen.append({"native": native_row, "row": row, "public": current_hash, "rust_action": raw["debug"],
                               "dotnet_action": mapping[native_row],
                               "turn": current["proof"]["turn"], "score": model_info,
                               "rust_state_digest": digest(state)})
                frame = host.step(mapping[native_row], force=mode != "sn")
                state = rust.ask({"action": native_row})
                prev = row
                rust_active = state.get("board") is not None and state["private"]["ended"] is None
                dotnet_active = not frame.is_terminal and bool(frame.gvals[G.IN_COMBAT])
                if rust_active != dotnet_active:
                    raise Difference("different_terminal_boundary", rust=rust_active, dotnet=dotnet_active)
                active = rust_active
                if active:
                    step = host.state(frame)
                    wrapper = completed_selection_wrapper(state, step)
                    if wrapper is not None:
                        record = {"after_action": i, "row": wrapper, "public": payload_hash(frame)}
                        if mode == "sn" and cold is None:
                            probe = score.ask({"frame": bytes(frame.payload).hex(), "previous": prev,
                                               "decision": i + len(wrappers) + 1})
                            assert probe.get("row") == wrapper
                            record["score"] = probe
                        wrappers.append(record)
                        frame = host.host.step(wrapper)
                        prev = wrapper
                        step = host.state(frame)
                    gate.compare(state, step)
            if branch and len(chosen) == len(planned):
                result = {"status": "branch_replayed", "boundary": "next_decision" if active else "terminal",
                          "private_end": state, "official_end": None if frame.is_terminal else host.state(frame)}
                if c_probe:
                    result["c_proof"] = c_boundary(entry["branch"]["ends"][int(mode[-1])], host.turn_rows()[before_c:])
            elif active:
                raise Difference("battle_unresolved", moves=len(chosen))
            else:
                lost = frame.is_terminal and frame.gvals[G.TERMINAL_REASON] == TerminalReason.DEATH
                outcome = state["private"]["ended"]
                if frame.is_terminal and not lost:
                    raise Difference("abnormal_terminal", terminal=int(frame.gvals[G.TERMINAL_REASON]))
                hp = int(frame.table(Table.SEATS)[0, SeatCol.HP])
                if (outcome == "Death") != lost or hp != (0 if lost else state["run"]["hp"]):
                    raise Difference("terminal_hp_difference", dotnet_hp=hp, rust_hp=state["run"]["hp"],
                                     dotnet_loss=bool(lost), rust=outcome)
                potions = sum(parts({"debug": m["rust_action"]})[0] == "DrinkPotion" for m in chosen)
                terminal = {"win": not bool(lost), "hp": hp, "potions": potions, "actions": len(chosen),
                            "rounds": max(m["turn"] or 0 for m in chosen), "public": payload_hash(frame)}
                if mode == "jb":
                    expected = entry["original_result"]
                    assert all(terminal[name] == expected[name] for name in ("win", "hp", "potions"))
                result = {"status": "native_win" if terminal["win"] else "native_death"}
            result.update(root=root_hash, snapshots=gate.snapshots, combat_wall_s=perf_counter() - start_combat)
    except Difference as exc:
        mismatch = exc.evidence
        result = {"status": exc.category, "first_difference": mismatch}
        save(where / "first-rust.private.json.gz", state if "state" in locals() else None)
    except Exception as exc:
        result = {"status": "interface_exception", "error": type(exc).__name__, "detail": str(exc)[:600]}
        save(where / "first-rust.private.json.gz", state if "state" in locals() else None)
    result.update(mode=mode, prefix_steps=at, prefix=anchors, moves=chosen, interface_steps=wrappers,
                  terminal=terminal, root=root_hash,
                  wall_s=perf_counter() - begin)
    save(where / "receipt.private.json.gz", result)
    return result


def summarize(row):
    return {k: v for k, v in row.items() if k not in {"moves", "prefix", "interface_steps", "private_end", "official_end"}}


def run(limit):
    dependencies()
    begin = perf_counter()
    production = read(OUT / "production.json")
    entries = read(checked(production["selected"])[0])
    batch = RAW / "paired" / str(time_ns())
    batch.mkdir(parents=True)
    roots = entries[:limit]

    def one(entry):
        base = batch / entry["id"]
        jb = run_tape(entry, base / "jb", "jb")
        if jb["root"] is None:
            modes = {"jb": jb}
        else:
            sn = run_tape(entry, base / "sn", "sn")
            modes = {"jb": jb, "sn": sn}
            if sn["status"] in {"native_win", "native_death"}:
                modes["sn_cold"] = run_tape(entry, base / "sn-cold", "sn", cold=sn)
        confirmed = (jb["status"] in {"native_win", "native_death"} and "sn_cold" in modes
                     and modes["sn"]["terminal"] == modes["sn_cold"]["terminal"] and
                     modes["jb"]["root"] == modes["sn"]["root"] == modes["sn_cold"].get("root")
                     and [{k: v for k, v in step.items() if k != "score"} for step in modes["sn"]["interface_steps"]]
                     == modes["sn_cold"]["interface_steps"])
        print(entry["category"], entry["id"][:9], entry["encounter"], {k:v["status"] for k,v in modes.items()},
              "paired=" + str(confirmed), flush=True)
        return {"id": entry["id"], "encounter": entry["encounter"], "category": entry["category"],
                "independent_paired": confirmed, "attempts": {k: summarize(v) for k, v in modes.items()},
                "assets": [pin(p) for p in base.glob("*/*") if p.is_file()]}

    with ThreadPoolExecutor(4) as pool:
        records = list(pool.map(one, roots))
    save(OUT / f"pair-{len(roots):02}.json", {"requested": len(roots), "first": production["selected"],
         "confirmed": sum(row["independent_paired"] for row in records), "results": records,
         "wall_s": perf_counter() - begin})


def branches():
    dependencies()
    begin = perf_counter()
    production = read(OUT / "production.json")
    plan = read(checked(production["selected"])[0])
    cases = []
    seen = Counter()
    for case in plan:
        room = case["category"]
        # Frozen order and available complete candidates, independent of who won.
        if case["branch"] and seen[room] < 2:
            cases.append(case)
            seen[room] += 1
    folder = RAW / "branches" / str(time_ns())
    folder.mkdir(parents=True)

    def one(task):
        entry, i = task
        dest = folder / entry["id"] / f"candidate{i}"
        result = run_tape(entry, dest, f"branch{i}")
        replayed = result["status"] == "branch_replayed"
        return {"id": entry["id"], "encounter": entry["encounter"], "category": entry["category"],
                "number": i, "o96_generation": entry["branch"]["transition_count"],
                "forcing": entry["branch"]["actions"][i], "search_c_terminal": entry["branch"]["ends"][i].get("terminal"),
                "candidate_end_sha256": digest(entry["branch"]["ends"][i]), "replayed": replayed,
                "outcome": summarize(result), "assets": [pin(p) for p in dest.iterdir() if p.is_file()]}

    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(one, ((case, i) for case in cases for i in range(2))))
    save(OUT / "branches.json", {"requested": len(results), "native_transitions_replayed": sum(r["replayed"] for r in results),
         "observation_boundary": "next real prompt or terminal; optional original pre-draw StartTurn C field comparison",
         "records": results, "wall_s": perf_counter() - begin})
    print(Counter(r["outcome"]["status"] for r in results), flush=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["--score"]:
        dependencies()
        score_worker()
    elif sys.argv[1:] == ["--branches"]:
        branches()
    else:
        run(int(sys.argv[1]) if len(sys.argv) > 1 else 24)
