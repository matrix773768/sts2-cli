"""Reverse-bind a cold official SN tape to the frozen Rust physical action IDs."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from functools import partial
import os
from time import perf_counter, time_ns
import sys

from ceiling01_capture import dependencies
from ceiling02_binding import (Difference, compatible, completed_selection_wrapper, exact_picker,
                               name, parts, reward_kind, same_menu)
from ceiling02_pair import JsonPipe, Official, StateGate, payload_hash
from ceiling02_paths import OUT, RAW, artifact, checked, digest, pin, read, save


def fixture_receipt(receipt, name):
    item, = [a for a in receipt["assets"] if a["path"].endswith("/sn/" + name)]
    return checked(item)[0]


def source_native_digest(original):
    return digest({key: value for key, value in original.items() if key != "audited_enemy_targets"})


def exact_original(rust_state, original, chosen, opening, gate, original_indices=None):
    matches = []
    for candidate in rust_state["menu"]:
        position = None
        if original_indices is not None and candidate["deck_position"] is not None:
            position = original_indices[candidate["deck_position"]]
            if position is None:
                continue
        try:
            same = exact_picker(rust_state, candidate, original, gate.uid, original_position=position)
        except Difference:
            same = None
        if same is not None:
            if same["row"] == chosen["row"]:
                matches.append((candidate, same))
        elif compatible(rust_state, candidate, original, chosen, opening):
            matches.append((candidate, chosen))
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1 and all(c[1].get("replay_instance") for c in matches):
        actual = original["proof"]["selection"]
        ordinal = chosen["Index"]
        pool = [p for p in actual["physical"] if p["ordinal"] == ordinal and not p["picked"]]
        if pool:
            first = pool[0]
            exact = {("deck", first["deck"]), ("battle", first["card"]["instance"])}
            concrete = [c for c in matches if tuple(c[1]["replay_instance"]) in exact]
            if len(concrete) == 1:
                return concrete[0]
    raise Difference("inverse_action_unbound", candidates=[a for a,_ in matches],
                     chosen=chosen, official_phase=original["decision"], rust_phase=rust_state["run"]["phase"],
                     rust_menu=rust_state["menu"])


def outside_wrapper(rust, original, chosen):
    if chosen["row"] == completed_selection_wrapper(rust, original):
        return "confirmed_already_completed_selection"
    if chosen["verb"] == "Proceed" and rust["run"]["phase"] == "MapChoice" and not rust["board"]:
        proof = original["proof"]["actions"]
        phase = original["decision"]
        if (phase == "Rest" and not any(x.get("rest") for x in proof)
                or phase == "Treasure" and all(x["verb"] in {"Proceed", "DiscardPotion", "UsePotion"} for x in proof)
                or phase == "Event" and any(x["IsProceed"] and x["Legal"] for x in original["eventOptions"] or [])
                or phase == "Reward" and all(reward_kind(x["reward"]["type"]) == "card" for x in proof if x.get("reward"))):
            return "official_only_proceed"
    if (chosen["verb"] == "OpenChest" and original["decision"] == "Treasure" and rust["run"]["phase"] == "Rewards"
            and any(label.startswith("Chest/") for _,label in rust["run"]["rewards"])):
        return "open_chest_before_same_native_offer"
    return None

def restore(origin, directory):
    from spire.schema import G

    directory.mkdir(parents=True)
    seed = origin["seed"]
    source = read(checked(origin["tape"])[0])
    assert source["seed"] == seed and origin["cold_verified"]
    actions = source["steps"]
    native_ref = artifact("build-auditor-plating.json")["binary"]
    native = checked(native_ref)[0]
    tape = []
    binding_ledger = []
    at = 0
    start = perf_counter()
    status = "inverse_unresolved"
    physical = None
    difference = None
    try:
        with ExitStack() as ctx:
            rust = ctx.enter_context(JsonPipe([native], directory / "rust.stderr.log", os.environ.copy()))
            official = ctx.enter_context(Official(seed, directory))
            state = rust.ask({"seed": seed})
            opening = state["private"]["opening"]
            gate = StateGate()
            frame = official.reset()
            pending_remove = None
            deferred = None
            preview_open = False
            for at, archived in enumerate(actions):
                if frame.is_terminal:
                    raise Difference("inverse_early_original_terminal", at=at)
                original = official.state(frame)
                if payload_hash(frame) != archived["public"] or source_native_digest(original) != archived["native"]:
                    raise Difference("inverse_source_replay_delta", at=at, decision=original["decision"])
                chosen = original["proof"]["actions"][archived["row"]]
                if preview_open:
                    if original["decision"] != "CardReward" or chosen.get("alternative") != "Skip":
                        raise Difference("inverse_reward_preview_cancel_delta", chosen=chosen)
                    frame = official.step(chosen)
                    if frame.is_terminal or official.state(frame)["decision"] != "Reward":
                        raise Difference("inverse_reward_preview_not_returned")
                    gate.compare(state, official.state(frame))
                    binding_ledger.append({"official": at, "rust": None, "rule": "verified_no_effect_reward_preview_cancel"})
                    preview_open = False
                    continue
                wrapper = outside_wrapper(state, original, chosen)
                if wrapper:
                    binding_ledger.append({"official": at, "rust": None, "rule": wrapper})
                    frame = official.step(chosen)
                    if not frame.is_terminal:
                        gate.compare(state, official.state(frame))
                    continue
                if not pending_remove and not deferred:
                    gate.compare(state, original, opening=state["step"] == 0)
                if (chosen.get("reward") and reward_kind(chosen["reward"]["type"]) == "card"
                        and original["decision"] == "Reward" and at+1 < len(actions)
                        and actions[at+1]["decision"] == "CardReward" and actions[at+1]["action"].get("alternative") == "Skip"):
                    native_offer, _ = exact_original(state, original, chosen, opening, gate)
                    if parts(native_offer)[0] != "TakeReward":
                        raise Difference("inverse_reward_preview_offer_delta", chosen=chosen, rust=native_offer)
                    frame = official.step(chosen)
                    preview_open = True
                    binding_ledger.append({"official": at, "rust": None, "rule": "original_reward_preview"})
                    continue
                shop = chosen.get("shop")
                if shop and shop["type"] == "MerchantCardRemovalEntry" and not pending_remove:
                    if state["run"]["phase"] != "Shop" or state["run"]["shop"]["removal_cost"] != shop["cost"]:
                        raise Difference("inverse_shop_remove_price_delta", chosen=shop, rust=state["run"].get("shop"))
                    pending_remove = shop
                    binding_ledger.append({"official": at, "rust": None, "rule": "official_shop_remove_picker"})
                    frame = official.step(chosen)
                    continue
                selection = original["proof"]["selection"]
                if (deferred is None and selection and not selection["picked"] and selection["MinSelect"] == 2
                        and selection["MaxSelect"] == 2 and chosen["verb"] == "SelectCard"):
                    if selection["kind"] == "DeckTransform" and selection["source"] == "MORPHIC_GROVE":
                        deferred = {"count": 0, "kind": "TransformDeckCard", "positions": list(range(len(state["run"]["deck"])))}
                    elif selection["kind"] == "SimpleGridRewards" and selection["PromptKey"] == "ROOM_FULL_OF_CHEESE.pages.GORGE.selectionScreenPrompt":
                        deferred = {"count": 0, "kind": "GrantDeckCard", "positions": None}
                if pending_remove and (not selection or selection["kind"] != "DeckRemoval" or chosen["verb"] != "SelectCard"):
                    raise Difference("inverse_shop_remove_picker_delta", original=selection, chosen=chosen)
                candidate, exact = exact_original(state, original, chosen, opening, gate,
                                                   deferred["positions"] if deferred else None)
                kind, _ = parts(candidate)
                if pending_remove and kind != "ShopRemoveCard":
                    raise Difference("inverse_shop_remove_action_delta", rust=candidate)
                if deferred:
                    if kind != deferred["kind"]:
                        raise Difference("inverse_deferred_action_delta", rust=candidate, desired=deferred["kind"])
                    positions = deferred["positions"]
                    if positions is not None:
                        positions.pop(candidate["deck_position"])
                        positions.append(None)
                    deferred["count"] += 1
                    if deferred["count"] == 2:
                        deferred = None
                frame = official.step(chosen)
                state = rust.ask({"action": candidate["id"]})
                binding_ledger.append({"official": at, "rust": candidate["id"], "rule": kind,
                                       "exact": exact.get("replay_instance")})
                tape.append(candidate["id"])
                pending_remove = None
            if frame.is_terminal or pending_remove or deferred or preview_open or not bool(frame.gvals[G.IN_COMBAT]):
                raise Difference("inverse_not_at_active_boss", pending=pending_remove or deferred)
            root = official.state(frame)
            if source["end"]["public"] != payload_hash(frame) or source["end"]["native"] != source_native_digest(root):
                raise Difference("inverse_initial_boss_private_delta", expected=source["end"])
            assert state["private"]["encounter"][0] == source["end"]["encounter"]
            gate.compare(state, root)
            mapping = same_menu(state, root, opening, gate.uid)
            physical = digest({"rust": state, "public": payload_hash(frame), "native_dotnet": root})
            save(directory / "rust-boss-root.private.json.gz", state)
            save(directory / "dotnet-boss-root.private.json.gz", root)
            status = "strict_boss_root"
    except Difference as exc:
        status, difference = exc.category, exc.evidence
    except Exception as exc:
        status, difference = "inverse_interface_exception", {"error": type(exc).__name__, "detail": str(exc)[:1000]}
    if status != "strict_boss_root" and "state" in locals():
        save(directory / "first-rust.private.json.gz", state)
    result = {"seed": seed, "status": status, "encounter": origin["end"]["encounter"], "root": physical,
              "prefix": tape, "official_steps": len(actions) if physical else at, "bindings": binding_ledger,
              "first_difference": difference, "wall_s": perf_counter() - start}
    save(directory / "inverse.private.json.gz", result)
    return result


def replay_verified_prefix(entry, rust, state, host, frame):
    """Independently replay each attested native tape, then recheck the common root."""
    source = read(checked(entry["sn_source_tape"])[0])
    raw = read(checked(entry["inverse_tape"])[0])
    if (source["seed"] != raw["seed"] or raw["seed"] != entry["seed"]
            or raw["prefix"] != entry["original_tape"] or raw["root"] != entry["expected_physical_root"]):
        raise Difference("inverse_receipt_identity_delta")
    ledger = raw["bindings"]
    native = [row["rust"] for row in ledger if row["rust"] is not None]
    if native != entry["original_tape"]:
        raise Difference("inverse_receipt_action_delta")
    # The opening comparison attaches proof-only derived fields to the cached
    # object. The production checksum covers the raw historical observation.
    for i, (step, attachment) in enumerate(zip(source["steps"], ledger, strict=True)):
        original = host.state(frame)
        if (attachment["official"] != i or payload_hash(frame) != step["public"] or source_native_digest(original) != step["native"]):
            raise Difference("independent_sn_prefix_delta", step=i)
        frame = host.step(original["proof"]["actions"][step["row"]])
        if attachment["rust"] is not None:
            state = rust.ask({"action": attachment["rust"]})
            if state.get("error"):
                raise Difference("independent_rust_prefix_error", step=i, detail=state)
    return state, frame, ledger


def assess(name, limit="18"):
    dependencies()
    if name in {"early-formal","retry-formal"}:
        ordered = read(OUT/"scale.json")["sources"]
        if name=="retry-formal":
            found = {}
            for prev in sorted(OUT.glob("inverse-early-formal-*.json")):
                found.update((r["seed"],r["status"]) for r in read(prev)["results"])
            ordered = [s for s in ordered if found.get(s) and found[s]!="strict_boss_root"]
        else:
            ordered = ordered[:int(limit)]
        files = [RAW/"sn-sources"/"formal"/str(seed)/"result.json" for seed in ordered]
        sources = [read(path) for path in files if path.is_file()]
    else:
        sources = read(OUT / f"sn-{name}.json")["results"]
    entrants = [r for r in sources if r["cold_verified"] and r["end"]["status"] == "boss_entrance"]
    work = RAW / "inverse" / name / str(time_ns())
    work.mkdir(parents=True)
    begun = perf_counter()

    def one(entry):
        dest = work / str(entry["seed"])
        row = restore(entry, dest)
        output = {k:v for k,v in row.items() if k not in ("prefix", "bindings")}
        output["tape"] = pin(dest / "inverse.private.json.gz")
        output["assets"] = [pin(p) for p in dest.iterdir() if p.is_file()]
        print(name, row["seed"], row["status"], row["official_steps"], row["encounter"], flush=True)
        return output

    with ThreadPoolExecutor(6 if name=="pilot" else 4) as pool:
        rows = list(pool.map(one, entrants))
    save(OUT / f"inverse-{name}-{work.name}.json", {"requested": len(rows), "wall_s": perf_counter() - begun, "results": rows})


if __name__ == "__main__":
    assess(*sys.argv[1:])
