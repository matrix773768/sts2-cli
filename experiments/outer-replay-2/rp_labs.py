"""Frozen O96, SF8 and post-hoc chain probes. No action changes in the proof path."""
from cradle import *
from rp_run import *
from rp_lab import bind_end,actual_tape,conditional_proof
from rp_marks import label
from native22 import Proof
from pipeline import selected

STOCK="O96"
FIX="O96-SF8"
BELT="O96-P6"
TAIL="O96-T12"


def prefix_choice(w,cut,otherwise=None):
    def choose(req):
        if req["step"]<cut:
            return receipt(req,w["tape"][req["step"]],reason="ancestor")
        if otherwise:
            return otherwise(req)
        return receipt(req,req["decision"]["base"],reason="reference")
    return choose


def verify_finish(w):
    rows=[]
    for call in w["search_log"]:
        rec=call.get("ending_recovery")
        if rec is None:
            continue
        assert rec["policy"]=="SF8" and not call.get("chance_override") and rec["planned"]==call["chosen"]
        assert rec["quiet"]>=rec["threshold"]>=8 and rec["refusals"]>=4
        opt=call["options"][rec["executed"]]
        assert not call["options"][call["chosen"]]["end"].get("terminal")
        assert opt["end"]["terminal"] and opt["end"]["hp"]==rec["win_hp"]>=rec["cap"]
        assert opt["actions"]==[rec["action"]]==[w["tape"][call["step"]]]
        f=next(f for f in w["settled"] if f["actions"][-1][0]==call["step"])
        assert f["win"] and f["hp"]==rec["win_hp"] and f["actions"][-1][2].startswith("PlayCard")
        rows.append(dict(step=call["step"],enc=f["enc"],action=f["actions"][-1][2],
               old=call["options"][call["chosen"]]["actions"],score=call["scores"][call["chosen"]],details=rec))
    return rows


class Lab2(ReplayLab):
    def __init__(self,path,who=STOCK,chain=False,version=VERSION):
        super().__init__(version,path)
        self.who=who
        self.draw=None
        self.chain=chain
        self.aux=[]
        if chain:
            binary=open_pin(read(JOB/version/"backend.json")["proof3"])
            for key in ("act_proof","proof","boundary_proof","outer_proof"):
                getattr(self,key).close()
                setattr(self,key,Proof(binary,False))
            self.audit.proof=self.proof
            for key in ("act_proof","proof","boundary_proof","audit_extra","outer_proof"):
                worker=getattr(self,key)
                worker.check=self.bound(worker.check)
            for lane in self.lanes.values():
                lane.score=self.resource(lane.score)

    def bound(self,original):
        def verify(jobs):
            if self.draw:
                seed,origin,key=self.draw
                assert all(j["seed"] in (seed,self.actor) for j in jobs)
                return original([dict(j,seed=seed,rp2_draw=[origin,key]) for j in jobs])
            return original(jobs)
        return verify

    def resource(self,score):
        def rank(message):
            idx,raw=score(message)
            info=message.get("rp2_info")
            if not info:
                return idx,raw
            assert not message["score_only"] and not message.get("chance_root")
            ends=[c["end"] for c in message["c_menu"]]
            cost=[]
            for direct,t in zip(info["potion"],ends,strict=True):
                spends=direct or (not t.get("terminal") and len(t["potions"])<info["stock"])
                if self.who==BELT:
                    delta=6*int(spends)
                else:
                    # A public safety proxy. Avoid low-HP deterministic boundaries
                    # while holding Tail, reward immediate won exits. No forced drinks.
                    assert self.who==TAIL
                    low=max(0.,1.-t["hp"]/max(1.,.40*info["cap"]))
                    delta=12*low if info["tail"] and not t.get("terminal") else 0
                cost.append(delta)
            adjusted=[float(v)-p for v,p in zip(raw,cost,strict=True)]
            pick=selected(adjusted,ends)
            self.aux.append(dict(context=info,old=idx,choice=pick,raw=raw,penalty=cost))
            return pick,adjusted
        return rank

    def begin_exchange(self,job,arm,**kw):
        assert self.who in (FIX,STOCK,BELT,TAIL)
        if self.who==FIX:
            job=dict(job,rp2_guard=True)
        if not self.draw:
            return super().begin_exchange(job,arm,**kw)
        return self.exchange(job,arm,**kw)

    def exchange(self,job,arm,**kw):
        seed,origin,key=self.draw
        assert job["seed"]==self.actor and self.chain
        it=super().begin_exchange(job,arm,**kw)
        req,score,extra,clocks=next(it)
        wire=dict(req,seed=seed,rp2_draw=[origin,key],rp2_resource=self.who in (BELT,TAIL))
        response=yield wire,score,extra,clocks
        try:
            it.send(response)
        except StopIteration as done:
            return done.value
        raise AssertionError("unexpected second call")

    def prove(self,seed,w,result,scope):
        if not self.draw:
            return super().prove(seed,w,result,scope)
        before=perf_counter()
        assert seed==self.actor
        original=self.draw[0]
        audit=actual_tape(self,original,w)
        assert len(audit["entries"])==len(w["settled"]) and len(audit["actions"])==sum(len(f["actions"]) for f in w["settled"])
        req=dict(seed=original,act2_replay=w["tape"])
        boundary,=self.boundary_proof.check([req])
        extra,=self.audit_extra.check([req])
        stages=bind_end(w,boundary,extra)
        outside=self.verify_outside(original,w,scope)
        counts,times=conditional_proof(self,seed,w,result,audit,lambda *_:True)
        return dict(boundary=boundary,extra=extra,actual=audit,oracle=outside,counts=counts,
                    stages=stages,seconds=perf_counter()-before,**times)

    def play(self,*args,**kw):
        self.aux=[]
        r=super().play(*args,**kw)
        r["identity"]=self.who
        r["finish_guard"]=verify_finish(r["world"])
        assert self.who==FIX or not r["finish_guard"]
        if self.draw:
            r["draw"]=self.draw
            r["policy_seed"]=self.actor
            r["resource"]=self.aux
            r["seed"]=self.draw[0]
        return r


def trace_state(w):
    return sig([w[k] for k in ("tape","status","ov_end","settled","ov_fights","act2_milestones","rr_entries")])


def old_record(ref):
    d=read(open_pin(ref))
    return d.get("record",d)


def freeze_roots():
    paths=read(ONE/"results/witnesses/paths.json.gz")
    branch=read(ONE/"results/witnesses/branches.json.gz")
    out={}
    for name,w in paths.items():
        tag=w["evidence"]["ref"]["path"].split("/")[-2]
        parent={"first":"last1","second":"c180","third":"deep629","fourth":"c242"}[tag]
        out[tag]=dict(seed=w["evidence"]["seed"],positive=w["evidence"]["ref"],neighbor=branch[parent]["parent"])
    return out
