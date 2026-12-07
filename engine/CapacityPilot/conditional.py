"""Engineering 8+8 conditional-label cost using the TEMP-2B continuation."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations
from time import perf_counter, time
import sys
import threading

import numpy as np

from capacity_paths import HERE, OUT, RAW, REPO, cutoff, read, receipt, save, sha
from deploy import assets, menu_rank
from model import old_weights
from optimize import stats
from study_paths import pinned

sys.path.append(str(HERE.parent/"SearchAudit"))
from search_study import OUT as SEARCH
from runtime_audit import Runtimes, parity
from estimate import get, sample, verify
from candidates import diversity
from pipeline import digest, p
import pipeline

DRAWS = 8
PER_ROOM = 8
LANES = 4


class OldCRuntimes(Runtimes):
    """Same SEARCH-0 engine and replay, with the verified historical C."""
    def __init__(self, source):
        self.local = threading.local()
        self.workers = []
        self.model, _ = old_weights()
        self.reference = pinned(source["O96"])
        self.research = pinned(read(SEARCH/"build.json")["binary"])
        proof = read(REPO/"experiments/m1-rep-12g/build.json")["executable"]
        self.conditional_proof = pinned(proof)
        self.physical_proof = pinned(source["independent"])
        self.fingerprints = dict(research=receipt(self.research), reference=source["O96"],
                                 conditional_proof=proof, physical_proof=source["independent"],
                                 value=source["old_C"], actor=source["U5313"])


def candidates(menu):
    if "chosen" not in menu or not menu["has_reference"]:
        return []
    opts = menu["options"]
    scores = menu["scores"]
    base = menu["chosen"]
    anchor = opts[base]["end"]
    if anchor.get("terminal"):
        return []
    unique = {digest(anchor)}
    retained = [base]
    rest = []
    for i in menu_rank(scores, [o["end"] for o in opts]):
        end = opts[i]["end"]
        key = digest(end)
        if key not in unique:
            unique.add(key)
            rest.append(i)
    if len(rest) < 3:
        return []
    gap = lambda i: abs(scores[i]-scores[base])
    near = min(rest,key=lambda i:(gap(i),i))
    retained.append(near)
    rest.remove(near)
    def distinct(i):
        end = opts[i]["end"]
        if end.get("terminal"):
            return (0,0,-gap(i),-i)
        _, mechanism, resource = diversity(anchor,end)
        return (-mechanism,-resource,-gap(i),-i)
    retained.append(max(rest,key=distinct))
    rest.remove(retained[-1])
    retained.append(max(rest,key=lambda i:(bool(opts[i]["end"].get("terminal")),*distinct(i))))
    return [dict(id=label, family="D96", path=opts[i]["actions"], endpoint=opts[i]["end"],
                 score=scores[i], index=i) for label,i in zip(("deployed","near","diverse","extra"),retained,strict=True)]


def setup(runtime, root):
    q = dict(root["job"], one_step=True, audit_root_public=True)
    start = perf_counter()
    orig, _, old_clock = runtime.run(q,engine="reference")
    first, _, new_clock = runtime.run(dict(q,audit_capture=True))
    m, = first["search_log"]
    old, = orig["search_log"]
    parity(m,old)
    assert first["hash"] == orig["hash"] and old["stats"]["steps"]<=96
    return first["audit_root_public"], m, dict(wall_s=perf_counter()-start,
        reference=old_clock, diagnostic=new_clock, prefix_restore_us=first["restore_us"])


def materialize(runtime, root, prior):
    start = perf_counter()
    public, menu, setup_time = setup(runtime,root)
    assert digest(public) == prior["root_public"] and candidates(menu) == prior["candidates"]
    rows, proofs, sampling_probe = [], [], []
    route = prior["candidates"][1]
    sample_key = sample(root,"capacity0-perturb-invariance",0)
    first, check = get(runtime,root,route,sample_key,public,witness=True)
    scrambled, _ = get(runtime,root,route,sample_key,public,witness=True,
                      perturb=sample(root,"capacity0-prior-hidden",0))
    keys = ("status","fight","first_research_step","first_research_menu","observe")
    assert all(first.get(k)==scrambled.get(k) for k in keys)
    assert check is not None
    verify(runtime,[first],[check])
    assert first["verified"]
    # Snapshot setup + one native step. The paired-minus-unsampled result is
    # a wall-clock proxy, so retain both raw times and the native restore stamp.
    for i in range(4):
        pair_key = sample(root,"capacity0-setup",i)
        for is_sampled in (bool(i%2), not bool(i%2)):
            job = dict(root["job"], audit_snapshot=0, audit_root_public=True, one_step=True,
                       search=False, paired_sample=pair_key if is_sampled else None)
            world, _, timing = runtime.run(job)
            assert world["audit_root_public"] == public
            sampling_probe.append(dict(i=i, sampled=is_sampled, s=timing["play_s"],
                                       snapshot_restore_us=world["restore_us"]))

    disjoint = set()
    for label in ("capacity0-select", "capacity0-recheck"):
        collected, checks = [], []
        for i in range(DRAWS):
            key = sample(root,label,i)
            assert key not in disjoint
            disjoint.add(key)
            for candidate in prior["candidates"]:
                row, audit = get(runtime,root,candidate,key,public)
                collected.append(dict(row,part=label,draw=i))
                if audit is not None:
                    checks.append(audit)
        proofs.append(verify(runtime,collected,checks))
        rows.extend(collected)
    return dict(id=root["id"], world=root["job"]["seed"], room=root["job"]["room"],
                candidates=prior["candidates"], rows=rows, proofs_s=proofs, prefix=setup_time,
                sample_setup_proxy=sampling_probe, wall_s=perf_counter()-start,
                fairness=dict(verified=first["verified"], same_sample_after_hidden_perturbation=True,
                              route=route["id"], proof=first["proof"]))


def aggregate(roots):
    out, variance, standard, cross, independent_hp = {}, [], [], [], []
    mse = {"absolute":[], "centered":[], "pair_delta":[], "near_correct":[]}
    pair_world = []
    for root in roots:
        if len(root["rows"]) != 2*DRAWS*4 or not all(r["verified"] for r in root["rows"]):
            continue
        value = np.asarray([r["fight"]["hp"] for r in root["rows"]]).reshape(2,DRAWS,4)
        pred = np.asarray([c["score"] for c in root["candidates"]])
        mu = value.mean(1)
        select_best = int(mu[0].argmax())
        recheck_best = float(mu[1,select_best])
        independent_hp.append(dict(deploy=float(mu[1,0]), reference_select_recheck_HP=recheck_best,
                                   reference_improvement=recheck_best-float(mu[1,0])))
        out[root["id"]]=dict(conditional_mean_HP=mu.tolist(), selected=select_best)
        variance.extend(value.var(axis=1,ddof=1).ravel())
        error = pred - mu[1]
        mse["absolute"].extend(error**2)
        mse["centered"].extend((error-error.mean())**2)
        mse["near_correct"].append(float(np.sign(pred[0]-pred[1])==np.sign(mu[1,0]-mu[1,1])))
        for i,j in combinations(range(4),2):
            v = value[:,:,i]-value[:,:,j]
            d1,d2 = v.mean(1)
            dp = pred[i]-pred[j]
            standard.extend((v.std(1,ddof=1) / DRAWS**.5).tolist())
            entry = float((dp-d1)*(dp-d2))
            cross.append(entry)
            pair_world.append(root["world"])
            mse["pair_delta"].append(float((dp-d2)**2))
    if not out:
        return dict(complete_roots=0)
    from predict_value import by_world
    cross = np.asarray(cross)
    ci = by_world(np.asarray(pair_world),dict(estimate=(cross,np.ones(len(cross)),"mean")))
    return dict(complete_roots=len(out), root_points=out, label_var_HP2=stats(variance), pair_se_HP=stats(standard),
                crossfit_pair_square_HP2=ci, negative_cross_products=int((cross<0).sum()),
                absolute_rmse_HP=float(np.mean(mse["absolute"])**.5),
                centered_rmse_HP=float(np.mean(mse["centered"])**.5),
                pair_rmse_HP=float(np.mean(mse["pair_delta"])**.5),
                near_sign_agreement=float(np.mean(mse["near_correct"])),
                mean_recheck={k:float(np.mean([x[k] for x in independent_hp])) for k in independent_hp[0]})


def run():
    source = assets()
    pipeline.RAW = p.native.LOG = p.wire.LOG = RAW
    old = OldCRuntimes(source)
    work, used, census = [], set(), Counter()
    root_pin = SEARCH/"roots.json"
    frozen = read(root_pin)
    begin = perf_counter()
    try:
        for root in frozen["pilot"]+frozen["remainder"]:
            if time() >= cutoff("research_stop"):
                raise TimeoutError("Conditional screening reached allocation stop")
            room, world = root["job"]["room"], root["job"]["seed"]
            if room not in ("Elite","Boss") or world in used or census[room]>=PER_ROOM:
                continue
            public, menu, timing = setup(old,root)
            chosen = candidates(menu)
            if chosen:
                work.append((root,dict(id=root["id"], root_public=digest(public), candidates=chosen,
                                       room=room, world=world, setup=timing, menu_options=menu["options"])))
                used.add(world)
                census[room]+=1
                if len(work)==2*PER_ROOM:
                    break
    finally:
        old.close()
    assert len(work)==2*PER_ROOM, census
    screen = perf_counter()-begin
    plan = RAW/"conditional"/"plan.json.gz"
    save(plan,dict(reference_policy="U5313+historical old C+O96", source=old.fingerprints,
                   source_roots_sha256=sha(root_pin), draws_per_batch=DRAWS, lanes=LANES,
                   roots=[k for _,k in work], screening_s=screen))
    print("conditional frozen roots",dict(census),round(screen,2),flush=True)
    runtime = OldCRuntimes(source)
    start = perf_counter()
    roots, failures = [], []

    def worker(item):
        root, frozen = item
        try:
            out = materialize(runtime,root,frozen)
            raw = RAW/"conditional"/(root["id"].replace(":","-")+".json.gz")
            save(raw,out)
            return out,receipt(raw),None
        except Exception as exc:
            runtime.reset()
            return None,None,dict(id=root["id"],error=repr(exc))

    pins = []
    try:
        with ThreadPoolExecutor(LANES) as pool:
            for root, ref, failure in pool.map(worker,work):
                if failure is None:
                    roots.append(root)
                    pins.append(ref)
                else:
                    failures.append(failure)
    finally:
        runtime.close()
    wall = perf_counter()-start
    actual = [r for root in roots for r in root["rows"]]
    probes = [x for root in roots for x in root["sample_setup_proxy"]]
    complete = sum(r["verified"] for r in actual)
    metrics = aggregate(roots)
    result = dict(plan=receipt(plan), rows=pins, screened=dict(census), failures=failures,
                  slots_planned=2*PER_ROOM*2*DRAWS*4, executed=len(actual), verified=complete,
                  terminal=sum(bool(c["endpoint"].get("terminal"))*2*DRAWS for k in roots for c in k["candidates"]),
                  terminal_slots_reused=0, screening_s=screen, wall_s=wall, lanes=LANES,
                  integrated_131072_hours=(131072/complete)*(screen+wall)/3600 if complete else None,
                  verify_worker_s=sum(sum(r["proofs_s"]) for r in roots),
                  restore_us=stats([r["restore_us"] for r in actual]) if actual else None,
                  rollout_s=stats([r["timing"]["play_s"] for r in actual]) if actual else None,
                  setup_proxy_s={state:stats([r["s"] for r in probes if r["sampled"]==flag])
                                 for flag,state in ((False,"physical"),(True,"sampled"))} if probes else {},
                  metrics=metrics)
    save(OUT/"conditional.json",result)
    print("conditional",complete,"verified",len(failures),"root failures",round(wall,1),"seconds",flush=True)
    if failures:
        raise ValueError(f"Conditional engineering root errors: {failures}")
