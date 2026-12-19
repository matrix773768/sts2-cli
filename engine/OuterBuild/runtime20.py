"""Execute native builds, independently replay their battles, and retain every receipt."""
from collections import Counter
from math import isfinite
from statistics import fmean
from time import perf_counter

from paths20 import OUT, RAW, open_pin, read
from official20 import ARM, BattleKernel
from chance_runtime import Proof
from live_runtime import proof_job
from native21 import ACT_TERMINAL, certified_quotes
from native22 import Native, digest, p, pick


def crosscheck_query(launch, requested):
    source, entered = launch["source"], launch["entered"]
    for key in ("deck","instances","relics","native_counters","potions","potion_slots","belt","max","gold",
                "region","act","floor","boss","ascension"):
        assert source[key]==entered[key],key
    want = {"actual":source["hp"],"full":source["max"]}.get(requested["hp"],requested["hp"])
    initial=launch["initial"]["board"]
    if requested.get("tp8_natural") is True:
        assert entered["hp"]==want and launch["entry_hp"]==initial["hp"]>0
    else:
        assert launch["entry_hp"]==entered["hp"]==want
    assert initial and initial["max_hp"]==source["max"] and initial["energy"]>=0
    assert launch["encounter"]==requested["enc"]


class Lab(BattleKernel):
    def __init__(self):
        super().__init__()
        self.lab_exe=open_pin(read(OUT/"native-collector.json")["binary"])
        self.check_exe=open_pin(read(OUT/"native-proof.json")["binary"])
        self.lab=Native(self.lab_exe,True)
        self.check=Proof(self.check_exe,False)

    def close(self):
        try:
            self.lab.close()
        finally:
            try:
                self.check.close()
            finally:
                super().close()

    def inspect(self,seed,tape):
        job=p.full(seed,outer_inspect=tape)
        a,=self.check.check([job])
        b,_,_=self.lab.run(job,self.lanes["JB"].score,self.lanes["JB"].outer,Counter())
        assert a["outer_inspect"]==b["outer_inspect"]
        return a["outer_inspect"]

    def collect_battle(self,seed,query,arm):
        # Task A preserves the exact ordinary C route and key request contract.
        # The isolated entrance stops at its first physical battle settlement.
        job=p.full(seed,infer=True,extended=True,outer_query=query)
        original=self.bridge
        try:
            self.bridge=self.lab
            return self.run(job,arm)
        finally:
            self.bridge=original

    def battle(self,seed,query,arm):
        world,data=self.collect_battle(seed,query,arm)
        return self.prove_battle(seed,query,arm,world,data)

    def prove_battle(self,seed,query,arm,world,data,keep_quote=None):
        """Replay the actual battle and the selected quote groups; default to all groups."""
        begin=perf_counter()
        launch=world["outer_root"]
        crosscheck_query(launch,query)
        tape=world["tape"]
        base=p.full(seed,task="C",open=True,outer_query=query)
        actual,=self.check.check([dict(base,paired_audit=tape)])
        assert actual["outer_root"]==launch
        result=dict(status=world["status"],verified=False,actions=tape,queries=world["search_log"],
                    query=query,seed=seed,arm=arm,entry=launch,after=world["outer_after"],
                    conditional_B=data["b_receipts"],conditional_C=data["c_receipts"],
                    seconds=data["wall_s"],invalid=data["invalid"],longest=max(
                        (x["longest"] for x in data["terminal"]),default=0),
                    actual_proof=actual)
        if not world["settled"]:
            assert actual["status"]=="unresolved",actual["status"]
            result.update(physical_prefix_verified=True,proof_s=perf_counter()-begin)
            return result
        fight,=world["settled"]
        assert actual["status"]=="verified" and actual["outer_after"]==world["outer_after"]
        assert all(actual[k]==fight[k] for k in ("hp","win","entry","potions","after","cs"))
        assert actual["actions"]==[a[2] for a in fight["actions"]]
        assert [a[1] for a in fight["actions"]]==tape and not data["invalid"]
        pending=[]
        selected_C=[]
        for key in ("conditional_B","conditional_C"):
            for quote in result[key]:
                step=quote["step"]
                assert quote["entry"]==0 and quote["room"]==launch["room"]
                if keep_quote is None or keep_quote(key,quote):
                    for row in quote["samples"]:
                        job=proof_job(dict(job=dict(base,outer_battle_prefix=tape[:step])),row)
                        pending.append((row,job))
                    if key=="conditional_C":
                        selected_C.append(quote)
                if key=="conditional_B":
                    values=[r["quote"] for r in quote["samples"] if not r.get("failure")]
                    ref=fmean(values) if len(values)==2 and all(map(isfinite,values)) else None
                    assert quote["quote"]==ref
                    decision=next(m for m in world["search_log"] if m["step"]==step)
                    applied=ref is not None and decision["scores"][quote["chosen"]]-ref>1
                    assert applied==quote["applied"]
                    if applied:
                        assert tape[step:step+len(quote["path"])]==quote["path"]
                else:
                    assert tape[step]==quote["chosen"]
        normal=self.audit.proof
        try:
            self.audit.proof=self.check
            self.audit.verify(pending)
        finally:
            self.audit.proof=normal
        assert all(j is None or r["verified"] for r,j in pending)
        for quote in selected_C:
            quotes=certified_quotes([(r,True if r.get("verified") else None) for r in quote["samples"]],
                                    quote["candidates"])
            assert quotes==quote["estimates"] and pick(quotes,quote["candidates"])==quote["chosen"]
        result.update(verified=keep_quote is None, fight=fight, hp=fight["hp"], win=fight["win"],
                      proof_s=perf_counter()-begin, short_verified=sum(r.get("verified",False) for r,_ in pending))
        return result


def natural(session,seed,fork=None):
    job=p.full(seed,infer=True,extended=True,record=True)
    if fork is not None:
        prefix,action=fork
        # A sparse force request alters only the chosen outside decision.
        # Forcing physical combat prefix indices would also override Actor's
        # search reference at each step, invalidating previously planned C.
        job["force"]=[None]*len(prefix)+[action]
    world,result=session.run(job,ARM)
    session.verify_world(world,job,result)
    assert result["verified"],result.get("failure")
    assert not result["invalid"]
    if fork is not None:
        assert world["tape"][:len(prefix)+1]==prefix+[action], "fork did not restore the source root"
    # Keep native evidence, public offers and all terminal resources in the shard.
    result.pop("world",None)
    return dict(seed=seed,world=world,result=result,status=world["status"],verified=True,
                resolved=world["status"] in ACT_TERMINAL,seconds=result["wall_s"],
                proof_s=result["act_proof_s"]+result["conditional_proof_s"])
