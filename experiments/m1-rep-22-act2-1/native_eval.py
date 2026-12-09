"""FULL-certified source acquisition, paired natural Hard fights, and two-act worlds."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from multiprocessing.util import Finalize
import os
from pathlib import Path
from statistics import fmean
from time import perf_counter, time
import traceback

from act2_adapt_job import BASE, DOMAINS, HISTORY, POLICY, ROOT, TIERS, open_pin, output, pin, read, save, sha
from act2_play import ARMS, Lab, checked_scorer, settled_contents, without_times
from native21 import actual_fight_proof
from native22 import Lane, fight_job, first_world_key, make_root, p, proof_job
from bootstrap22 import screens
from chance_design import rank

LEGACY = ARMS["Legacy-A2"]
LAB = None


class AdaptLab(Lab):
    def __init__(self, out, binary, proof_binary, model):
        super().__init__(out, binary, proof_binary)
        self.treatment = False
        self.active_queries = Counter()
        self.lane_features = Counter()
        if model is not None:
            lane = Lane("O96", "compact")
            state = p.torch.load(open_pin(model), map_location="cpu", weights_only=True)
            assert state["identity"]["model"] == "A2-H40-N"
            lane.sc.model.load_state_dict(state["weights"], strict=True)
            lane.score = checked_scorer(lane.score)
            self.lanes["A2-H40-N"] = lane

    def score_lane(self, message, arm, use_hard):
        room = message["room"]
        act = message.get("act")
        if self.treatment:
            assert act in (1, 2)
        self.active_queries[f"{act}/{room}"] += 1
        if self.treatment and use_hard and act == 2 and room in TIERS:
            self.lane_features[f"{act}/{room}"] += 1
            return self.lanes["A2-H40-N"]
        return super().score_lane(message, arm, use_hard)

    def reset_counts(self, treatment):
        self.treatment = treatment
        self.active_queries.clear()
        self.lane_features.clear()

    def evaluation_world(self, seed, arm):
        self.reset_counts(arm == "Adapt")
        data = self.cross_act(seed, LEGACY, chance=True, match_legacy=False)
        data.update(scoring=dict(total=dict(self.active_queries), adapted=dict(self.lane_features)))
        return data


def setup(executable, proof, model):
    global LAB
    LAB = AdaptLab(output(), Path(executable), Path(proof), model)
    Finalize(None, LAB.close, exitpriority=25)


def entry_record(world, fight):
    start = fight["entry_step"]
    original = next(f for f in world["ov_fights"] if f["step"] == start)
    assert original["entry"]["act"] == 2
    return dict(seed=world["world"], job=fight_job(world["world"], world["tape"][:start], fight) | {"act": 2},
                room=fight["room"], encounter=fight["enc"], start=start, public=original["entry"],
                actual=dict(entry_hp=fight["entry"], hp=fight["hp"], win=fight["win"],
                            before=fight["before"], after=fight["after"],
                            actions=[r[1:] for r in fight["actions"]], potions=fight["potions"]))


def acquisition(seed, role):
    data = LAB.evaluation_world(seed, "Old")
    entries, roots = [], []
    if data["verified"]:
        world = data["world"]
        steps = {f["step"] for f in world["ov_fights"] if f["entry"]["act"] == 2}
        for fight in world["settled"]:
            if fight["entry_step"] in steps and fight["room"] in TIERS:
                entries.append(entry_record(world, fight))
        if role == "source-same-root":
            candidates = screens(world, False)
            for tier in TIERS:
                for root in candidates[tier]:
                    if root["start"] in steps:
                        roots.append(root | {"job": root["job"] | {"act": 2}})
    return dict(data=data, entries=entries, roots=roots)


def compare_first(old, new):
    a, b = old["world"], new["world"]
    x, y = a["act2_milestones"], b["act2_milestones"]
    for boundary in ("boss1", "act2_open", "act2_ready"):
        assert x[boundary] == y[boundary], boundary
    stop = x["act2_ready"]["step"] if x["act2_ready"] else a["steps"]
    assert a["tape"][:stop] == b["tape"][:stop], "Act I physical tape"
    if x["act2_ready"] is None:
        assert a["status"] == b["status"] and a["steps"] == b["steps"] and a["ov_end"] == b["ov_end"]
    for field in ("search_log", "ov_fights", "rows"):
        assert without_times([r for r in a[field] if r["step"] < stop]) == without_times(
            [r for r in b[field] if r["step"] < stop]), field
    assert settled_contents(a, stop) == settled_contents(b, stop), "Act I physical settlements"
    for field in ("b_receipts", "c_receipts"):
        left, right = ([r for r in d["result"][field] if r["step"] < stop] for d in (old, new))
        assert without_times(left) == without_times(right), field
    assert not old["scoring"]["adapted"] and all(k in ("2/Elite", "2/Boss") for k in new["scoring"]["adapted"])
    return stop


def paired_world(seed):
    order = ("Old", "Adapt") if seed % 2 == 0 else ("Adapt", "Old")
    arms = {label: LAB.evaluation_world(seed, label) for label in order}
    if not all(d["verified"] for d in arms.values()):
        return dict(seed=seed, arms=arms, certified=False, error=[d.get("error") for d in arms.values()])
    try:
        stop = compare_first(arms["Old"], arms["Adapt"])
    except Exception:
        return dict(seed=seed, arms=arms, certified=False, error=traceback.format_exc())
    return dict(seed=seed, arms=arms, certified=True, act1_equal_through=stop)


def verify_isolated_b(job, world, data):
    by_step = {r["step"]: r for r in world["search_log"]}
    quotes = data["b_receipts"]
    requests = []
    for q in quotes:
        step, path = q["step"], q["path"]
        actual = world["tape"][step:step+len(path)]
        if q["applied"]:
            assert actual and actual == path[:len(actual)]
        full_tape = job["prefix"]+world["tape"][:step]
        assert [s["key"] for s in q["samples"]] == first_world_key(job["seed"], len(full_tape))
        root = make_root(job, full_tape)
        requests.extend((row, proof_job(root, row)) for row in q["samples"])
    proof_s = LAB.audit.verify(requests) if requests else 0.0
    assert all(r["verified"] for r, pf in requests if pf is not None)
    for q in quotes:
        expected = fmean(r["quote"] for r in q["samples"]) if all(r["verified"] for r in q["samples"]) else None
        assert expected == q["quote"]
        scores = by_step[q["step"]]["scores"]
        assert q["applied"] == (expected is not None and scores[q["chosen"]]-expected > 1)
    return dict(B=len(quotes), submitted=sum(pf is not None for _, pf in requests), seconds=proof_s)


def isolated(root, treatment):
    LAB.reset_counts(treatment)
    job = dict(root["job"], record=True, extended=True, audit_root_public=True, ov_record=True)
    begin = perf_counter()
    world, info = LAB.run(job, "B2-NBC")
    item = dict(world=world, info=info, certified=False, adapted=dict(LAB.lane_features))
    try:
        assert info["invalid"] == 0 and not info["c_receipts"]
        assert world["status"] in ("BattleVictory", "Death") and len(world["settled"]) == 1, world["status"]
        fight, = world["settled"]
        # Practice emits the exact native combat tape in the settlement actions.
        world["tape"] = info["tape"] = [a[1] for a in fight["actions"]]
        assert len(world["tape"]) == world["steps"]
        before = world["audit_root_public"]["board"]
        assert before["hp"] == fight["entry"] == root["actual"].get("entry_hp", root["public"]["hp"])
        assert fight["before"] == root["actual"]["before"]
        assert before["max_hp"] == fight["before"][0]
        # Potion-Shaped Rock and other combat-start effects live in the battle board.
        # Permanent inventory and its slot identities come from the native run projection.
        entered, = world["ov_fights"]
        assert entered["entry"] == root["public"]
        assert world["audit_root_public"]["deck"] == root["public"]["deck"]
        proof = actual_fight_proof(job, fight, LAB.proof)
        checks = verify_isolated_b(job, world, info)
        resource, = LAB.boundary_proof.check([dict(seed=job["seed"], act2_replay=job["prefix"]+world["tape"])])
        assert resource["steps"] == len(job["prefix"])+len(world["tape"]) and resource["end"] == world["ov_end"]
        start, end = root["public"], resource["end"]
        tails = [{name: (count, active) for name, count, active in inv["native_counters"]}.get("LizardTail")
                 for inv in (start, end)]
        revives = dict(fairy=start["potions"].count("FairyInABottle")-end["potions"].count("FairyInABottle"),
                       lizard=int(tails[0] in ((0, True), (None, True)) and tails[1] is not None and tails[1][0] == 1))
        item.update(certified=True, proof=proof, conditional=checks,
                    resource_proof=resource,
                    summary=dict(win=fight["win"], Y=max(0, fight["hp"]), entry=fight["entry"],
                        hp=fight["hp"], before=fight["before"], after=fight["after"], potions=fight["potions"],
                        actions=len(fight["actions"]), search_steps=info["search_steps"], b_quotes=checks["B"],
                        b_applied=info["b_overrides"], c_forward_ns=sum(v.get("c_forward_ns", 0)
                            for v in info["host"]["C_score"].values()), service_s=perf_counter()-begin,
                        run_s=info["wall_s"], terminal=info["terminal"], revive=revives))
    except Exception:
        item["error"] = traceback.format_exc()
    return item


def paired_fight(root):
    order = ("Old", "Adapt") if root["seed"] % 2 == 0 else ("Adapt", "Old")
    arms = {label: isolated(root, label == "Adapt") for label in order}
    certified = all(r["certified"] for r in arms.values())
    if certified:
        try:
            assert arms["Old"]["world"]["audit_root_public"] == arms["Adapt"]["world"]["audit_root_public"]
            # Resetting at the entry is valid only if Old reproduces the source's actual combat.
            old, = arms["Old"]["world"]["settled"]
            actual = root["actual"]
            assert all(old[k] == actual[k] for k in ("hp", "win", "before", "after", "potions"))
            assert [r[1:] for r in old["actions"]] == actual["actions"]
        except AssertionError:
            return dict(root=root, arms=arms, certified=False, error=traceback.format_exc())
    return dict(root=root, arms=arms, certified=certified)


def work(item):
    part, role, assigned = item
    rows, stats = [], []
    for entry in assigned:
        tick = perf_counter()
        try:
            if role.startswith("source-"):
                row = acquisition(entry, role)
                brief = dict(seed=entry, certified=row["data"]["verified"], status=row["data"]["status"],
                             entries=dict(Counter(r["room"] for r in row["entries"])), roots=len(row["roots"]),
                             error=row["data"].get("error"))
            elif role in ("natural", "pilot-natural"):
                row = paired_fight(entry)
                brief = dict(seed=entry["seed"], room=entry["room"], encounter=entry["encounter"],
                             certified=row["certified"], arms={k: v.get("summary") for k,v in row["arms"].items()},
                             error=row.get("error") or [v.get("error") for v in row["arms"].values() if v.get("error")])
            else:
                row = paired_world(entry)
                brief = dict(seed=entry, certified=row["certified"], error=row.get("error"),
                             arms={k: world_summary(v) for k, v in row["arms"].items()})
        except Exception:
            row = dict(assignment=entry, certified=False, error=traceback.format_exc())
            brief = dict(seed=entry if isinstance(entry, int) else entry["seed"], certified=False, error=row["error"])
            if isinstance(entry, dict):
                brief.update(room=entry["room"], encounter=entry["encounter"])
        rows.append(row)
        stats.append(dict(brief, seconds=perf_counter()-tick))
    path = output()/"worlds"/f"{part:05}.json.gz"
    save(path, rows)
    return dict(part=part, raw=pin(path), rows=stats)


def world_summary(data):
    world = data["world"]
    marks = world["act2_milestones"]
    step = marks["act2_open"]["step"] if marks["act2_open"] else world["steps"]
    second = [f for f in world["settled"] if f["entry_step"] >= step]
    return dict(status=data["status"], proved=data["verified"], first=marks["boss1"] is not None,
                entered=marks["act2_ready"] is not None, reached=any(f["boss"] == 2 for f in second),
                win=marks["boss2"] is not None, death=next((f["room"] for f in second if not f["win"]), None),
                fights=dict(Counter(f["room"] for f in second)), losses=sum(f["entry"]-f["hp"] for f in second),
                potions=sum(f["potions"] for f in second), resources=world["ov_end"],
                terminal=world["settled"][-1]["after"] if world["settled"] else None,
                timing=data["service_s"], adapted=data["scoring"]["adapted"])


def natural_roster(source, n, repair=None):
    index = read(ROOT/source/"result.json")
    if repair:
        patched = read(ROOT/repair/"result.json")
        assert read(open_pin(patched["plan"]))["repair_of"] == pin(ROOT/source/"result.json")
        index["parts"] += patched["parts"]
    found = {tier: {} for tier in TIERS}
    for part in index["parts"]:
        for row in read(open_pin(part["raw"])):
            for entry in row.get("entries", []):
                key = entry["seed"]
                # One fight of each room tier per source. Choice is independent of baseline result.
                found[entry["room"]].setdefault(key, entry | {"source": part["raw"]})
    selected = []
    for tier, matches in found.items():
        assert len(matches) >= n, (tier, len(matches), n)
        order = sorted(matches, key=lambda i: rank("act2-1/natural-roster", tier, i))
        selected.append([matches[i] for i in order[:n]])
    return [root for pair in zip(*selected, strict=True) for root in pair], {k: len(v) for k,v in found.items()}


def main():
    arg = ArgumentParser(description=__doc__)
    arg.add_argument("role", choices=("source-natural", "source-same-root", "source-engineering",
                                     "pilot-natural", "natural", "pilot-two-act", "two-act"))
    arg.add_argument("--native", default="native-v1")
    arg.add_argument("--model")
    arg.add_argument("--source")
    arg.add_argument("--acceptance")
    arg.add_argument("--repair")
    arg.add_argument("--resume")
    arg.add_argument("--recover")
    arg.add_argument("--workers", type=int, default=8)
    arg.add_argument("--count", type=int)
    cli = arg.parse_args()
    assert 1 <= cli.workers <= 8
    old = cli.native == "historical"
    artifact_path = HISTORY/"native-query-v4/artifact.json" if old else ROOT/cli.native/"artifact.json"
    artifact = read(artifact_path)
    exe = open_pin(artifact["binary"])
    proof = open_pin(artifact["act2_proof"]["binary"] if old else artifact["proof"])
    model = read(ROOT/cli.model/"result.json")["best"]["file"] if cli.model else None
    baseline = cli.role.startswith("source-")
    assert (model is None) == baseline and (not old or baseline)
    source, pool, repair_of = None, None, None
    recovered = None
    recover_path = None
    if cli.recover:
        assert cli.role == "natural" and cli.resume is None
        recover_path = ROOT/cli.recover/"result.json"
        recovered = read(recover_path)
        frozen = read(open_pin(recovered["plan"]))
        assert frozen["role"] == cli.role and frozen["model"] == model and frozen["backend"] == artifact["binary"]
        assert recovered["completed"] == recovered["assigned"] and "repair_parts" not in recovered
    if cli.role.endswith("natural") and not baseline:
        assert cli.source and cli.count in ({2, 4, 8} if cli.role == "pilot-natural" else {128, 256})
        if recovered:
            seeds, pool = frozen["roster"], frozen["available"]
            assert len(seeds) == 2*cli.count
        else:
            seeds, pool = natural_roster(cli.source, cli.count, cli.repair)
        source = pin(ROOT/cli.source/"result.json")
        domain = "engineering" if cli.role == "pilot-natural" else "natural"
        start, span = DOMAINS[domain]
        assert all(start <= s["seed"] < start+span for s in seeds)
    else:
        domain = cli.role.removeprefix("source-") if baseline else ("engineering" if cli.role.startswith("pilot-") else "two-act")
        start, span = DOMAINS[domain]
        count = cli.count or span
        assert 0 < count <= span
        seeds = list(range(start, start+count))
        if cli.repair:
            assert baseline
            prior = ROOT/cli.repair/"result.json"
            report = read(prior)
            original = read(open_pin(report["plan"]))
            assert original["role"] == cli.role
            admitted = {r["seed"] for part in report["parts"] for r in part["rows"] if r["certified"]}
            seeds = [s for s in original["roster"] if s not in admitted]
            assert all(start <= s < start+span for s in seeds)
            repair_of = pin(prior)
    acceptance = None
    if not baseline and not cli.role.startswith("pilot-"):
        assert cli.acceptance, "Run the paired pilot before confirmation"
        path = ROOT/cli.acceptance/"result.json"
        report = read(path)
        assert report["certified"] == report["assigned"] >= 4 and report["stop"] is None
        prior = read(open_pin(report["plan"]))
        assert prior["model"] == model and prior["backend"] == artifact["binary"]
        assert prior["role"] == "pilot-"+cli.role
        acceptance = pin(path)
    plan = dict(base=BASE, role=cli.role, domain=domain, policy=sha(POLICY), backend=artifact["binary"],
                backend_artifact=pin(artifact_path), model=model, source=source, roster=seeds, available=pool,
                validation="FULL", workers=cli.workers, acceptance=acceptance, scope=list(TIERS),
                repair=cli.repair, repair_of=repair_of)
    previous = []
    if cli.resume:
        earlier = ROOT/cli.resume
        old_plan = read(earlier/"plan.json")
        assert all(old_plan[k] == plan[k] for k in plan if k != "workers")
        last = earlier/"result.json"
        saved = read(last if last.exists() else earlier/"progress.json")
        assert saved["assigned"] == len(seeds) and saved["completed"] < len(seeds)
        previous = saved["parts"]
        assert [p["part"] for p in previous] == list(range(len(previous)))
        assert all(open_pin(p["raw"]).exists() for p in previous)
        plan["resumed"] = pin(earlier/"plan.json")
    if recovered:
        assert all(frozen[k] == plan[k] for k in plan if k != "workers")
        plan["recover_identity"] = pin(recover_path)
    save(output()/"plan.json", plan)
    (output()/"worlds").mkdir()
    clock = perf_counter()
    end = datetime.fromisoformat(os.environ["FAST1_DEADLINE"]).timestamp()
    parts, reason = list(previous), None
    completed = sum(len(p["rows"]) for p in previous)
    passed = sum(r["certified"] for p in previous for r in p["rows"])
    todo = seeds
    if recovered:
        prior_rows = [r for part in recovered["parts"] for r in part["rows"]]
        todo = [root for root,r in zip(seeds,prior_rows,strict=True) if not r["certified"]]
        assert all(r["seed"] == root["seed"] for root,r in zip(seeds,prior_rows,strict=True))
    items = [(i//4, cli.role, todo[i:i+4]) for i in range(completed,len(todo),4)]
    with ProcessPoolExecutor(max_workers=cli.workers, initializer=setup, initargs=(exe, proof, model)) as workers:
        for offset in range(0, len(items), cli.workers):
            if time() >= end-90:
                reason = "deadline reserve"
                break
            wave = list(workers.map(work, items[offset:offset+cli.workers]))
            parts.extend(wave)
            rows = [r for part in wave for r in part["rows"]]
            completed += len(rows)
            passed += sum(r["certified"] for r in rows)
            save(output()/"progress.json", dict(parts=parts, assigned=len(todo), completed=completed, certified=passed))
            print(cli.role, completed, len(todo), "FULL", passed, flush=True)
            if cli.role.startswith("pilot-") and any(not r["certified"] for r in rows):
                reason = "pilot identity or proof failure"
                break
    result = dict(plan=pin(output()/"plan.json"), parts=parts, assigned=len(seeds),
                  completed=completed, certified=passed, stop=reason, wall_s=perf_counter()-clock)
    if recovered:
        result.update(parts=recovered["parts"], repair_parts=parts, repair_completed=completed,
                      repair_assigned=len(todo), completed=recovered["completed"], certified=recovered["certified"]+passed)
    save(output()/"result.json", result)


if __name__ == "__main__":
    main()
