"""FULL two-act native continuations with exact physical and public prefix checks."""
from collections import Counter
import gzip
from hashlib import sha256
from multiprocessing.util import Finalize
import os
from time import perf_counter
from traceback import format_exc

import orjson
from orl_job import BACKEND, JOB, open_pin, pin, read, save
from rl_natural import Lab, BoundaryReplay, check_search, request_for, torch
from choice import decide, digest, eligible, public_request
from rl_metrics import compact
from rl_ledger import ledger

LIVE = None
SPEC = None
POLICY = None


class ForkLab(Lab):
    def begin_exchange(self,job,arm,**kwargs):
        return super().begin_exchange(dict(job,outer_rl=True),arm,**kwargs)

    def controller(self,label,scope,readout):
        return lambda req: decide(req,POLICY,self.intervention)

    def verify_outside(self,seed,world,scope,*,act2=False):
        responses = super().verify_outside(seed,world,scope,act2=False)
        expected = {r["step"]:r for r in world["rows"] if scope!="off" and r["ov"]["kind"]!="fixed"}
        assert responses.keys()==expected.keys()
        for t,row in expected.items():
            choice,receipt = decide(request_for(world,row),POLICY,self.intervention)
            assert responses[t]==receipt and row["action"]==choice
        return responses


def close():
    global LIVE
    if LIVE:
        LIVE.close()
        LIVE = None


def initialize(spec):
    global SPEC,POLICY
    SPEC = spec
    POLICY = read(open_pin(spec["model"])) if spec["model"] else {}
    torch.set_num_threads(1)
    Finalize(None,close,exitpriority=100)


def lab():
    global LIVE
    if LIVE is None:
        dest = JOB/"runtime"/SPEC["name"]/str(os.getpid())
        dest.mkdir(parents=True,exist_ok=True)
        binary = "legacy" if SPEC["mode"]=="legacy" else "collector"
        LIVE = ForkLab(dest,open_pin(BACKEND[binary]),open_pin(BACKEND["proof"]))
        LIVE.boundary_proof.close()
        LIVE.boundary_proof = BoundaryReplay(open_pin(BACKEND["boundary"]),True)
    return LIVE


def random_order(seed,tag):
    return int.from_bytes(sha256(f"orl1/domain/{seed}/{tag}".encode()).digest()[:8],"big")


def roots(seed,world):
    # A threshold chosen before the world starts. Never sample by trajectory length.
    chosen = set()
    for row in world["rows"]:
        kind = row["ov"]["kind"]
        if kind not in SPEC["roots"]:
            continue
        s = row["ov_pre"]
        key = (kind,s["act"])
        if key in chosen:
            continue
        local = (s["pos"] or [0,0])[1]
        threshold = random_order(seed,f"start/{key}")%SPEC["depth"]
        req = public_request(request_for(world,row))
        if local<threshold or not eligible(req):
            continue
        chosen.add(key)
        alternatives = [o["id"] for o in row["ov"]["candidates"] if o["id"]!=row["action"]]
        alternatives.sort(key=lambda i:random_order(seed,f"pick/{key}/{i}"))
        for action in alternatives[:SPEC["width"]]:
            yield dict(step=row["step"],root=digest(req),action=action,original=row["action"],
                       kind=kind,act=s["act"],threshold=threshold,alternatives=len(alternatives))


def pack_proofs(record):
    # Save every conditional action tape and key. Full online traces are fingerprinted.
    result = record["result"]
    tapes = {}
    rejected = []
    for k in ("b_receipts","c_receipts"):
        tapes[k] = []
        for q in result[k]:
            accepted = []
            for sample in q["samples"]:
                if sample.get("failure"):
                    assert not sample["verified"]
                    rejected.append([k,q["step"],sample])
                else:
                    assert sample["verified"]
                    accepted.append([sample["key"],sample["actions"]])
            tapes[k].append([q["step"],q["chosen"],accepted])
        verified = sum(len(t[2]) for t in tapes[k])
        assert verified==record["proof"]["counts"].get(k[0]+"_passed",0)
    return dict(tapes=tapes,counts=record["proof"]["counts"],rejected=rejected,
        digest=sha256(orjson.dumps([record["world"]["search_log"],result["b_receipts"],result["c_receipts"]])).hexdigest())


def play(seed,intervention=None):
    engine = lab()
    engine.intervention = intervention
    scope = "off" if SPEC["mode"]=="legacy" else "all"
    record = engine.cross_act(seed,("ORL1",scope,"research"),chance=True,match_legacy=False)
    record["result"].pop("world",None)
    if not record["verified"]:
        save(JOB/"failures"/SPEC["name"]/f"{seed}-{os.getpid()}.json.gz",record)
        raise RuntimeError(record.get("error",record["status"]))
    world = record["world"]
    resolved = record["status"] in ("Death","Boss2Clear")
    if resolved:
        record["search_proof"] = check_search(record,"o96")
        record["reward"] = ledger(world,[])
    if intervention:
        step = intervention["step"]
        row, = [r for r in world["rows"] if r["step"]==step]
        assert digest(public_request(request_for(world,row)))==intervention["root"]
        assert row["action"]==intervention["action"]!=intervention["original"]
    summary = compact(seed,record)
    summary.update(full=True,proof_s=sum(v for k,v in record["proof"].items() if k.endswith("_s")),
        metrics_search=record.get("search_proof"),intervention=intervention,
        tape=world["tape"],verified=pack_proofs(record),decisions=record["model_requests"],
        ending=[world["ov_end"][k] for k in ("act","floor","hp")])
    if SPEC["mode"]=="pilot" or not resolved:
        summary["witness"] = record
    return summary,world


def checked_play(seed,intervention=None):
    # The stock collector can abort on a planned-vs-realized C mismatch.
    # Reproduce that exact failure once in a fresh process. Never infer a result.
    traces = []
    for attempt in range(2):
        try:
            result = play(seed,intervention)
        except RuntimeError:
            bridge = lab().bridge
            bridge.err.flush()
            stderr = (bridge.work/"stderr").read_text(errors="replace")
            if "collect.rs:1006:21:" not in stderr or "left == right" not in stderr:
                raise
            traces.append(dict(stderr=stderr,requests=bridge.requests))
            close()
            continue
        if traces:
            raise AssertionError("Nonreproducible native mismatch")
        return result
    assert traces[0]["stderr"].split("  left:",1)[1]==traces[1]["stderr"].split("  left:",1)[1]
    path = JOB/"quarantine"/SPEC["name"]/f"{seed}.json.gz"
    save(path,dict(seed=seed,spec=SPEC,intervention=intervention,traces=traces))
    return dict(seed=seed,status="NativeCMismatch",resolved=False,full=False,proof_s=0.,
                intervention=intervention,metrics={"clear2":0},decisions=[],quarantine=pin(path)),None


def family(seed):
    folder = JOB/"panels"/SPEC["name"]
    target = folder/f"{seed}.json.gz"
    receipt = folder/f"{seed}.receipt.json"
    if receipt.exists():
        row = read(receipt)
        assert row["spec"]==SPEC and open_pin(row["file"])==target
        return row
    tick = perf_counter()
    try:
        anchor,world = checked_play(seed)
        records = [anchor]
        by_step = {r["step"]:r for r in world["rows"]} if world else {}
        inputs = {}
        if anchor["resolved"]:
            for fork in roots(seed,world):
                t = fork["step"]
                root = by_step[t]
                alt,branch = checked_play(seed,fork)
                if branch is None:
                    records.append(alt)
                    break
                assert branch["tape"][:t]==world["tape"][:t] and branch["tape"][t]!=world["tape"][t]
                assert next(r for r in branch["rows"] if r["step"]==t)["ov_pre"]==root["ov_pre"]
                inputs[str(t)] = public_request(request_for(world,root))
                records.append(alt)
        package = dict(spec=SPEC,seed=seed,worlds=records,inputs=inputs)
        temp = target.with_suffix(".partial")
        temp.write_bytes(gzip.compress(orjson.dumps(package),compresslevel=2,mtime=0))
        temp.replace(target)
        row = dict(seed=seed,spec=SPEC,file=pin(target),wall_s=perf_counter()-tick,
            full=sum(r["full"] for r in records),effective=sum(r["resolved"] for r in records),
            proof_s=sum(r["proof_s"] for r in records),status=[r["status"] for r in records],
            roots=[r["intervention"] for r in records[1:]])
        save(receipt,row)
        return row
    except Exception:
        save(JOB/"failures"/SPEC["name"]/f"{seed}-{os.getpid()}.json",dict(error=format_exc(),spec=SPEC,seed=seed))
        raise
