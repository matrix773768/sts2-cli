"""Natural paired runs with one shared Act II policy and FULL proofs."""
import atexit
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from math import isfinite
import os
import subprocess
from time import perf_counter, time
import traceback

from act2_entry import BASE, OUT, POLICY, REPO, named_run, open_pin, pin, read, save, sha
import op_play
from native22 import Native, Proof, p
from official20 import ARM

from act2_proof import verify

ARMS = {"Legacy-A2": ("Official", "off", "W"), "OV1-A2": ("OV1-Route-W", "route", "W"),
        "Growth-A2": ("Growth-Route-W", "route", "W")}
DOMAINS = {"smoke": (4022700000, 12), "pilot": (4022700100, 128), "confirm": (4022710000, 1024),
           "verification": (4022713000, 512)}
LAB = None


class ModelInputIncompatible(ValueError):
    pass


def checked_scorer(score):
    def checked(query):
        try:
            choice,values=score(query)
            if not all(map(isfinite,values)):
                raise ValueError("non-finite public C output")
            return choice,values
        except (ValueError, KeyError, IndexError, AssertionError) as error:
            raise ModelInputIncompatible(str(error)) from error

    return checked


def status_of(world):
    status = world["status"]
    if status in {"Death", "Boss1Clear", "Boss2Clear"}:
        return status
    if status == "Truncated":
        return "ActionLimit"
    if status == "PolicyNavigationLoop":
        return "NavigationUnresolved"
    if "CrystalSphere" in status or "Unsupported" in status:
        return "UnsupportedMechanism"
    return "NativeUnresolved"


class BoundaryReplay(Native):
    def check(self, jobs):
        if self.proc is None:
            self.proc=subprocess.Popen([self.exe,"stream",REPO/"experiments",self.work],cwd=REPO,
                env=dict(os.environ,REP6B_OUTSIDE=str(p.native.OUTSIDE)),stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,stderr=self.err,creationflags=subprocess.CREATE_NO_WINDOW)
        self.proc.stdin.write(p.orjson.dumps(jobs)+b"\n")
        self.proc.stdin.flush()
        if self.proc.stdout.readline().strip()!=b"FAST1_EPISODE_READY":
            self.err.flush()
            raise RuntimeError((self.work/"stderr").read_text(errors="replace")[-3000:])
        return p.orjson.loads((self.work/"episodes.json").read_bytes())


class Lab(op_play.Lab):
    def __init__(self, output, binary, proof_binary=None):
        op_play.RAW = output
        super().__init__()
        self.legacy = self.bridge
        self.bridge = op_play.Interactive(binary)
        self.boundary_proof = BoundaryReplay(binary, True)
        self.proof_binary=proof_binary
        self.legacy_verifiers=None
        for lane in self.lanes.values():
            lane.score=checked_scorer(lane.score)
        if proof_binary is not None:
            self.legacy_verifiers = self.act_proof,self.proof,self.outer_proof
            self.act_proof = Proof(proof_binary,False)
            self.proof = Proof(proof_binary,False)
            self.outer_proof = Proof(proof_binary,False)
            self.audit.proof=self.proof

    def close(self):
        try:
            try:
                self.legacy.close()
            finally:
                self.boundary_proof.close()
        finally:
            try:
                super().close()
            finally:
                for worker in self.legacy_verifiers or ():
                    worker.close()

    def legacy_actual(self, seed, variant):
        self.bridge, self.legacy = self.legacy, self.bridge
        current = self.act_proof,self.proof,self.outer_proof
        if self.legacy_verifiers is not None:
            self.act_proof,self.proof,self.outer_proof=self.legacy_verifiers
            self.audit.proof=self.proof
        try:
            return super().actual(seed, variant)
        finally:
            self.bridge, self.legacy = self.legacy, self.bridge
            self.act_proof,self.proof,self.outer_proof=current
            self.audit.proof=self.proof

    def produce(self, seed, variant, *, act2=True, chance=True, profile=False):
        label, scope, readout = variant
        job = p.full(seed, infer=True, extended=True, record=True, ov_record=True,
                     ov_epsilon=0, ov_control=scope!="off", act2_run=act2, act2_chance=chance,
                     perf21_search=profile)
        self.bridge.controller = self.controller(label,scope,readout)
        world, result = self.run(job, ARM)
        # A rejected action may have been recorded by the collector before step.
        # Preserve that attempt separately. Only completed actions form the tape.
        end = world["steps"]
        if len(world["tape"]) > end:
            world["attempted_tape"] = world["tape"][end:]
            world["attempted_rows"] = [r for r in world["rows"] if r["step"] >= end]
            world["tape"] = world["tape"][:end]
            world["rows"] = [r for r in world["rows"] if r["step"] < end]
        assert len(world["tape"]) == end
        return world, result

    def cross_act(self, seed, variant, *, chance, match_legacy, profile=False):
        began = perf_counter()
        world, result = self.produce(seed, variant, chance=chance, profile=profile)
        data = dict(seed=seed,world=world,result=result,variant=variant,
                    status=status_of(world),model_requests=list(self.bridge.requests), verified=False)
        try:
            receipt = verify(self, seed, world, result, variant[1], lambda _k, _q: True, act2=True)
            assert not result["invalid"], "online search reported invalid transition"
            data.update(proof=receipt,verified=True,verification="FULL")
            if match_legacy:
                old = self.legacy_actual(seed, variant)
                compare_act1(old, data)
                data["act1_parity"] = True
        except Exception:
            data.update(verified=False, status="ProofFailure", error=traceback.format_exc())
        data["service_s"] = perf_counter() - began
        return data


def without_times(value):
    if isinstance(value, dict):
        return {k: without_times(v) for k,v in value.items()
                if not k.endswith(("_ns", "_s", "_us")) and k not in {"seconds", "timing", "native_profile"}}
    if isinstance(value, list):
        return [without_times(x) for x in value]
    return value


def settled_contents(world, stop):
    cards = world["cards"]
    materialized=[]
    for fight in world["settled"]:
        if fight["entry_step"] >= stop:
            break
        boundaries=[]
        for step,board in fight["cs"]:
            zones={k:[cards[c] if isinstance(c,int) else c for c in board[k]]
                   for k in ("hand","play","discard","exhaust","top","bottom")}
            bag=[[cards[c] if isinstance(c,int) else c,n] for c,n in board["bag"]]
            boundaries.append([step,board | zones | {"bag":bag}])
        materialized.append(fight | {"deck":[cards[c] for c in fight["deck"]],"cs":boundaries})
    return materialized


def compare_act1(baseline, extended):
    old, new = baseline["world"], extended["world"]
    stop = old["steps"]
    assert old["tape"] == new["tape"][:stop], "Act I physical tape"
    assert without_times(old["rows"]) == without_times([r for r in new["rows"] if r["step"] < stop]), "Act I decision rows"
    assert settled_contents(old,stop)==settled_contents(new,stop), "Act I settlement and actual C boundaries"
    for field, key in (("search_log","step"),("ov_fights","step")):
        assert without_times(old[field]) == without_times([r for r in new[field] if r[key] < stop]), field
    for field in ("b_receipts", "c_receipts"):
        clean = lambda rows: [{k:v for k,v in q.items() if k!="samples"} | {
            "samples":[{k:v for k,v in s.items() if k not in {"verified","proof"}} for s in q["samples"]]} for q in rows]
        assert without_times(clean(baseline["result"][field])) == without_times(clean(
            [q for q in extended["result"][field] if q["step"] < stop])), field
    if old["status"] == "Boss1Clear":
        assert new["act2_milestones"]["boss1"]["state"] == old["ov_end"], "Act I Boss settlement state"
    else:
        assert old["status"] == new["status"] and old["ov_end"] == new["ov_end"]


def initialize(output, executable, proof_binary):
    global LAB
    LAB = Lab(output, executable, proof_binary)
    atexit.register(close_lab)


def close_lab():
    LAB.close()


def work(request):
    global LAB
    part, seeds, order, parity, chance, output = request
    rows = []
    counts = Counter()
    for seed in seeds:
        arms = {}
        offset = seed % len(order)
        for arm in order[offset:]+order[:offset]:
            try:
                arms[arm] = LAB.cross_act(seed,ARMS[arm],chance=chance,match_legacy=seed in parity)
            except Exception as error:
                status="ModelInputIncompatible" if isinstance(error,ModelInputIncompatible) else "EngineError"
                arms[arm] = dict(verified=False,status=status,error=traceback.format_exc())
                binary = LAB.boundary_proof.exe
                proof_binary=LAB.proof_binary
                try:
                    LAB.close()
                except OSError:
                    arms[arm]["close_error"]=traceback.format_exc()
                LAB = Lab(output, binary, proof_binary)
            counts[arm+"/"+arms[arm]["status"]] += 1
        rows.append(dict(seed=seed, arms=arms))
    raw = output/"worlds"/f"{part:05d}.json.gz"
    save(raw, rows)
    return dict(part=part, seeds=seeds, counts=dict(counts), raw=pin(raw))


def dispatch(output, stage, native, count="64", workers="8", arm_set="all", chance_set="full", pilot=""):
    count, workers = int(count), int(workers)
    assert 1 <= workers <= 8
    domain = "smoke" if stage=="pilot" and count<=12 else stage
    start, cap = DOMAINS[domain]
    assert 0 < count <= cap and (stage != "confirm" or count in {512, 1024})
    order = list(ARMS) if arm_set=="all" else [arm_set]
    assert all(arm in ARMS for arm in order) and chance_set in {"full","act1"}
    assert stage!="confirm" or arm_set=="all"
    artifact=read(named_run(native)/"artifact.json")
    executable=open_pin(artifact["binary"])
    proof=open_pin(artifact["act2_proof"]["binary"]) if artifact.get("act2_proof") else None
    if stage=="confirm":
        admitted=named_run(pilot)
        pilot_plan=read(admitted/"plan.json")
        pilot_result=read(admitted/"result.json")
        assert pilot_plan["backend"]==artifact["binary"] and pilot_plan["act2_chance"]==chance_set
        assert pilot_result["completed"]==pilot_result["assigned"]>=64 and pilot_result["stop"] is None
        assert all(pilot_result["counts"].get(a+"/Boss2Clear",0)>0 for a in ARMS)
        assert not any(k.endswith(("/EngineError","/ProofFailure","/ModelInputIncompatible")) for k in pilot_result["counts"])
    locked = read(OUT/"source-lock.json")
    growth = read(OUT/"model-sealed.json")["best"]["Growth"]
    model_refs={"OV1-BV":locked["models"]["old_BV"], "OV1-OV":locked["models"]["OV1"],
                "Growth-BV":locked["models"]["PROGRESS"], "Growth-OV":growth["file"]}
    for ref in model_refs.values():
        open_pin(ref)
    seeds=list(range(start,start+count))
    parity = seeds[:min(8,count)] if stage=="pilot" else []
    save(output/"plan.json",dict(base=BASE,role=stage,domain=domain,seeds=seeds,workers=workers,
         arms={arm:ARMS[arm] for arm in order}, policy=sha(POLICY), backend=artifact["binary"],
         actual_verification="FULL", act2_chance=chance_set, models=model_refs, Act1_parity=parity,
         proofs=artifact.get("act2_proof"),compatible_pilot=pilot or None,
         act2_outside="B-XL@32000 + REP-5 with option-resolved Sphere " + artifact.get("sphere","unsupported"),
         terminal="native second boss kill"))
    items=[(i//4,seeds[i:i+4],order,parity,chance_set=="full",output) for i in range(0,count,4)]
    deadline=datetime.fromisoformat(os.environ["FAST1_DEADLINE"]).timestamp()
    began=perf_counter()
    finished=[]
    counts=Counter()
    reason=None
    with ProcessPoolExecutor(max_workers=workers,initializer=initialize,initargs=(output,executable,proof)) as pool:
        for start in range(0,len(items),workers):
            if time() >= deadline-90:
                reason="deadline reserve"
                break
            wave=list(pool.map(work,items[start:start+workers]))
            finished.extend(wave)
            batch=Counter()
            for part in wave:
                batch.update(part["counts"])
            counts.update(batch)
            print(stage,len(finished),len(items),dict(batch),flush=True)
            if sum(n for key,n in batch.items() if key.endswith(("/EngineError","/ProofFailure","/ModelInputIncompatible")))>=2:
                reason="systemic engine or proof failure"
            save(output/"result.json",dict(assigned=count,completed=sum(len(part["seeds"]) for part in finished),
                 counts=dict(counts),parts=finished,wall_s=perf_counter()-began,stop=reason))
            if reason:
                break
    if reason:
        raise RuntimeError(reason)
