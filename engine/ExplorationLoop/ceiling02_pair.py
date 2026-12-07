"""Differential native validation and independently replayed fair policies."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import gzip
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
from ceiling02_paths import (CEILING0, CEILING1, CEILING2, DEPS, HARD_AUDIT, OUT, PLATING_RETIMED, PREVIOUS_RAW, RAW, REPO,
                             SEED_PREFIX, artifact, artifact_path, checked, digest, pin, read, save)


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
        receipt = "build-c-host.json" if turn_probe else "build-official.json"
        asset_root = RAW if (OUT / receipt).is_file() else PREVIOUS_RAW
        exe = checked(artifact(receipt)["binary"])[0]
        path = exe.parents[2] if CEILING1 else asset_root / ("c-host" if turn_probe else "official-host")
        self.proof = directory / "official.private.jsonl"
        self.proof_offset = 0
        self.proof_snapshot = None
        self.proof_key = None
        self.execution_s = 0.0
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
        start = perf_counter()
        result = self.host.step(row)
        self.execution_s += perf_counter() - start
        if self.pick.exists():
            raise Difference("original_ignored_exact_replay_card", binding=binding)
        return result

    def state(self, frame):
        from spire.schema import CardCol, CreatureCol, CreatureKind, IntentCol, Table, Zone
        if frame.is_terminal:
            raise Difference("terminal_before_expected", state=frame.gvals.tolist())
        assert frame.hdraw is None
        if HARD_AUDIT:
            key = (frame.episode_id, frame.step_id)
            if self.proof_key == key:
                return self.proof_snapshot
            with self.proof.open("rb") as archive:
                archive.seek(self.proof_offset)
                rows = archive.read().splitlines()
                self.proof_offset = archive.tell()
            if not rows:
                raise Difference("original_proof_frame_missing", episode=key[0], step=key[1])
            current = json.loads(rows[-1])
        else:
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
        if CEILING1 and current["decision"] == "Event" and current["room"] == "THE_FUTURE_OF_POTIONS":
            from ceiling1_bindings import public_potion_offers
            current["wire_potion_trades"] = public_potion_offers(frame)
        if HARD_AUDIT:
            self.proof_snapshot, self.proof_key = current, key
        return current

    def turn_rows(self):
        if not self.boundary_log.exists():
            return []
        return [json.loads(line) for line in self.boundary_log.read_text(encoding="utf8").splitlines()]


def route_card(card, rust):
    cid = normalize_card(card["kind"] if rust else card["id"])
    raw = card.get("enchantments", "") if rust else card.get("enchantment")
    if HARD_AUDIT:
        if rust:
            enchant = tuple((name(kind), int(amount)) for kind, amount in re.findall(r'\((\w+),\s*(-?\d+)\)', raw))
            if raw not in {"[]", "None", ""} and not enchant:
                raise Difference("rust_enchantment_state_unbound", card=cid, raw=raw)
            status = re.fullmatch(r"Some\(CardAffliction \{ kind: (\w+), stacks: (\d+), applied_exhaust: (true|false) \}\)", card["affliction"])
            if card["affliction"] != "None" and (not status or status[3] == "true"):
                raise Difference("rust_affliction_state_unbound", card=cid, raw=card["affliction"])
            affliction = (name(status[1]), int(status[2])) if status else None
        else:
            enchant = ((name(raw), card["enchantmentAmount"]),) if raw else ()
            affliction = (name(card["affliction"]), card["afflictionAmount"]) if card["affliction"] else None
        return cid, card["upgrade"], enchant, affliction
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
        if CEILING1:
            rows = [e for e in rows if e["hp"] > 0]
        return [(name(e["id"]), e["hp"], e["maxHp"], e["block"],
                 sorted((power_id(p["id"]), p["amount"]) for p in e["powers"])) for e in rows]
    return [(monster_id(e["kind"]), e["hp"], e["max_hp"], e["block"],
             sorted((power_id(k), v) for k, v in e["powers"])) for e in part["board"]["enemies"] if e["hp"] > 0]


def monster_id(value):
    literal = re.fullmatch(r'MonsterId\("(.+)"\)', value)
    result = name(literal[1] if literal else value)
    return "wriggler" if CEILING2 and result == "densevegetationwriggler" else result


def power_id(value):
    norm = name(value)
    if CEILING2 and norm == "freepowerpower":
        return "free"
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
        self.enemy_links = {}
        self.enemy_reverse = {}
        self.phrog_spawn = None
        self.merc_spawn = None
        self.normalizations = []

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
                self.enemy_links.clear()
                self.enemy_reverse.clear()
                self.phrog_spawn = None
                self.merc_spawn = None
            dead = [monster_id(e["kind"]) for e in board["enemies"] if e["hp"] <= 0]
            matched_moves = [move_id(m["model"], m["current"]) for m, e in
                             zip(src["monsters"], board["enemies"], strict=True) if e["hp"] > 0]
            original_roster = proof["enemies"]
            if CEILING1:
                original_roster = [e for e in original_roster if e["hp"] > 0]
            original_moves = [move_id(m["id"], m["next"]) for m in original_roster]
            if HARD_AUDIT:
                fields["gold"] = {"rust": board["gold"], "dotnet": player["Gold"]}
                if board["gold"] != rust["run"]["gold"]:
                    self.note("live_combat_gold", rust["step"], live=board["gold"], closed_run=rust["run"]["gold"], original=player["Gold"])
                live = [(m, e) for m, e in zip(src["monsters"], board["enemies"], strict=True) if e["hp"] > 0]
                if CEILING1:
                    self.reconcile_retained_corpse(rust, official, dead, stamp[1][0])
                if len(live) == len(original_roster):
                    originals = [e["combat_id"] for e in original_roster] if CEILING1 else official_enemy_instances(official)
                    for i, ((m, e), o, instance) in enumerate(zip(live, original_roster, originals, strict=True)):
                        a, b = m["uid"], instance
                        if self.enemy_links.setdefault(a, b) != b or self.enemy_reverse.setdefault(b, a) != a:
                            raise Difference("physical_enemy_lineage_difference", rust=a, dotnet=b)
                        alias = equivalent_move(m, e, o, matched_moves[i], original_moves[i])
                        if alias:
                            self.note("native_move_label", rust["step"], enemy=m["model"], rust_move=m["current"],
                                      original_move=o["next"], attack=e["attack"], intents=e["visible_intents"])
                            original_moves[i] = matched_moves[i]
                if CEILING1:
                    original_targets = {enemy["combat_id"]: i for i, enemy in enumerate(proof["enemies"]) if enemy["hp"] > 0}
                    official["audited_enemy_targets"] = {i: original_targets[self.enemy_links[m["uid"]]]
                        for i, (m, e) in enumerate(zip(src["monsters"], board["enemies"], strict=True))
                        if e["hp"] > 0 and self.enemy_links.get(m["uid"]) in original_targets}
                if dead.count("phrogparasite") == 1 and stamp[1][0] == "PHROG_PARASITE_ELITE":
                    corpse, = [(m, e) for m, e in zip(src["monsters"], board["enemies"], strict=True)
                               if monster_id(m["model"]) == "phrogparasite"]
                    parent, state = corpse
                    if self.phrog_spawn is None:
                        originals = official_enemy_instances(official)
                        if (parent["uid"] in self.enemy_links and self.enemy_links[parent["uid"]] not in originals
                                and state["hp"] == 0 and ["Infested", 0] in state["powers"]
                                and len(live) == 4 and all(monster_id(m["model"]) == "wriggler" and m["current"] == "SPAWNED_MOVE"
                                                           and e["visible_intents"] == ["Stun"] for m, e in live)
                                and all(name(m["id"]) == "wriggler" and m["next"] == "SPAWNED_MOVE"
                                        and m["intents"] == ["StunIntent"] and m["state"].get("Wriggler._startStunned") is True
                                        for m in proof["enemies"]) and len(originals) == 4):
                            self.phrog_spawn = (parent["uid"], {m["uid"] for m, _ in live})
                            self.note("phrog_brood_death_window", rust["step"], parent=parent,
                                      rust_children=[m for m, _ in live], original_children=proof["enemies"],
                                      original_combat_ids=originals)
                    if (self.phrog_spawn and self.phrog_spawn[0] == parent["uid"] and
                            all(m["uid"] in self.phrog_spawn[1] for m, _ in live)):
                        dead.remove("phrogparasite")
                        if all(m["uid"] in self.phrog_spawn[1] for m, e in zip(src["monsters"], board["enemies"], strict=True)
                               if monster_id(m["model"]) == "wriggler" and e["hp"] <= 0):
                            dead = [mid for mid in dead if mid != "wriggler"]
                if dead.count("gremlinmerc") == 1 and stamp[1][0] == "GREMLIN_MERC_NORMAL":
                    parent, body = next((m,e) for m,e in zip(src["monsters"], board["enemies"], strict=True)
                                        if monster_id(m["model"]) == "gremlinmerc")
                    if self.merc_spawn is None:
                        originals = official_enemy_instances(official)
                        kinds = ["sneakygremlin", "fatgremlin"]
                        rust_started = all(move_id(m["model"], m["current"]) == "spawned"
                                           and e["visible_intents"] == ["Stun"] for m,e in live)
                        original_started = all(m["next"] == "SPAWNED_MOVE" and m["intents"] == ["StunIntent"]
                                               for m in proof["enemies"])
                        after_spawn = (CEILING2 and [(m["current"],e["visible_intents"]) for m,e in live]
                                       == [("TACKLE",["Attack"]),("FLEE",["Escape"])]
                                       and [(m["next"],m["intents"]) for m in proof["enemies"]]
                                       == [("TACKLE_MOVE",["SingleAttackIntent"]),("FLEE_MOVE",["EscapeIntent"])])
                        if (parent["uid"] in self.enemy_links and self.enemy_links[parent["uid"]] not in originals
                                and body["hp"] == 0 and ["Surprise", 0] in body["powers"]
                                and [monster_id(m["model"]) for m, _ in live] == kinds
                                and [name(m["id"]) for m in proof["enemies"]] == kinds
                                and (rust_started and original_started or after_spawn)):
                            self.merc_spawn = (parent["uid"], {m["uid"] for m, _ in live})
                            self.note("merc_death_window", rust["step"], parent=parent, originals=originals,
                                      rust_children=[e for _, e in live], original_children=proof["enemies"])
                    if self.merc_spawn and self.merc_spawn[0] == parent["uid"] and all(m["uid"] in self.merc_spawn[1] for m, _ in live):
                        dead = [mid for mid in dead if mid not in {"gremlinmerc", "sneakygremlin", "fatgremlin"}]
                tombstones = {"INKLETS_NORMAL": {"inklet"}, "TWO_TAILED_RATS_NORMAL": {"twotailedrat"},
                              "THE_KIN_BOSS": {"kinfollower"}, "RUBY_RAIDERS_NORMAL": {"assassinrubyraider", "crossbowrubyraider", "axerubyraider"},
                              "OVERGROWTH_CRAWLERS": {"shrinkerbeetle"},
                              "SLITHERING_STRANGLER_NORMAL": {"slitheringstrangler"},
                              "CULTISTS_NORMAL": {"calcifiedcultist"}, "LIVING_FOG_NORMAL": {"gasbomb"}}.get(stamp[1][0], set())
                if CEILING1:
                    from ceiling1_bindings import verified_dead_slots
                    tombstones |= verified_dead_slots(stamp[1][0])
                if CEILING2 and official["room"] == "DENSE_VEGETATION_EVENT_ENCOUNTER":
                    tombstones.add("wriggler")
                if CEILING2 and stamp[1][0] == "SNAPPING_JAXFRUIT_NORMAL":
                    tombstones.add("flyconid")
                if tombstones.intersection(dead):
                    present = set(official_enemy_instances(official))
                    for m,e in zip(src["monsters"], board["enemies"], strict=True):
                        corpse_model = monster_id(m["model"])
                        if corpse_model in tombstones and e["hp"] == 0 and m["uid"] in self.enemy_links:
                            if self.enemy_links[m["uid"]] not in present:
                                self.note("inert_native_death_slot", rust["step"], model=corpse_model,
                                          rust_uid=m["uid"], original_id=self.enemy_links[m["uid"]])
                                dead.remove(corpse_model)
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
                ("monster_moves", matched_moves, original_moves),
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

    def reconcile_retained_corpse(self, rust, official, dead, encounter):
        roster = official["proof"]["enemies"]
        for original_pos, original in enumerate(roster):
            if original["hp"] > 0:
                continue
            model = name(original["id"])
            if (encounter, model) != ("FOGMOG_NORMAL", "eyewithteeth"):
                raise Difference("unverified_original_retained_corpse", encounter=encounter, corpse=original)
            original_id = original["combat_id"]
            rust_id = self.enemy_reverse.get(original_id)
            matched = [(m, e) for m, e in zip(rust["private"]["monsters"], rust["board"]["enemies"], strict=True)
                       if m["uid"] == rust_id and monster_id(m["model"]) == model and e["hp"] == 0]
            original_powers = sorted((power_id(p["id"]), p["amount"]) for p in original["powers"])
            if (len(matched) != 1 or model not in dead or original["hp"] != 0
                    or any(a["target"] == original_pos for a in official["proof"]["actions"])):
                raise Difference("retained_corpse_not_inert", encounter=encounter, corpse=original)
            m, e = matched[0]
            if (original["maxHp"] != e["max_hp"] or original["block"] != e["block"]
                    or original_powers != sorted((power_id(k), v) for k, v in e["powers"])
                    or original_powers != [("illusion", 1), ("minion", 1)]):
                raise Difference("retained_corpse_state_mismatch", rust=e, original=original)
            dead.remove(model)
            self.note("linked_retained_nontargetable_corpse", rust["step"], rust_uid=m["uid"], original_id=original_id,
                      original_slot=original_pos, powers=original_powers)

    def note(self, kind, tick, **values):
        if len(self.normalizations) < 200:
            self.normalizations.append({"kind": kind, "step": tick, **values})


def official_enemy_instances(official):
    rows = official["proof"]["enemies"]
    if all("combat_id" in enemy for enemy in rows):
        return [enemy["combat_id"] for enemy in rows]
    names = {name(e["id"]) for e in rows}
    actual = [e for e in official["enemies"] if name(e["id"]) in names]
    if [(name(e["id"]), e["CurrentHp"]) for e in actual] != [(name(e["id"]), e["hp"]) for e in rows]:
        raise Difference("original_enemy_instance_order_unbound", proof=rows, originals=actual)
    return [e["CombatId"] for e in actual]


def equivalent_move(monster, rust, original, left, right):
    kind = monster_id(monster["model"])
    if kind != name(original["id"]):
        return False
    if CEILING1 and (kind, left, right) == ("cubexconstruct", "expelblast", "expel"):
        return rust["visible_intents"] == ["MultiAttack"] and original["intents"] == ["MultiAttackIntent"]
    labels = {
        ("terroreel", "stun", "stunned"): (["Stun"], ["StunIntent"]),
        ("ceremonialbeast", "stun", "stunned"): (["Stun"], ["StunIntent"]),
        ("lagavulinmatriarch", "wakeup", "stunned"): (["Stun"], ["StunIntent"]),
        ("cubexconstruct", "repeater", "repeaterblast"): (["Attack", "Buff"], ["SingleAttackIntent", "BuffIntent"]),
        ("cubexconstruct", "repeater2", "repeaterblastmove2"): (["Attack", "Buff"], ["SingleAttackIntent", "BuffIntent"]),
        ("slitheringstrangler", "twack", "thwack"): (["Attack", "Defend"], ["SingleAttackIntent", "DefendIntent"]),
    }
    return labels.get((kind, left, right)) == (rust["visible_intents"], original["intents"])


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
        affliction = (name(card["affliction"]), card["afflictionAmount"]) if HARD_AUDIT and card["affliction"] else name(card["affliction"]) or None
        return (normalize_card(card["id"]), card["level"], affliction,
                ((name(card["enchant"]), card["enchantAmount"]),) if card["enchant"] else ())
    affliction = None if card["affliction"] == "None" else name(card["affliction"])
    if HARD_AUDIT and affliction:
        # C's public CardFact retains the amount in the runtime affliction literal.
        details = re.search(r"kind: (\w+), stacks: (\d+), applied_exhaust: false", card["affliction"])
        if not details:
            raise Difference("c_affliction_unbound", card=card["kind"], affliction=card["affliction"])
        affliction = (name(details[1]), int(details[2]))
    return (normalize_card(card["kind"]), card["level"], affliction,
            tuple((name(n), value) for n, value in card["enchantments"]))


def c_boundary(expected, rows, physical=None, uid=None):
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
    if HARD_AUDIT:
        fields["potions"] = ([(i, name(p)) for i, p in zip(expected["potion_slots"], expected["potions"], strict=True)],
                             [(i, name(p)) for i, p in enumerate(o["potions"]) if p is not None])
        original_relics = {name(r["id"]): r["counter"] for r in o["relics"]}
        fields["relic_order"] = ([name(n) for n, _ in expected["relics"]], list(original_relics))
        fields["relic_public_counters"] = ([(name(n), c) for n, c in expected["relics"] if c is not None],
                                           [(name(n), original_relics.get(name(n))) for n,c in expected["relics"] if c is not None])
        fields["rng_streams"] = ([], [k for k, v in rng_alignment(physical["rng"], o).items() if v != "equal"])
        wanted_top = [card_at_c(c) for c in expected["top"]]
        wanted_bottom = [card_at_c(c) for c in expected["bottom"]]
        fields["known_top"] = (wanted_top, draw[:len(wanted_top)])
        fields["known_bottom"] = (wanted_bottom, list(reversed(draw))[:len(wanted_bottom)])
        native_draw = physical["draw_uids"]
        original_draw = o["piles"]["draw"]
        for side, rust_order, original_order in (("top", native_draw, original_draw),
                                                   ("bottom", native_draw[::-1], original_draw[::-1])):
            pins = physical[side + "_uids"]
            fields[f"{side}_rust_physical_order"] = (pins, rust_order[:len(pins)])
            fields[f"{side}_original_instance_order"] = ([uid.get(i, "unmapped") for i in pins],
                                                            [c["instance"] for c in original_order[:len(pins)]])
    differences = {k: {"rust": a, "original": b} for k, (a,b) in fields.items() if a != b}
    if not HARD_AUDIT and (expected["top"] or expected["bottom"]):
        return {"status": "known_draw_order_requires_separate_proof", "differences": differences}
    return {"status": "c_fields_differ" if differences else "c_fields_match", "differences": differences,
            "fields": list(fields)}


def probe_branch(rust, planned, expected):
    probes = [rust.ask({"probe": planned, "salt": salt}) for salt in (None, 117, 3907)]
    terminal = expected.get("terminal") is not None
    outcomes = [probe.get("end") if not terminal else {"terminal": probe.get("status") == "terminal", "hp": probe.get("hp")}
                for probe in probes]
    end = outcomes[0]
    correct = (end == expected or PLATING_RETIMED and not terminal and plating_boundary_delta(expected, end))
    if not correct or any(probe.get("actions") != len(planned) or value != end
                          for probe, value in zip(probes, outcomes, strict=True)):
        raise Difference("search_branch_end_not_reproduced", expected=expected, physical=probes[0], blindfolded=probes[1:])
    return end, probes


def plating_boundary_delta(previous, current):
    if current is None or {k:v for k,v in previous.items() if k != "powers"} != {k:v for k,v in current.items() if k != "powers"}:
        return False
    # The scoped change shifts exactly one player's Plating tick out of C.
    old = Counter(dict(previous["powers"]))
    new = Counter(dict(current["powers"]))
    old["Plating"] += 1
    return old == new


def run_tape(entry, where, mode, cold=None, inspect_root=None, checkpoint=None):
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
    costs = None
    gate = StateGate()
    if HARD_AUDIT:
        from ceiling03_rewards import RewardReplay
        from ceiling03_prefix import translate
        rewards = RewardReplay()
    native_ref = artifact("build-auditor-plating.json" if PLATING_RETIMED else "build-auditor.json")["binary"]
    native = checked(native_ref)[0]
    env = {k: v for k, v in os.environ.items() if not k.startswith("CEILING02_HOST_")}
    branch = mode.startswith("branch")
    c_host = artifact_path("build-c-host.json") if CEILING1 else OUT / "build-c-host.json"
    c_probe = branch and c_host.exists() and read(c_host)["exit"] == 0
    prefix = entry["branch_prefix"] if branch else entry["original_tape"]
    if checkpoint is not None:
        assert inspect_root is not None and 0 < checkpoint < len(prefix)
        prefix = prefix[:checkpoint]
    planned = entry["branch"]["actions"][int(mode[-1])] if branch else entry["jb_tape"]
    try:
        with ExitStack() as ctx:
            rust = ctx.enter_context(JsonPipe([native], where / "rust.stderr.log", env))
            host = ctx.enter_context(Official(entry["seed"], where, c_probe))
            observations = (ctx.enter_context(gzip.open(where / "observations.public.jsonl.gz", "wt",
                            encoding="utf-8", compresslevel=1)) if CEILING1 and not branch and cold is None else None)
            score = None
            if mode == "sn" and cold is None:
                score = ctx.enter_context(JsonPipe([sys.executable, "-u", __file__, "--score"], where / "score.stderr.log", env))
            state = rust.ask({"seed": entry["seed"]})
            first = state["private"]["opening"]
            frame = host.reset()
            if CEILING2 and entry.get("sn_source_tape") and not branch:
                from ceiling2_inverse import replay_verified_prefix
                gate.compare(state, host.state(frame), opening=True)
                state, frame, anchors = replay_verified_prefix(entry, rust, state, host, frame)
                at = len(prefix)
            while at < len(prefix):
                o = host.state(frame)
                if HARD_AUDIT:
                    leave = rewards.close_declined(state, o)
                    if leave:
                        anchors.append({"rust_step": state["step"], "dotnet_row": leave["row"], "public": payload_hash(frame),
                                        "native_id": None, "wrapper": "proceed_after_recorded_declines"})
                        frame = host.step(leave)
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
                if HARD_AUDIT:
                    digest_before = payload_hash(frame)
                    swap = rewards.take_full_belt(state, o, prefix, at, rust, host, frame)
                    if swap is not None:
                        state, frame, evidence = swap
                        anchors.append({"rust_step": state["step"] - 2, "public": digest_before, **evidence})
                        at += 2
                        continue
                    if CEILING1:
                        skip = rewards.skip_last_gold(state, o, prefix, at, rust, host, frame)
                        if skip is not None:
                            state, frame, evidence = skip
                            anchors.append({"rust_step": state["step"] - 1, "public": digest_before, **evidence})
                            at += 1
                            continue
                    transaction = translate(state, o, prefix, at, rust, host, frame)
                    if transaction is not None:
                        state, frame, native_steps, evidence = transaction
                        anchors.append({"rust_step": state["step"] - native_steps, "public": digest_before, **evidence})
                        at += native_steps
                        continue
                action, advance = for_tape(state, o, first, prefix[at], gate.uid)
                if CEILING1 and advance and state["run"]["phase"] != "Combat":
                    native_action = next(a for a in state["menu"] if a["id"] == prefix[at])
                    rewards.track_card_reward(state, o, action, native_action)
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
            if CEILING2 and mode == "source-death":
                outcome = state["private"]["ended"]
                reason = int(frame.gvals[G.TERMINAL_REASON]) if frame.is_terminal else None
                if outcome != "Death" or reason != int(TerminalReason.DEATH):
                    raise Difference("source_death_outcome_delta", rust=outcome, original=reason)
                result = {"status":"verified_source_death","terminal":{"reason":"DEATH","hp":0,
                           "public":payload_hash(frame)},"prefix_steps":at,"prefix":anchors,"wall_s":perf_counter()-begin}
                save(where/"receipt.private.json.gz",result)
                return result
            if HARD_AUDIT:
                gate.snapshots.clear()
            else:
                gate = StateGate()
            root = host.state(frame)
            gate.compare(state, root)
            if checkpoint is None:
                assert state["private"]["encounter"][0] == entry["encounter"]
                assert name(root["room"]) == name(entry["encounter"])
                root_menu = same_menu(state, root, first, gate.uid)
            else:
                root_menu = None
            root_hash = digest({"rust": state, "public": payload_hash(frame), "native_dotnet": root})
            if CEILING2 and entry.get("expected_physical_root") and not branch:
                if root_hash != entry["expected_physical_root"]:
                    raise Difference("ceiling2_common_root_replay_delta", expected=entry["expected_physical_root"], actual=root_hash)
            costs = {"restoration_s": perf_counter() - begin, "prefix_execute_s": host.execution_s}
            save(where / "root-rust.private.json.gz", state)
            save(where / "root-dotnet.private.json.gz", root)
            if inspect_root is not None:
                result = inspect_root(rust, host, state, frame, root_menu, gate)
                result.update(root=root_hash, prefix_steps=at, prefix=anchors, native=native_ref,
                              wall_s=perf_counter() - begin)
                save(where / "receipt.private.json.gz", result)
                return result
            expected_end = entry["branch"]["ends"][int(mode[-1])] if branch else None
            if branch and HARD_AUDIT:
                archived = expected_end
                expected_end, probes = probe_branch(rust, planned, expected_end)
                save(where / "branch-probes.private.json.gz", {"tape": planned, "archived_c": archived,
                                                             "isolated_c": expected_end, "probes": probes, "auditor": native_ref})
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
                if observations is not None:
                    observations.write(json.dumps({"decision": i + len(wrappers), "previous": prev, "row": row,
                                      "frame": bytes(frame.payload).hex()}, separators=(",", ":")) + "\n")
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
                        if observations is not None:
                            observations.write(json.dumps({"decision": i + len(wrappers) + 1, "previous": prev,
                                              "row": wrapper, "frame": bytes(frame.payload).hex()}, separators=(",", ":")) + "\n")
                        wrappers.append(record)
                        frame = host.step({"row": wrapper})
                        prev = wrapper
                        step = host.state(frame)
                    gate.compare(state, step)
            if branch and len(chosen) == len(planned):
                result = {"status": "branch_replayed", "boundary": "next_decision" if active else "terminal",
                          "private_end": state, "official_end": None if frame.is_terminal else host.state(frame)}
                if c_probe:
                    if HARD_AUDIT and expected_end.get("terminal") is not None:
                        reason = int(frame.gvals[G.TERMINAL_REASON]) if frame.is_terminal else None
                        original_hp = int(frame.table(Table.SEATS)[0, SeatCol.HP])
                        matched = not active and reason in {None, int(TerminalReason.DEATH)} and expected_end["hp"] == original_hp
                        result["c_proof"] = {"status": "terminal_match" if matched else "terminal_mismatch",
                                             "original_hp": original_hp, "search_hp": expected_end["hp"], "original_reason": reason}
                    else:
                        result["c_proof"] = c_boundary(expected_end, host.turn_rows()[before_c:],
                                                       probes[0] if HARD_AUDIT else None, gate.uid)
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
            costs.update(combat_execute_s=host.execution_s - costs["prefix_execute_s"],
                         sn_infer_s=sum(m["score"]["cpu_wall_s"] for m in [*chosen, *wrappers] if m.get("score")),
                         sn_infer_calls=sum(bool(m.get("score")) for m in [*chosen, *wrappers]))
    except Difference as exc:
        mismatch = exc.evidence
        result = {"status": exc.category, "first_difference": mismatch}
        save(where / "first-rust.private.json.gz", state if "state" in locals() else None)
    except Exception as exc:
        result = {"status": "interface_exception", "error": type(exc).__name__, "detail": str(exc)[:600]}
        save(where / "first-rust.private.json.gz", state if "state" in locals() else None)
    result.update(mode=mode, prefix_steps=at, prefix=anchors, moves=chosen, interface_steps=wrappers, native=native_ref,
                  verified_normalizations=gate.normalizations,
                  terminal=terminal, root=root_hash,
                  wall_s=perf_counter() - begin)
    if CEILING1 and costs is not None:
        result["timing"] = costs
    save(where / "receipt.private.json.gz", result)
    return result


def summarize(row):
    return {k: v for k, v in row.items() if k not in {"moves", "prefix", "interface_steps", "private_end", "official_end", "verified_normalizations"}}


def verify_entry(entry, batch, directory_key=None):
    base = batch / (directory_key if directory_key is not None else entry["id"])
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
    record = {"id": entry["id"], "encounter": entry["encounter"], "category": entry["category"],
            "independent_paired": confirmed, "attempts": {k: summarize(v) for k, v in modes.items()},
            "assets": [pin(p) for p in base.glob("*/*") if p.is_file()]}
    save(base / "result.json", record)
    return record


def run(limit):
    dependencies()
    begin = perf_counter()
    production = artifact("production.json")
    entries = read(checked(production["selected"])[0])
    batch = RAW / "paired" / str(time_ns())
    batch.mkdir(parents=True)
    roots = entries[:limit]

    with ThreadPoolExecutor(4) as pool:
        records = list(pool.map(lambda entry: verify_entry(entry, batch), roots))
    save(OUT / f"pair-{len(roots):02}.json", {"requested": len(roots), "first": production["selected"],
         "confirmed": sum(row["independent_paired"] for row in records), "results": records,
         "wall_s": perf_counter() - begin})


def branches(extra=False):
    dependencies()
    begin = perf_counter()
    production = artifact("production.json")
    plan = read(checked(production["selected"])[0])
    cases = []
    seen = Counter()
    for case in plan:
        room = case["category"]
        # Frozen order and available complete candidates, independent of who won.
        if case["branch"] and seen[room] < 2:
            cases.append(case)
            seen[room] += 1
    tasks = [(case, i) for case in cases for i in range(2)]
    if HARD_AUDIT:
        previous = read(OUT / "pilot-plan.json")["branches"]
        assert [(case["id"], i) for case, i in tasks] == [(b["id"], b["index"]) for b in previous]
        if extra:
            known = {case["id"] for case in cases}
            evaluated = [r for p in sorted(OUT.glob("pair-*.json")) + sorted(OUT.glob("target-*.json"))
                         for r in read(p)["results"] if r.get("independent_paired")]
            admitted = {r["id"] for r in evaluated}
            extra_cases = []
            for category in ("Boss", "Elite"):
                available = [case for case in plan if case["id"] in admitted - known and case["branch"]
                             and case["category"] == category]
                # Prioritize recorded public pins to exercise ordered availability.
                available.sort(key=lambda e: not any(c.get("top") or c.get("bottom") for c in e["branch"]["ends"]))
                extra_cases.extend(available[:2])
            tasks = [(case, i) for case in extra_cases for i in range(2)]
    folder = RAW / "branches" / str(time_ns())
    folder.mkdir(parents=True)
    selected = [{"id": case["id"], "encounter": case["encounter"], "number": i} for case,i in tasks]
    save(folder / "plan.json", selected)

    def one(task):
        entry, i = task
        dest = folder / entry["id"] / f"candidate{i}"
        result = run_tape(entry, dest, f"branch{i}")
        transitions = result["status"] == "branch_replayed"
        c_pass = result.get("c_proof", {}).get("status") in {"c_fields_match", "terminal_match"}
        receipt = {"id": entry["id"], "encounter": entry["encounter"], "category": entry["category"],
                "number": i, "o96_generation": entry["branch"]["transition_count"],
                "forcing": entry["branch"]["actions"][i], "search_c_terminal": entry["branch"]["ends"][i].get("terminal"),
                "candidate_end_sha256": digest(entry["branch"]["ends"][i]), "replayed": transitions,
                "boundary_certified": transitions and c_pass,
                "outcome": summarize(result), "assets": [pin(p) for p in dest.iterdir() if p.is_file()]}
        save(dest / "result.json", receipt)
        return receipt

    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(one, tasks))
    summary = {"requested": len(results), "native_transitions_replayed": sum(r["replayed"] for r in results),
         "certified_boundaries": sum(r["boundary_certified"] for r in results), "plan": pin(folder / "plan.json"),
         "observation_boundary": "next real prompt or terminal; optional original pre-draw StartTurn C field comparison",
         "records": results, "wall_s": perf_counter() - begin}
    save(folder / "summary.json", summary)
    suffix = ("-extra" if extra else "") + ("-plating" if PLATING_RETIMED else "")
    save(OUT / (f"branches{suffix}.json"), {**summary, "receipt": pin(folder / "summary.json")})
    print(Counter(r["outcome"]["status"] for r in results), flush=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["--score"]:
        dependencies()
        score_worker()
    elif sys.argv[1:] == ["--branches"]:
        branches()
    elif HARD_AUDIT and sys.argv[1:] == ["--branches-extra"]:
        branches(extra=True)
    else:
        run(int(sys.argv[1]) if len(sys.argv) > 1 else 24)
