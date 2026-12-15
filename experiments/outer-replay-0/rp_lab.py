"""Run an exact physical prefix and a fresh suffix, preserving the independent native proofs."""
from rp_env import *
from rl_natural import Lab, BoundaryReplay, check_search, torch
from act2_proof import actual_tape, conditional_proof
from act2_play import status_of, p
from official20 import ARM
from monitoring import own_account
from time import perf_counter
from collections import Counter


def bind_end(w, boundary, extra):
    assert "failure" not in boundary and "failure" not in extra
    for k, v in boundary.items():
        assert v == extra[k], ("independent boundary", k)
    assert boundary["steps"] == len(w["tape"]) == w["steps"]
    assert boundary["end"] == w["ov_end"] and boundary["milestones"] == w["act2_milestones"]
    assert boundary["death"] == (w["status"]=="Death")
    assert extra["victory"] == (w["status"]=="Victory")
    assert extra["rp_stamps"] == [[r["step"],r["rp_rng"]] for r in w["rows"]]
    won = [f for f in w["settled"] if f["win"] and f["boss"]]
    stages = [f["boss"] for f in won]
    assert stages == [1,2,3,4][:len(stages)]
    m = boundary["milestones"]
    for i in [1,2]:
        mark = m["boss"+str(i)]
        assert (mark is not None) == (i in stages)
        if mark:
            assert mark["step"] == won[i-1]["actions"][-1][0]+1
    if m["act2_open"]:
        assert m["boss1"]["step"] <= m["act2_open"]["step"]
        assert m["act2_open"]["state"]["act"] == 2 and m["act2_open"]["map"]
    if m["act2_ready"]:
        assert m["act2_open"]["step"] <= m["act2_ready"]["step"]
        assert any(a.startswith("Move {") for a in m["act2_ready"]["legal"])
    if m["boss2"]:
        assert m["act2_ready"]["step"] < m["boss2"]["step"] <= w["steps"]
    if extra["victory"]:
        assert stages == [1,2,3,4] and w["ov_end"]["act"] == 3
    return stages


def receipt(request, action, **details):
    assert action in {c["id"] for c in request["decision"]["candidates"]}
    return action, dict(step=request["step"],choice=action,request=sig(request),**details)


def material(w, i):
    r = next(r for r in w["rows"] if r["step"]==i)
    return {k:r[k] for k in ("ov_pre","menu","mask","rp_rng","offers","ov")}


class ReplayLab(Lab):
    def __init__(self, version, root):
        torch.set_num_threads(1)
        root.mkdir(parents=True, exist_ok=False)
        self.binary = open_pin(read(JOB/version/"backend.json")["collector"])
        super().__init__(root,self.binary,open_pin(BACKEND["proof"]))
        self.audit_extra = self.boundary_proof
        self.boundary_proof = BoundaryReplay(open_pin(BACKEND["boundary"]),True)
        self.check = self.outer_proof
        from native22 import Proof
        self.inspector=Proof(open_pin(read(ASSET/"experiment-logs/rep23-rank-1/plan-v1/plan.json")["proof"]),False)
        other=read(JOB/version/"backend.json").get("proof3")
        self.glory_proof=Proof(open_pin(other),False) if other else None
        self.run_opts = {}
        self.retired_cpu=0

    def replace_collector(self):
        import op_play
        proc=self.bridge.proc
        assert proc and proc.poll() is not None
        self.retired_cpu+=own_account(proc._handle)[0]
        self.bridge.close()
        self.bridge=op_play.Interactive(self.binary)

    def close(self):
        try:
            self.audit_extra.close()
            self.inspector.close()
            if self.glory_proof:
                self.glory_proof.close()
        finally:
            super().close()

    def cpu(self):
        ns = time.process_time_ns()+self.retired_cpu
        seen = set()
        for w in (self.bridge,self.act_proof,self.proof,self.outer_proof,self.boundary_proof,self.audit_extra,self.inspector):
            if w.proc is not None and w.proc.pid not in seen:
                seen.add(w.proc.pid)
                ns += own_account(w.proc._handle)[0]
        if self.glory_proof and self.glory_proof.proc:
            ns += own_account(self.glory_proof.proc._handle)[0]
        return ns/1e9

    def controller(self, label, scope, readout):
        return self.choose

    def begin_exchange(self, job, arm, **kw):
        return super().begin_exchange(dict(job,**self.run_opts),arm,**kw)

    def verify_outside(self, seed, w, scope, *, act2=False):
        answers = super().verify_outside(seed,w,scope,act2=False)
        expected = [r for r in w["rows"] if r["ov"]["kind"]!="fixed" and scope!="off"]
        if w["status"]=='Unresolved("CrystalSphereDigMenu")':
            # The native driver refuses before applying this menu. Its attempted
            # action is a request, never an executed transition.
            attempted,=w["attempted_rows"]
            assert attempted["offers"]["event"]=="CrystalSphere"
            assert attempted["step"]==w["steps"] and attempted["ov_pre"]==w["ov_end"]
            assert w["attempted_tape"]==[attempted["action"]]
            if scope!="off" and attempted["ov"]["kind"]!="fixed":
                expected.append(attempted)
        assert len(answers)==len(expected)==len(self.bridge.requests)
        checks = []
        for r in expected:
            step = r["step"]
            a = answers[step]
            assert a["choice"] == r["action"]
            preview = a.get("preview")
            req = dict(step=step,decision=r["ov"],nodes=w["maps"][r["pre"]["map"]],
                public=r["ov_pre"],legal=r["menu"],mask=r["mask"],preview=preview,
                offers={k:r["offers"][k] for k in ("event","options","rest","shop")})
            assert a["request"] == sig(req), ("wire",step)
            if preview is not None:
                assert self.run_opts["rp_oracle"] and r["ov"]["kind"]=="route"
                assert [i for i,_ in preview]==[c["id"] for c in r["ov"]["candidates"]]
                for action, val in preview:
                    checks.append((dict(seed=seed,act2_replay=w["tape"][:step]+[action]),val))
        for i in range(0,len(checks),20):
            part=checks[i:i+20]
            actual=self.audit_extra.check([x[0] for x in part])
            for (_, predicted), observed in zip(part,actual,strict=True):
                assert predicted is not None and predicted==observed["rp_end"], "oracle replay"
        return dict(branches=len(checks), prefix_steps=sum(len(j["act2_replay"]) for j,_ in checks))

    def play(self, seed, choose=None, prefix=None, oracle=False, stock=False):
        check()
        start=perf_counter()
        initial=self.cpu()
        prefix = [] if prefix is None else prefix
        scope="off" if choose is None else "all"
        self.run_opts = dict(rp_three=True,outer_rl=True,rp_oracle=oracle,rp_from=len(prefix))
        if prefix:
            self.run_opts["audit_force"]=prefix
        self.choose=choose
        if stock:
            self.run_opts={}
        try:
            w, result = self.produce(seed,("RP0",scope,"research"), chance=True)
            result.pop("world",None)
            after=self.cpu()
            record=dict(seed=seed,world=w,result=result,model_requests=list(self.bridge.requests),
                        status=w["status"],prefix=len(prefix),run_s=perf_counter()-start)
            assert w["tape"][:len(prefix)]==prefix
            if stock:
                from act2_proof import verify
                proof=verify(self,seed,w,result,scope,lambda *_:True,act2=True)
            else:
                proof=self.prove(seed,w,result,scope)
            assert not result["invalid"]
            record.update(proof=proof,verified=True)
            if w["status"] in ("Death","Victory","Boss2Clear",'Unresolved("CrystalSphereDigMenu")'):
                record["search"] = check_search(record,"o96")
                if not stock:
                    first = {f["entry_step"] for f in w["settled"] if f["entry_step"]>=len(prefix)}
                    assert first.issubset({q["step"] for q in w["search_log"]}), "unsearched fight"
                    assert all(q["step"]>=len(prefix) for q in w["search_log"])
            record.update(cpu_run=after-initial,cpu_proof=self.cpu()-after,total_s=perf_counter()-start)
            return record
        except Exception:
            import traceback
            save(JOB/"failures"/f"{os.getpid()}-{time.time_ns()}.json.gz",
                 dict(seed=seed,error=traceback.format_exc(),options=self.run_opts,
                      requests=self.bridge.requests,world=locals().get("w"),result=locals().get("result")))
            raise
        finally:
            self.run_opts={}

    def prove(self, seed, w, result, scope):
        start=perf_counter()
        audit=actual_tape(self,seed,w)
        if w["status"]=="Victory":
            assert len(audit["entries"])==len(w["settled"])
            assert len(audit["actions"])==sum(len(f["actions"]) for f in w["settled"])
            assert audit["drinks"][0]==sum(f["potions"] for f in w["settled"])
        job=dict(seed=seed,act2_replay=w["tape"])
        boundary,=self.boundary_proof.check([job])
        extra,=self.audit_extra.check([job])
        stages=bind_end(w,boundary,extra)
        oracle=self.verify_outside(seed,w,scope)
        counts, timings=conditional_proof(self,seed,w,result,audit,lambda *_:True)
        return dict(boundary=boundary,extra=extra,actual=audit,oracle=oracle,counts=counts,
                    stages=stages,seconds=perf_counter()-start,**timings)
