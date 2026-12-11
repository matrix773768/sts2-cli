"""Isolated score replay, fixed-action replay, and live greedy Actor. No label registration."""
from collections import Counter
from contextlib import ExitStack
import gzip
import os
import sys
from time import perf_counter_ns, process_time_ns

from common import ASSET, Archive, HERE, TP8, check_disk, frozen_cases, sha, write

sys.path[:0] = [str(HERE.with_name(k)) for k in ("throughput-1.1", "throughput-1", "throughput-3")]
import stability_entry
from bench import ARM, Standard, combined, digest, open_pin, p, query_for, rank_native
from client import Client
from host_pipeline import HostStudy
from monitoring import own_account
from act2_play import without_times
from pathlib import Path

HOME = Path(os.environ["TP_FINAL_HOME"])


class ScoreReplay:
    """One fight of model outputs, with the exact model/shape/mask/consumed-input key."""
    def __init__(self, lab):
        self.lanes = lab.lanes
        self.original = {k: v.sc.model.forward for k,v in lab.lanes.items()}
        self.mode = "live"
        for name, lane in lab.lanes.items():
            lane.sc.model.forward = self.wrap(name)

    def reset(self):
        self.saved = []
        self.pos = 0
        self.hash_ns = self.model_ns = 0

    def wrap(self, name):
        def forward(table, indices, groups):
            start = perf_counter_ns()
            values = table[indices.long()]
            key = (name, tuple(values.shape), groups, sha(values.numpy().tobytes()),
                   sha((indices != 0).numpy().tobytes()))
            self.hash_ns += perf_counter_ns()-start
            if self.mode == "oracle":
                wanted, out = self.saved[self.pos]
                assert wanted == key
                self.pos += 1
                return out
            start = perf_counter_ns()
            out = self.original[name](table, indices, groups)
            self.model_ns += perf_counter_ns()-start
            self.saved.append((key, out.detach().clone()))
            return out
        return forward


def cost(lab, client):
    return [process_time_ns(), own_account(lab.lab.proc._handle)[0] if lab.lab.proc else 0,
            own_account(client.proc._handle)[0] if client.proc else 0]


def run(lab, client, scorer, case, old, mode, native):
    seed, query = case["menu"]["seed"], query_for(case)
    historic = old["proof"]
    assert historic["seed"] == seed and historic["query"] == query
    scorer.mode = mode
    if mode != "oracle":
        scorer.reset()
    else:
        scorer.hash_ns = scorer.model_ns = 0
    def call(job, *args, **kwargs):
        if mode in ("tape", "actor"):
            job = dict(job, search=False)
            if mode == "tape":
                job["force"] = historic["actions"]
        return native(job, *args, **kwargs)
    lab.lab.run = call
    client.receipts.clear()
    begin = perf_counter_ns()
    start = cost(lab, client)
    world, data = lab.collect_battle(seed, query, ARM)
    collected = cost(lab, client)
    # An exhausted live controller is a technical upper-limit event, never a death.
    if not world["settled"]:
        if mode != "actor":
            raise RuntimeError(f"unsettled reference {case['id']} {world['status']}")
        path = HOME / "evidence" / f"{case['id']}-unsettled.json.gz"
        write(path, dict(world=world, data=data, mode=mode))
        return dict(id=case["id"], seed=seed, act=case["act"], tier=case["tier"], mode=mode,
                    unresolved=world["status"], file=path.relative_to(HOME).as_posix(),
                    sha256=sha(path.read_bytes()), bytes=path.stat().st_size)
    proof = combined(lab, client, seed, query, world, data, Counter())
    checked = cost(lab, client)
    assert proof["verified"] and not proof["invalid"]
    rank_native.equal(case["source"], proof["entry"]["source"], rank_native.INVENTORY)
    assert 1+proof["short_verified"] == sum(r["host"]["jobs"] for r in client.receipts)
    if mode in ("live","oracle","post"):
        assert digest(proof) == old["digest"]
    if mode == "oracle":
        assert scorer.pos == len(scorer.saved)
    if mode in ("actor","tape"):
        assert not (proof["queries"] or proof["conditional_B"] or proof["conditional_C"] or scorer.saved)
    if mode == "tape":
        assert proof["actions"] == historic["actions"]
        assert without_times(proof["actual_proof"]) == without_times(historic["actual_proof"])
    if mode in ("actor","tape"):
        proof["arm"] = "diagnostic-" + mode
    # Retain the complete diagnostic object, fingerprint and atomically publish it.
    # This serial writer is intentionally distinct from the historical D lane.
    before_write = cost(lab, client)
    body = p.orjson.dumps(dict(mode=mode, proof=proof, meters=client.receipts, digest=digest(proof)))
    compressed = gzip.compress(body, compresslevel=1, mtime=0)
    target = HOME / "evidence" / f"{case['id']}-{mode}.json.gz"
    tmp = target.with_suffix(".writing")
    with tmp.open("xb") as f:
        f.write(compressed)
    tmp.rename(target)
    fingerprint = sha(compressed)
    end = cost(lab, client)
    return dict(id=case["id"], seed=seed, act=case["act"], tier=case["tier"], mode=mode,
                actions=len(proof["actions"]), win=proof["win"], hp=proof["hp"] if proof["win"] else 0,
                potions=proof["fight"]["potions"], short=proof["short_verified"], roots=len(proof["queries"]),
                collector_ns=end[1]-start[1], verifier_ns=end[2]-start[2], host_ns=end[0]-start[0],
                online_host_ns=collected[0]-start[0], proof_host_ns=checked[0]-collected[0],
                analysis_checks_ns=before_write[0]-checked[0], publish_host_ns=end[0]-before_write[0],
                wall_ns=perf_counter_ns()-begin, hash_wall_ns=scorer.hash_ns, model_wall_ns=scorer.model_ns,
                keys=[k for k,v in scorer.saved] if mode=="live" else [],
                request_bytes=data["host"].get("request_bytes",0), file=target.relative_to(HOME).as_posix(),
                bytes=len(compressed), sha256=fingerprint)


def main(mode):
    arc = Archive()
    panel = arc.get(TP8/"capacity-mixed/panel.json.gz")
    selected = frozen_cases(panel["cases"])
    labels = {r["id"]: r for r in arc.get(TP8/"cap-mix-o96-first/tp8-validated.json.gz")["rows"]}
    if mode == "smoke":
        selected = [next((r,d) for r,d in selected if r["act"] == act and r["tier"] == tier and d)
                    for act,tier in ((1,"N"),(2,"N"),(2,"Boss"))]
    write(HOME / "selection.json", [(r["id"], d) for r,d in selected])
    native = open_pin(arc.get(TP8/"native-q8-final/artifact.json")["binary"])
    # Use exactly the historical S verifier used for the standardized capacity panel.
    artifact = stability_entry.TP1 / "verifier-bound/artifact.json"
    proof_binary = open_pin(stability_entry.read(artifact)["binary"])
    d = open_pin(stability_entry.read(TP8.with_name("throughput-6")/"study.json")["upstream"]["d"])
    os.environ.update(TP3_PROJECTOR=str(d), TP8_ARM="o96", TP8_AUDIT="1", TP71_QUEUE="1",
                      TP6_MODE="actor", TP6_SCORE_ROWS="indexed", TP2_MODE="EK", TP6_SCORE_PROFILE="",
                      TP71_TRACE="", TP6_TRACE="", TP3_QUEUE="1")
    (HOME / "evidence").mkdir()
    with ExitStack() as stack:
        lab = Standard(HOME/"tmp", native, proof_binary)
        stack.callback(lab.close)
        lab.check.close()
        lab.check = client = Client(proof_binary,"tp1-pipe")
        client.compact, client.window, client.profile = True, 8, True
        HostStudy("D",lab)
        original = lab.lab.run
        score = ScoreReplay(lab)
        rows = []
        for index,(case,detailed) in enumerate(selected):
            check_disk()
            row = labels[case["id"]]
            old = arc.get(ASSET/row["file"]["path"])
            # Prime the verifier's ancestor window symmetrically. No timing or
            # outcome from this actual-tape replay enters a policy decision.
            query = query_for(case)
            client.check([p.full(case["menu"]["seed"], task="C", open=True, outer_query=query,
                                 paired_audit=old["proof"]["actions"])])
            modes = ["live","oracle","post"] if detailed else []
            modes += ["actor","tape"] if index%2 else ["tape","actor"]
            for name in modes:
                rows.append(run(lab,client,score,case,old,name,original))
            if (index+1)%30 == 0:
                print(index+1, "entrances finished", flush=True)
    write(HOME/"measurements.json.gz", rows)
    write(HOME/"sources.json.gz", list(arc.checked.values()))


if __name__ == "__main__":
    main(sys.argv[1])
