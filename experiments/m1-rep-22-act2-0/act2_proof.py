"""Independent actual tape, public transcript, and native condition receipts."""
from collections import Counter
from statistics import fmean
from time import perf_counter

from native22 import certified_quotes, fight_job, first_world_key, make_keys, make_root, pick, proof_job


def actual_tape(lab, seed, world):
    tape = world["tape"]
    audit, = lab.act_proof.check([dict(seed=seed, native_tape=tape)])
    fights = world["settled"]
    assert audit["world"] == seed and audit["hash"] == world["hash"], "real tape hash"
    settlements = [[f["actions"][-1][0], f["hp"]] for f in fights]
    assert audit["settlements"] == settlements, "real settlement HP"
    expected = [[f["entry_step"], f["floor"], f["enc"], f["room"], f["boss"], f["entry"]] for f in fights]
    assert audit["entries"][:len(fights)] == expected, "real entry identity/HP"
    actions = [[r[0], r[1]] for f in fights for r in f["actions"]]
    assert audit["actions"][:len(actions)] == actions, "real combat actions"
    if world["status"] in {"Boss1Clear", "Boss2Clear", "Death"}:
        assert audit["entries"] == expected and audit["actions"] == actions
        assert audit["drinks"][0] == sum(f["potions"] for f in fights)
    assert audit["drinks"][0] >= sum(f["potions"] for f in fights)
    assert audit["elites"] == sum(f["room"] == "Elite" and f["win"] for f in fights)
    assert audit["loss"] == sum(f["entry"] - f["hp"] for f in fights)
    assert audit["gross_loss"] == sum(max(0, f["entry"]-f["hp"]) for f in fights)
    return audit


def milestones(lab, seed, world):
    actual = world["act2_milestones"]
    return_code, = lab.boundary_proof.check([dict(seed=seed, act2_replay=world["tape"])])
    assert "failure" not in return_code, return_code
    assert return_code["milestones"] == actual, "independent act boundary or RNG stamp"
    assert return_code["steps"] == world["steps"] and return_code["end"] == world["ov_end"]
    assert return_code["death"] == (world["status"] == "Death"), "independent true death"
    first, opening, ready, second = (actual[k] for k in ("boss1", "act2_open", "act2_ready", "boss2"))
    assert (second is not None) == (world["status"] == "Boss2Clear")
    for where, mark in ((1, first), (2, second)):
        won = [f for f in world["settled"] if f["boss"] == where and f["win"]]
        assert len(won) == int(mark is not None), (where, mark)
        if won:
            assert mark["step"] == won[0]["actions"][-1][0]+1
    if opening is not None:
        assert first is not None and first["step"] <= opening["step"]
        assert opening["state"]["act"] == 2 and opening["map"]
    if ready is not None:
        assert opening is not None and opening["step"] <= ready["step"]
        assert any(a.startswith("Move {") for a in ready["legal"])
    if second is not None:
        assert ready is not None and ready["step"] < second["step"] == world["steps"]
    return return_code


def conditional_proof(lab, seed, world, data, audit, select):
    tape = world["tape"]
    fights = {x["step"]: x for x in world["ov_fights"]}
    entries = {e[0]: dict(floor=e[1], enc=e[2], room=e[3], boss=e[4], act=fights[e[0]]["entry"]["act"])
               for e in audit["entries"]}
    searches={q["step"]: q for q in world["search_log"]}
    counts = Counter()
    seconds = {}
    for kind in ("b", "c"):
        pending, selected_quotes = [], []
        for quote in data[kind + "_receipts"]:
            counts[kind + "_quotes"] += 1
            fight = entries[quote["entry"]]
            assert fight["room"] == quote["room"]
            if kind == "c":
                assert tape[quote["step"]] == quote["chosen"], "actual C admission"
            elif quote["applied"]:
                path = quote["path"]
                actual = tape[quote["step"]:quote["step"]+len(path)]
                assert actual and path[:len(actual)] == actual, "actual B continuation"
            if not select(kind, quote):
                counts[kind + "_skipped"] += sum(not r.get("failure") for r in quote["samples"])
                continue
            job = fight_job(seed, tape[:quote["step"]], fight) | {"act": fight["act"]}
            root = make_root(job, job["prefix"])
            samples = [(row, proof_job(root, row)) for row in quote["samples"]]
            counts[kind + "_submitted"] += sum(pf is not None for _, pf in samples)
            pending.extend(samples)
            selected_quotes.append(quote)
        seconds[kind + "_proof_s"] = lab.audit.verify(pending) if pending else 0.0
        bad = [r for r, request in pending if request is not None and not r["verified"]]
        assert not bad, (kind, "independent conditional replay", bad[:1])
        counts[kind + "_passed"] = sum(request is not None for _, request in pending)
        for quote in selected_quotes:
            samples = quote["samples"]
            if kind == "c":
                keys=make_keys(dict(id=f'{seed}:{quote["step"]}'), "online-C", 2)
                assert all(r["key"]==keys[r["i"]] for r in samples), "condition key schedule"
                estimates = certified_quotes([(r, True if r["verified"] else None) for r in samples], quote["candidates"])
                assert estimates == quote["estimates"] and pick(estimates, quote["candidates"]) == quote["chosen"]
            else:
                assert [r["key"] for r in samples] == first_world_key(seed,quote["step"]), "condition key schedule"
                expected = fmean(r["quote"] for r in samples) if all(r["verified"] for r in samples) else None
                assert expected == quote["quote"], "B quote recomputation"
                scores=searches[quote["step"]]["scores"]
                assert quote["applied"] == (expected is not None and scores[quote["chosen"]]-expected>1)
    return dict(counts), seconds


def verify(lab, seed, world, data, scope, select, *, act2):
    tick = perf_counter()
    audit = actual_tape(lab, seed, world)
    boundary = milestones(lab, seed, world) if act2 else None
    actual_s = perf_counter() - tick
    tick = perf_counter()
    lab.verify_outside(seed, world, scope, act2=act2)
    outside_s = perf_counter() - tick
    counts, seconds = conditional_proof(lab, seed, world, data, audit, select)
    return dict(actual=True, outside=True, actual_s=actual_s, outside_s=outside_s,
                boundary=boundary, counts=counts, **seconds)
