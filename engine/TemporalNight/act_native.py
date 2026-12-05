"""Frozen whole-Act-I execution and independently verified public experience."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from errno import EBADF, EINVAL, EPIPE
from subprocess import TimeoutExpired
import threading
from time import perf_counter, sleep, time

import numpy as np
import torch

from night_paths import OUT, RAW, REPO, historical, read, save, seal, sha
from pipeline import Lane, Native, p
import pipeline

WORLDS = {
    "N4-ordinary": (4236000000, 8192),
    "N5-dev": (4236100000, 512),
    "N5-train": (4236200000, 65536),
    "N6-dev": (4236300000, 256),
    "N6-train": (4236400000, 98304),
}
PILOT_RANGE = (4236700000, 128)
ORDINARY_QUOTA = 16384
REPLAY_SHA = "f3cda4e6d9a3a60e59af6b5173e29b918d7e6c2a6ae6499b27db3a6db2e1cea6"
HISTORICAL_A_SHA = "f57750c11c716aa4f47be6ecc7354ecb539e5a12553f742a94bb2672e538a69f"
COMPACT_SHA = "eafc9c82a926c19950062d09a7b2c652681b807b6db0f18ad167103ca544ca01"
JB_SHA = "04d529d7d4b78f021fae1d56ef5afc089a36ea9701e454edd0ebd4cab49c4d02"


def freeze_worlds():
    assert all(b+n <= c for (b,n),(c,m) in zip(WORLDS.values(), list(WORLDS.values())[1:]))
    assert list(WORLDS.values())[-1][0]+list(WORLDS.values())[-1][1] < 2**32
    # Check the historical split definitions before admitting any new allocation.
    def overlap(start, size):
        return any(start < b+n and b < start+size for b,n in WORLDS.values())

    for name in ("m1-rep-12h-night/protocol.json","m1-rep-12b-night/protocol.json"):
        source = read(REPO/"experiments"/name)
        for start, size in source.get("splits",{}).values():
            assert not overlap(start,size)
    for start, stop in read(REPO/"experiments/m1-rep-10a/contract.json").items():
        if start in ("training_worlds", "development_donors", "development_full", "confirmation_donors", "confirmation_full"):
            assert not overlap(stop[0],stop[1]-stop[0]+1)
    seal(OUT/"run/worlds.json",dict(ranges=WORLDS,purpose="development and natural training only",
         randomized_cards_only=True, no_private_future=True))


def source_pins():
    doc = read(REPO/"experiments/m1-rep-12b-night/final-seal.json")
    arm = doc["configs"]["B"]
    assert arm["binary"]["sha256"] == HISTORICAL_A_SHA and arm["value"]["sha256"] == historical.OLD
    historical.pinned(arm["binary"])
    proof = doc["run_auditor"]
    assert proof["sha256"] == REPLAY_SHA
    historical.pinned(proof)
    outside = read(REPO/"experiments/m1-rep-11d/model-index.json")["frozen_best"]
    historical.pinned(outside)
    jab = read(historical.LEARN/"dev-Hard-J-B-2048-O96.json")["identity"]["weight"]
    assert jab["sha256"] == JB_SHA
    historically = read(REPO/"experiments/m1-rep-12h-night/protocol.json")["assets"]
    for k in ("combat","outside","outside_metadata","card_rewards"):
        historical.pinned(historically[k])
    compact = read(historical.FAST/"build-compact.json")["O64"]
    assert compact["sha256"] == COMPACT_SHA and sha(historical.ASSET/compact["binary"]) == COMPACT_SHA
    return dict(historical=arm, proof=proof, outside_cards=outside, jab=jab, compact=compact, policies=historically)


def card_family(query):
    learning = p.native.learning
    f = learning.Family(query["cards"], query["maps"])
    states = [f.state(s) for s in query["states"]]
    f.finish()
    return f, states


class OutsideCards:
    def __init__(self, model, rng=None, epsilon=0.):
        self.model, self.rng, self.epsilon = model, rng, epsilon
        self.records = []

    def __call__(self, query):
        assert {"cards","maps","states"} <= query.keys()
        family, states = card_family(query)
        score = p.native.learning.probability(self.model, [(family,s) for s in states], "cpu")
        idx = int(np.argmax(score))
        chosen = int(self.rng.integers(len(states))) if self.rng is not None and self.rng.random() < self.epsilon else idx
        if self.rng is not None:
            prop = self.epsilon / len(states) + (1.-self.epsilon if idx == chosen else 0.)
            self.records.append(dict(public=query, choice=chosen, greedy=idx, prop=prop, score=score.tolist()))
        return chosen


def default_job(seed, arm):
    q = dict(p.full(seed, infer=True, extended=True), search=True)
    if arm != "A":
        q.update(open=True, transition_limit=96)
    return q


def close_native(worker):
    """Windows can hold scratch stderr briefly after the native process exits."""
    transient={5,32,267}
    process=worker.proc
    if process is not None:
        try:
            process.stdin.close()
        except OSError as exc:
            if exc.errno not in (EBADF,EINVAL,EPIPE) and getattr(exc,"winerror",None) not in transient:
                raise
        try:
            process.wait(timeout=5)
        except TimeoutExpired:
            process.kill()
            process.wait()
        finally:
            process.stdout.close()
    worker.err.close()
    for pause in (0.,.05,.10,.20,.40,.80,1.60):
        if pause:
            sleep(pause)
        try:
            worker.tmp.cleanup()
            return
        except OSError as exc:
            if getattr(exc,"winerror",None) not in transient:
                raise
    print(f"Exited native worker left locked scratch directory {worker.work.name}",flush=True)


class ActWorkers:
    def __init__(self, arm, assets, model=None, outside_model=None):
        self.arm = arm
        self.assets = assets
        self.model = model
        self.outside_model = outside_model
        self.local = threading.local()
        self.workers = []
        self.folder = RAW/"run/native"
        self.folder.mkdir(parents=True,exist_ok=True)
        pipeline.RAW = p.native.LOG = p.wire.LOG = self.folder
        self.proof_exe = historical.pinned(assets["proof"])

    def _lane(self):
        if hasattr(self.local,"lane"):
            return self.local.lane, getattr(self.local,"native",None)
        lane = Lane("A32" if self.arm == "A" else "O96","original" if self.arm=="A" else "compact")
        if self.arm == "B":
            weights=torch.load(historical.pinned(self.assets["jab"]),map_location="cpu",weights_only=False)["model"]
            lane.sc.model.load_state_dict(weights,strict=True)
        assert sha(lane.exe) == (HISTORICAL_A_SHA if self.arm == "A" else COMPACT_SHA)
        if self.model is not None:
            from night_menu_score import LegacyScorer, TemporalScorer
            model,family=self.model
            self.local.scorer=(LegacyScorer if family=="B" else TemporalScorer)(model)
        self.local.lane = lane
        if self.arm == "A":
            return lane, None
        self.local.native = Native(lane.exe,True)
        self.workers.append(self.local.native)
        return lane,self.local.native

    def play(self, seed, sample=False, epsilon=.15):
        lane, native = self._lane()
        q = default_job(seed,self.arm)
        clock = lane.clock = Counter()
        lane.shapes = Counter()
        lane.tensors, lane.tensor_meta = [], []
        if self.outside_model is None:
            assert not sample
            outer=lane.outer
        else:
            policy_rng = np.random.default_rng([seed, 20261206]) if sample else None
            outer=OutsideCards(self.outside_model,policy_rng,epsilon)
        score = (lambda query: self.local.scorer.score(query,clock)) if self.model is not None else lane.score
        if native is None:
            # Historical exact same original whole-Act collector, default cap.
            native = Native(lane.exe,False)
            try:
                w,_,_=native.run(q,score,outer,clock)
            finally:
                close_native(native)
        else:
            w,_,_=native.run(q,score,outer,clock)
        assert w["world"] == seed and all(m["stats"].get("invalid",0)==0 for m in w["search_log"])
        if self.arm != "A":
            assert all(m["stats"]["steps"]<=96 for m in w["search_log"])
        used = outer.records if isinstance(outer, OutsideCards) else []
        return w, used, dict(clock)

    def verify(self, worlds):
        return p.tape_audit.verify(worlds, self.proof_exe)

    def close(self):
        for worker in self.workers:
            close_native(worker)

    def reset_native(self):
        """Drop a failed lane without treating its remaining assigned starts as failures."""
        worker=getattr(self.local,"native",None)
        if worker is not None:
            close_native(worker)
            self.workers.remove(worker)
            del self.local.native
        if hasattr(self.local,"lane"):
            del self.local.lane


def whole_metrics(w, proof, used):
    fights = w["settled"]
    boss = next((f for f in fights if f["boss"]==1),None)
    return dict(seed=w["world"],status=w["status"],clear=w["status"]=="Boss1Clear",
         reached=proof["boss_hp"] is not None,boss_win=bool(boss and boss["win"]),
         hp=boss["hp"] if boss and boss["win"] else None,boss_entry_hp=proof["boss_hp"],
         loss=proof["loss"],gross_loss=proof["gross_loss"],fights=len(fights),
         potions=sum(proof["drinks"]),last_resources=fights[-1]["after"] if fights else None,
         picked=w["picks"],unsupported=w["unsupported"],outside_decisions=len(used),
         inventory=w.get("terminal_inventory"),last_public=w.get("end"),
         native_verified=True,hash=proof["hash"],transitions=sum(m["stats"]["steps"] for m in w["search_log"]))


def run_shards(workers, seeds, dest, *, lanes, stop, sample=False, project=None, size=8):
    """Existing shards are immutable; preserve denominator and reason per attempted seed."""
    from guard import cpu
    chunks=[seeds[i:i+size] for i in range(0,len(seeds),size)]
    started=perf_counter()
    cpu_start=cpu()

    def one(group):
        ref=dest/f"{group[0]}.json.gz"
        repair=dest/f"{group[0]}.repair.json.gz"
        if repair.exists():
            updated=read(repair)
            assert updated["assigned"]==group
            return repair,updated
        retained={}
        if ref.exists():
            result=read(ref)
            assert result["assigned"]==group
            collateral={"[Errno 22] Invalid argument","[Errno 32] Broken pipe","[WinError 232] The pipe is being closed"}
            pending=[r["seed"] for r in result["rows"] if r.get("cause") in collateral]
            if not pending:
                return ref,result
            retained={r["seed"]:r for r in result["rows"] if r["seed"] not in pending}
        else:
            pending=group
        collected=[]
        for seed in pending:
            tick=perf_counter()
            try:
                w, q, clock=workers.play(seed,sample=sample)
                collected.append((seed,w,q,clock,perf_counter()-tick,None))
            except Exception as error:
                # The shard keeps all attempted starts even when a native route fails.
                collected.append((seed,None,[],{},perf_counter()-tick,str(error)))
                workers.reset_native()
        live=[w for _,w,_,_,_,_ in collected if w is not None]
        proofs = iter(workers.verify(live)) if live else iter(())
        results={}
        for seed,w,q,clock,wall,error in collected:
            if w is None:
                results[seed]=dict(seed=seed,status="EngineeringFailure",cause=error,native_verified=False)
                continue
            proof=next(proofs)
            row=dict(whole_metrics(w,proof,q), clock=clock, wall=wall)
            if project is not None:
                row.update(project(w,q,proof))
            results[seed]=row
        if ref.exists():
            ref=repair
        rows=[retained[seed] if seed in retained else results[seed] for seed in group]
        pack=dict(assigned=group,rows=rows)
        save(ref,pack)
        return ref,pack

    try:
        with ThreadPoolExecutor(lanes) as pool:
            for i in range(0,len(chunks),lanes):
                if time()+45>=stop:
                    break
                yield from pool.map(one,chunks[i:i+lanes])
    finally:
        workers.close()
        print(dest.name, "wall", round(perf_counter()-started,2), "CPU", round(cpu()-cpu_start,2), flush=True)
