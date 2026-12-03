"""Recount the two formal panels from native rows and reconcile each Victory to its replay."""
from collections import Counter
from math import isclose

from night_inputs import LOG, OUT, assets, full, read, save, zipped


def count_panel(rows, seeds, tag, panel, lock, evidence):
    assert [r["seed"] for r in rows] == list(seeds)
    assert all(r["rng"] == r["seed"] and not r["interventions"] for r in rows)
    assert all(isinstance(r["floor"], int) and r["floor"] >= 0 for r in rows)
    status = Counter(r["status"] for r in rows)
    for r in rows:
        if r["status"] != "Victory":
            continue
        prefix = "replication-" if panel == "replication" else ""
        path = LOG / "victories" / f"{prefix}{tag}-{r['seed']}.json.gz"
        record = zipped(path)
        assert record["policy"] == lock["candidates"][tag]
        assert record["protocol"] == full(r["seed"])
        assert record["native"] == lock["design"] and record["outside"] == lock["outside"]
        assert record["original"] == r
        replay = record["independent"]
        for field in ("seed", "rng", "steps", "status", "floor", "boss", "pass", "actions_hash", "interventions", "tape"):
            assert replay[field] == r[field], (tag, panel, r["seed"], field)
        assert len(r["tape"]) == r["steps"] and r["pass"] == [1,2,3,4]
        evidence.append(dict(model=tag, panel=panel, seed=r["seed"], steps=r["steps"],
                             actions_hash=r["actions_hash"], proof=assets.entry(path)))
    total_floor = sum(r["floor"] for r in rows)
    return dict(n=len(rows), wins=status["Victory"], floor_sum=total_floor,
                mean_floor=total_floor/len(rows), status=dict(status))


def reconcile():
    lock = read(LOG / "makeup-lock.json")["lock"]
    complete = read(LOG / "makeup-complete.json")
    assert complete["lock"] == assets.entry(LOG / "makeup-lock.json")
    primary_lo, primary_hi = lock["primary"]
    extra_lo, extra_hi = lock["replication"]
    spec = read(OUT / "full-replication.json")
    assert assets.sha(OUT/"full-replication.json") == lock["replication_contract_sha256"]
    assert primary_hi-primary_lo+1 == 1024 and extra_hi-extra_lo+1 == 12288
    assert primary_hi < extra_lo
    primary_lock = read(LOG/"confirm-lock.json")
    replication_lock = read(LOG/"full-replication/lock.json")
    assert primary_lock["candidates"] == replication_lock["candidates"] == lock["candidates"]
    assert (primary_lock["full"], primary_lock["donor"]) == (lock["primary"], lock["donor"])
    assert replication_lock["native"] == lock["design"] and replication_lock["outside"] == lock["outside"]
    assets.verify(replication_lock["native"])
    assets.verify(replication_lock["outside"])
    outcomes = {}
    evidence = []
    secondary = read(LOG / "full-replication/result.json")["policies"]
    for tag, pin in lock["candidates"].items():
        assets.verify(pin)
        original = zipped(LOG / "final" / f"{tag}.json.gz")
        assert original["result"]["weight"] == pin["sha256"]
        first = count_panel(original["episodes"]["full"], range(primary_lo, primary_hi+1), tag, "primary", lock, evidence)
        target = original["result"]["stats"]["full"]
        assert first["n"] == target["n"] and first["wins"] == target["rank"][0] and first["status"] == target["status"]
        assert isclose(first["mean_floor"], target["rank"][1], rel_tol=0, abs_tol=1e-12)
        rows = []
        for wave in range(spec["waves"]):
            chunk = zipped(LOG / "full-replication" / f"{wave:02}-{tag}.json.gz")
            begin = extra_lo + wave*spec["per_wave"]
            assert [r["seed"] for r in chunk] == list(range(begin, begin+spec["per_wave"]))
            rows.extend(chunk)
        second = count_panel(rows, range(extra_lo, extra_hi+1), tag, "replication", lock, evidence)
        target = secondary[tag]
        assert all(second[k] == target[k] for k in ("n","wins","status"))
        assert isclose(second["mean_floor"],target["mean_floor"],rel_tol=0,abs_tol=1e-12)
        n = first["n"]+second["n"]
        outcomes[tag] = dict(primary=first, replication=second, combined=dict(n=n, wins=first["wins"]+second["wins"],
            mean_floor=(first["floor_sum"]+second["floor_sum"])/n))
    assert {r["proof"]["path"] for r in evidence} == {
        p.relative_to(assets.ROOT).as_posix() for p in (LOG/"victories").glob("*.json.gz")}
    assert assets.entry(assets.verify(lock["latest_checkpoint"])) == lock["latest_checkpoint"]
    saved_wins = read(OUT / "verified-victories.json")
    for panel in ("primary", "replication"):
        assert saved_wins[panel] == sum(r["panel"] == panel for r in evidence)
    donor = zipped(OUT / "first-clear.json.gz")
    assert donor["source"] == "training-donor" and donor["job"]["sample"] and not donor["job"]["assist"]
    receipt = read(LOG/"independent-verifications"/"first-clear.json.gz.json")
    assert receipt["evidence"]["sha256"] == assets.sha(OUT/"first-clear.json.gz")
    assert receipt["tape_equal"] and receipt["status"] == "Victory" and not receipt["interventions"]
    assert receipt["seed"] == donor["job"]["seed"] and receipt["actions_hash"] == donor["original"]["actions_hash"]
    assert not (primary_lo <= donor["job"]["seed"] <= primary_hi or extra_lo <= donor["job"]["seed"] <= extra_hi)
    summary = dict(worlds=dict(primary=lock["primary"], replication=lock["replication"]),
                   models=outcomes, frozen_weights=lock["candidates"], protocol_lock=complete["lock"],
                   formal_victories=evidence, formal_model_runs=sum(r["combined"]["n"] for r in outcomes.values()),
                   donor_first=dict(seed=donor["job"]["seed"], update=donor["update"], steps=donor["original"]["steps"],
                                   actions_hash=donor["original"]["actions_hash"], evidence_sha256=assets.sha(OUT/"first-clear.json.gz")))
    assert summary["formal_model_runs"] == 53248
    save(OUT / "independent-evaluation.json", summary)


if __name__ == "__main__":
    reconcile()
