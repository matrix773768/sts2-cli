"""Whole-run side route. Search stays in Act I; later combat uses frozen U5313."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter, sleep, time

import torch

from act_native import ActWorkers, default_job, p, source_pins
from act_train import seeds
from night_paths import OUT, RAW, cutoff, historical, read, save, seal, sha
from pipeline import Lane, Native

DEV=OUT/"run/N6"
DATA=RAW/"run/N6"


def build_pins():
    return {a:read(DEV/"build"/(a+".json"))["binary"] for a in ("A","O96","proof")}


def fingerprint(tape):
    x=0
    for physical in tape:
        x=(((x<<7)|(x>>57)) & ((1<<64)-1)) ^ physical
    return x


def tape_parts(world):
    tape=world["tape"]
    executed=world["steps"]
    if len(tape)==executed:
        return tape,None
    if len(tape)==executed+1 and world["status"].startswith('Unresolved('):
        # The old collector appends before Driver.step. The last attempted
        # action carries the observed blocker and has not changed the frame.
        return tape[:executed],tape[executed]
    raise ValueError((world["world"],world["status"],executed,len(tape)))


class FullWorkers(ActWorkers):
    def __init__(self, backend, assets, builds, battle_model, outside_factory):
        super().__init__(backend,assets,battle_model)
        self.builds=builds
        self.outside_factory=outside_factory
        self.proof_exe=historical.pinned(builds["proof"])

    def _lane(self):
        if hasattr(self.local,"lane"):
            return self.local.lane,self.local.native
        lane=Lane("A32" if self.arm=="A" else "O96","compact")
        if self.arm=="B":
            pin=self.assets["jab"]
            state=torch.load(historical.pinned(pin),map_location="cpu",weights_only=False)
            lane.sc.model.load_state_dict(state["model"],strict=True)
        self.local.lane=lane
        self.local.native=Native(historical.pinned(self.builds["A" if self.arm=="A" else "O96"]),True)
        self.workers.append(self.local.native)
        if self.model:
            from night_menu_score import LegacyScorer, TemporalScorer
            model,family=self.model
            self.local.scorer=(LegacyScorer if family=="B" else TemporalScorer)(model)
        return lane,self.local.native

    def play(self, job, sample=False, stay_in_act_one=False, no_search=False, incumbent_only=False):
        seed=job["seed"]
        q=default_job(seed,self.arm)
        q.update(full_run=not stay_in_act_one, infer=not incumbent_only,
                 full_outside=not stay_in_act_one, search=not no_search, local=True,
                 record_roots=not stay_in_act_one and "prefix" not in job, reward_version="rep9b-linear-v1")
        q.update(job)
        lane,native=self._lane()
        lane.clock=clock=Counter()
        lane.shapes=Counter()
        lane.tensors,lane.tensor_meta=[],[]
        actor=self.outside_factory(seed,job,sample) if self.outside_factory else lane.outer
        score=(lambda menu:self.local.scorer.score(menu,clock)) if self.model else lane.score
        world,_,_=native.run(q,score,actor,clock)
        assert world["world"]==seed
        assert all(m["stats"].get("invalid",0)==0 and m["stats"]["steps"]<=(32 if self.arm=="A" else 96)
                   for m in world["search_log"])
        assert not world.get("full",{}).get("interventions")
        return world,getattr(actor,"records",[]),dict(clock)

    def proof(self, cases):
        queries=[dict(seed=q["seed"],full_run=True,native_tape=q.get("prefix",[])+tape_parts(w)[0]) for q,w in cases]
        checks=p.sim(queries,self.proof_exe)
        for (q,w), j, a in zip(cases,queries,checks,strict=True):
            suffix,unused=tape_parts(w)
            n=len(q.get("prefix",[]))
            assert a["world"]==w["world"] and fingerprint(suffix)==w["hash"] and fingerprint(j["native_tape"])==a["hash"]
            assert a["settlements"][sum(row[0]<n for row in a["settlements"]):]==[
                   [f["actions"][-1][0]+n,f["hp"]] for f in w["settled"]]
            native=a["full"]
            live=w["full"]
            assert all(native[k]==live[k] for k in ("act","floor","hp"))
            assert native["inventory"]==w["terminal_inventory"]
            assert w["status"]==a["status"] or a["status"]=="Open" and w["status"] not in ("Victory","Death")
            if unused is not None:
                assert a["status"]=="Open"
                a["attempted_unresolved"]=dict(physical=unused,reason=w["status"],executed=len(j["native_tape"]))
            preceding=[j for j in a["entries"] if j[0]<n and j[4]>0]
            assert native["bosses"][len(preceding):]==live["bosses"]
            if not n:
                assert native["passed"]==live["passed"] and native["act_transitions"]==live["act_transitions"]
                assert abs(native["reward"]-live["reward"])<2e-5
            else:
                assert abs(native["reward"]-native["rewards_before"][n]-live["reward"])<2e-5
            expected=[[f["entry_step"]+n,f["floor"],f["enc"],f["room"],f["boss"],f["entry"]]
                       for f in w["settled"]]
            assert [a for a in a["entries"] if a[0]>=n][:len(expected)]==expected
        return checks


class Incumbent:
    """Use the Act-I B-XL picker and its native REP-5 predecessor in later Acts."""
    def __init__(self, model):
        self.model=model

    def __call__(self,q):
        act=q.get("full_act",1)
        if act!=1:
            return int(q["full_base"])
        from act_native import OutsideCards
        return OutsideCards(self.model)(q)


def historical_terminal(executable):
    old=historical.REPO/"experiments/m1-rep-10a/first-clear.json.gz"
    witness=read(old)
    assert witness["source"]=="training-donor" and not witness["independent"]["interventions"]
    tape=witness["independent"]["tape"]
    p.native.LOG=p.wire.LOG=DATA
    DATA.mkdir(parents=True,exist_ok=True)
    checked,=p.sim([dict(seed=witness["independent"]["seed"],native_tape=tape,full_run=True)],executable)
    assert checked["status"]=="Victory" and checked["full"]["passed"]==[1,2,3,4]
    assert checked["full"]["hp"]==22 and len(tape)==623
    return dict(asset=sha(old),role="historical mechanical replay, excluded from all samples",
                seed=checked["world"],steps=len(tape),hash=checked["hash"],passed=checked["full"]["passed"],
                resource_handoffs=checked["full"]["act_transitions"])


def pilot(lanes):
    beginning=perf_counter()
    assets=source_pins()
    builds=build_pins()
    tested=[]
    sample=seeds("run-pilot",offset=32,n=12)
    acts={a:[] for a in ("A","B")}
    try:
        for arm in acts:
            fixed=ActWorkers(arm,assets)
            house=FullWorkers(arm,assets,builds,None,None)
            try:
                for seed in sample:
                    w,_,_=fixed.play(seed)
                    v,_,_=house.play(dict(seed=seed),stay_in_act_one=True)
                    assert (w["status"],w["tape"],w["settled"])==(v["status"],v["tape"],v["settled"])
                    acts[arm].append(seed)
            finally:
                fixed.close();house.close()
        challenger=FullWorkers("B",assets,builds,None,None)
        try:
            # The incumbent delegates later legal card menus to the native baseline.
            model=p.native.model_from(historical.pinned(assets["outside_cards"]),"cpu")
            challenger.outside_factory=lambda *_:Incumbent(model)
            natural=[dict(seed=i) for i in sample]
            with ThreadPoolExecutor(lanes) as pool:
                runs=list(pool.map(challenger.play,natural))
            proofs=challenger.proof(list(zip(natural,[w for w,_,_ in runs],strict=True)))
            advanced=[]
            for q,(w,_,_),a in zip(natural,runs,proofs,strict=True):
                full=w["full"]
                tested.append(dict(seed=q["seed"],status=w["status"],steps=w["steps"],act=full["act"],
                                   floor=full["floor"],bosses=full["bosses"],passed=full["passed"],
                                   hash=a["hash"],act_transitions=full["act_transitions"]))
                for entry in full["entries"]:
                    if entry["act"]>=2:
                        advanced.append(dict(seed=q["seed"],prefix=w["tape"][:entry["pos"]],
                                             **{k:entry[k] for k in ("act","floor","enc","room","boss")}))
                        break
            assert advanced,"No natural Act-II bridge on blind pilot"
            q=advanced[0]
            suffix,_,_=challenger.play(q)
            verified=challenger.proof([(q,suffix)])[0]
            corresponding=next(w for w,_,_ in runs if w["world"]==q["seed"])
            assert q["prefix"]+suffix["tape"]==corresponding["tape"]
            archived_terminal=historical_terminal(challenger.proof_exe)
        finally:
            challenger.close()
    except BaseException as exc:
        save(DEV/"bridge-failure.json",dict(error=str(exc),checks=tested,seconds=perf_counter()-beginning))
        raise
    seal(DEV/"bridge.json",dict(pins=builds,act1_exact=acts,checked=tested,late_prefix_verified=True,
                              full_tape_prefix_hash=verified["hash"],seconds=perf_counter()-beginning,
                              historical_terminal=archived_terminal,
                              later_battle="native U5313 greedy; O96 disabled outside Act I",
                              later_outside="native REP-5 incumbent, eligible card rewards only can be learned"))
    print("Full bridge: Act I identical, native full proofs",len(tested),"Act 2+",
          sum(t["act"]>=2 for t in tested),flush=True)


def ready():
    while time()+60<cutoff("value_safe"):
        if all((DEV/"build"/(a+".json")).exists() for a in ("A","O96","proof")):
            return True
        sleep(6)
    return False


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("--lanes",type=int,default=4)
    cli.add_argument("--witness",action="store_true")
    args=cli.parse_args()
    torch.set_num_threads(1)
    if args.witness:
        result=historical_terminal(historical.pinned(build_pins()["proof"]))
        seal(DEV/"historical-terminal.json",result)
        print("Four-boss historical physical replay",result["steps"],flush=True)
    elif ready():
        pilot(args.lanes)
