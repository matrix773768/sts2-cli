"""Revalidate the guarded production identity on archived failure and resource cases."""
from time import perf_counter
from collections import Counter
from argparse import ArgumentParser
import traceback

from paths22 import BOOT, CHANCE21, RAW_BOOT, ROUTE, open_pin, pin, read, save, sha
from chance_runtime import Proof
from native22 import RouteSession
import guard21


def guarded_runtime():
    return RouteSession(RAW_BOOT)


def legacy_history(runtime):
    file = CHANCE21 / "resource-build.json"
    resource = Proof(open_pin(read(file)["binary"]), False)
    folder = RAW_BOOT / "historical"
    try:
        results = guard21.stress(runtime, resource, folder)
        for spec in guard21.CASES:
            results.append(guard21.historic(runtime, resource, folder, *spec))
    finally:
        resource.close()
    return results


def shared_cap(runtime):
    source = read(CHANCE21 / "terminal-common-cap-detail.json")
    prior = read(open_pin(source["source"]))["arms"]
    states = {}
    for arm in ("B2", "GB2"):
        w, row = runtime.world(source["seed"], arm, trace=True)
        assert row["verified"] and row["status"] == prior[arm]["status"]
        assert row["world"]["tape"] == prior[arm]["world"]["tape"] and w["hash"] == prior[arm]["world"]["hash"]
        states[arm] = row
    triggers = [q["ending_recovery"] for q in states["GB2"]["recorded_queries"] if q.get("ending_recovery")]
    assert len(triggers) == 1 and triggers[0] == source["guard"]
    path = RAW_BOOT / "historical" / "shared-natural-cap.json.gz"
    save(path, dict(source=source, arms=states))
    return dict(file=pin(path), before=states["B2"]["steps"], after=states["GB2"]["steps"],
                cap_seed=source["seed"], trigger=triggers[0], clear=states["GB2"]["status"],
                hp=states["GB2"]["world"]["settled"][-1]["hp"])


def public_top(runtime):
    prior = read(CHANCE21 / "fallback-engineering.json")
    raw = read(open_pin(prior["file"]))
    w, result = runtime.world(prior["seed"], "JBK2", trace=True)
    assert result["verified"], result.get("failure")
    failures = [(q, r) for q in result["b_receipts"] for r in q["samples"] if r.get("rejected_public_fields")]
    assert len({q["step"] for q, _ in failures}) == prior["fallback_roots"]
    assert all(not q["applied"] and q["quote"] is None and w["tape"][q["step"]] == q["actor"] for q, _ in failures)
    fields = Counter(k for _, r in failures for k in r["rejected_public_fields"])
    assert fields == prior["fields"]
    path = RAW_BOOT / "historical" / "public-top.json.gz"
    save(path, dict(source=prior["file"], archived_identity=sorted(raw), result=result))
    return dict(file=pin(path), retained_failure=prior["file"], fields=fields, status=result["status"],
                fallback_roots=prior["fallback_roots"])


def run():
    started = perf_counter()
    results = {}
    errors = []
    runtime = guarded_runtime()
    try:
        for name, fn in (("historical", legacy_history), ("shared_cap", shared_cap), ("public_top", public_top)):
            try:
                results[name] = fn(runtime)
                print("safety", name, "verified", flush=True)
            except Exception:
                errors.append(dict(section=name, failure=traceback.format_exc()))
                print(errors[-1]["failure"], flush=True)
                runtime.reset()
    finally:
        runtime.close()
    guard21.RAW, guard21.OUT = RAW_BOOT, BOOT
    guard21.Session = guarded_runtime
    try:
        guard21.g3()
        result = read(BOOT / "g3-native-cap.json")
        assert result["exact_cap_reproduction"] and result["quote_parity"] and result["guarded_verified"]
        results["original_g3"] = sha(BOOT / "g3-native-cap.json")
    except Exception:
        errors.append(dict(section="original_g3", failure=traceback.format_exc()))
        print(errors[-1]["failure"], flush=True)
    save(BOOT / "safety.json", dict(passed=not errors, errors=errors, results=results,
        build=sha(ROUTE / "build.json"), ending_limit=32, cut_is_missing_label=True,
        wall_s=perf_counter()-started))
    assert not errors


def follow(focused=False):
    audit=ROUTE/("act-termination-focused.json" if focused else "act-termination.json")
    rows=read(audit)["rows"]
    seeds=[r for r in rows if r["arm"]=="B2" and (r.get("longest",0)>=32 or r.get("status")=="Truncated")]
    runtime=guarded_runtime()
    outcomes=[]
    try:
        for sample in seeds:
            old=read(open_pin(sample["file"]))["world"]
            seed=sample["seed"]
            _,g=runtime.world(seed,"GB2",trace=True)
            assert g["verified"],g.get("failure")
            old_tape=old["world"]["tape"]
            tape=g["world"]["tape"]
            first=next((i for i,(a,b) in enumerate(zip(old_tape,tape)) if a!=b),None)
            guard=[dict(step=q["step"],mark=q["ending_recovery"]) for q in g["recorded_queries"] if q.get("ending_recovery")]
            if first is not None:
                assert guard and guard[0]["step"]<=first
                assert old_tape[:guard[0]["step"]]==tape[:guard[0]["step"]]
            path=RAW_BOOT/"historical"/"latest-guard"/f"{seed}.json.gz"
            save(path,dict(original=sample["file"],guarded=g))
            outcomes.append(dict(seed=seed,before_status=old["status"],after_status=g["status"],
                before_steps=old["steps"],after_steps=g["steps"],first_difference=first,guard=guard,file=pin(path),
                last_hp=g["world"]["settled"][-1]["hp"] if g["world"]["settled"] else None))
    finally:
        runtime.close()
    save(BOOT/"latest-guard.json",dict(audit=sha(audit),case_id="isolated safety follow-up of primary anomalies",rows=outcomes))


if __name__ == "__main__":
    p=ArgumentParser()
    p.add_argument("--follow",action="store_true")
    p.add_argument("--focused",action="store_true")
    args=p.parse_args()
    if args.follow:
        follow(args.focused)
    else:
        run()
