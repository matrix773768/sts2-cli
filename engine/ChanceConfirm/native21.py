"""Public-only CHANCE wire, independent native proofs and exact route accounting."""
from collections import Counter
from math import isfinite
from statistics import fmean
from time import perf_counter
import traceback

from paths21 import DOSE, MARGIN, OUT, REPO, configure, open_pin, read
from chance_design import is_b, sample
from chance_runtime import Proof, Runtime
from live_runtime import normalize, proof_job
from pipeline import Lane, Native, digest, p
from protocol2 import make_keys, ordered_candidates, read_quotes

TERMINAL={"Death","BattleVictory","Boss1Clear"}
ACT_TERMINAL={"Death","Boss1Clear"}
HARD={"Elite","Boss"}


def make_root(job, tape):
    return dict(id=f'{job["seed"]}:{len(tape)}',job=dict(job,prefix=tape,audit_root=False))


def first_world_key(seed,step):
    return [sample(dict(id=f"{seed}:{step}"),"actual-intervention",i) for i in range(DOSE)]


def certified_quotes(buffer,picks):
    estimates={}
    for candidate in picks:
        ident=candidate["id"]
        rows=[(r,proof) for r,proof in buffer if r["candidate"]==ident]
        if [r["i"] for r,_ in rows] == list(range(DOSE)) and all(
                proof is not None and r.get("verified") and isfinite(r["quote"]) for r,proof in rows):
            estimates[ident]=fmean(r["quote"] for r,_ in rows)
    return estimates


def actual_fight_proof(q, fight, proof):
    check,=proof.check([dict(q,search=False,open=True,audit_root=False,
                             paired_audit=[a[1] for a in fight["actions"]])])
    assert check["status"]=="verified",check.get("status")
    assert check["actions"]==[a[2] for a in fight["actions"]],"actual binding mismatch"
    assert all(check[k]==fight[k] for k in ("hp","win","entry","potions","after","cs")),"actual settlement mismatch"
    return check


def terminal_events(world):
    """Count consecutive rejected admissible terminal choices within each combat."""
    out=[]
    wqueries=world["search_log"]
    for f in world["settled"]:
        start=f["entry_step"]
        stop=start+len(f["actions"])
        declines=longest=0
        evidence=[]
        for q in wqueries:
            if not start<=q["step"]<stop:
                continue
            selection=q.get("chance_override",q.get("chosen"))
            guard=q.get("ending_recovery")
            played=guard["executed"] if guard else selection
            win=[(i,o["end"]["hp"]) for i,o in enumerate(q["options"])
                 if o["end"].get("terminal") and o["end"]["hp"]>0] if selection is not None else []
            accepted=bool(played is not None and any(i==played for i,_ in win)) or (
                q["step"]==stop-1 and f["win"])
            streak_before=declines
            declines=declines+1 if win and not accepted else 0
            longest=max(longest,declines)
            if win and (declines or guard):
                top=max(h for _,h in win)
                margin=q["scores"][selection]-top if selection is not None else None
                evidence.append(dict(step=q["step"],turn=q["turn"],streak=declines,
                                     before=streak_before,best_win_hp=top,score_premium=margin,
                                     selected=selection,executed=played,guard=guard))
        out.append(dict(entry=start, floor=f["floor"], enc=f["enc"],room=f["room"],
                        longest=longest, delays=sum(bool(t["streak"]) for t in evidence),
                        forced=sum(t["guard"] is not None for t in evidence), events=evidence,
                        actions=len(f["actions"])))
    return out


def summarize(world, arm, seconds, host, b, c):
    logs=world["search_log"]
    fights=world["settled"]
    return dict(arm=arm,status=world["status"],wall_s=seconds,verified=False,
        tape=world["tape"],steps=world["steps"],terminal=terminal_events(world),
        queries=len(logs),c_queries=sum(q["count"]==0 for q in logs),
        c_multilegal=sum(q["count"]==0 and q["legal"]>1 for q in logs),
        c_supported=sum(q["count"]==0 and q["legal"]>1 and q["stats"]["reference_stop"] in
                        ("unknown_draw","mechanism_rng") for q in logs),
        deterministic_coverage=sum("chosen" in q or "chance_override" in q for q in logs),
        actor_fallback=sum(not any(k in q for k in ("chosen","chance_override","first_override")) for q in logs),
        search_steps=sum(q["stats"]["steps"] for q in logs), native_profile=world.get("profile1"),host=host,
        b_roots=sum(is_b(q) for q in logs),b_overrides=sum(x["applied"] for x in b),
        c_overrides=sum(x["applied"] for x in c),b_receipts=b,c_receipts=c,
        settled=len(fights),active_potions=sum(f["potions"] for f in fights),run_end=world["end"],
        reached=world["reached"],boss=world["boss"],
        terminal_inventory=world.get("terminal_inventory"),outside_fallbacks=world["unsupported"],
        invalid=sum(q["stats"].get("invalid",0) for q in logs))


class Session:
    def __init__(self,revision="1"):
        configure()
        build=read(OUT/f"build-r{revision}.json")
        self.exec=open_pin(build["binary"])
        self.proof_exec=open_pin(build["previous"]["parent"]["proof"])
        self.bridge=Native(self.exec,True)
        self.proof=Proof(self.proof_exec,False)
        self.act_proof=Proof(p.AUDIT,False)
        self.lanes={k:Lane("O96","compact") for k in ("JB","B40")}
        route=read(REPO/"experiments/m1-rep-17-capacity-1e/first/act1-route-policy.json")
        jb=p.torch.load(open_pin(route["jb"]),map_location="cpu",weights_only=False)
        hw=p.torch.load(open_pin(route["hard"]),map_location="cpu",weights_only=True)
        assert hw["identity"]["arm"]=="B40" and hw["identity"]["updates"]==98304
        self.lanes["JB"].sc.model.load_state_dict(jb["model"],strict=True)
        self.lanes["B40"].sc.model.load_state_dict(hw["weights"],strict=True)
        self.audit=Runtime()
        self.audit.proof.close()
        self.audit.workers.remove(self.audit.proof)
        self.audit.proof=self.proof

    def close(self):
        self.bridge.close()
        self.proof.close()
        self.act_proof.close()
        self.audit.close()

    def reset(self):
        for worker in (self.bridge,self.proof,self.act_proof):
            try:
                worker.close()
            except OSError:
                pass
        self.bridge=Native(self.exec,True)
        self.proof=Proof(self.proof_exec,False)
        self.act_proof=Proof(p.AUDIT,False)
        self.audit.proof=self.proof

    def run(self,job,arm,*,trace=False,budget=96):
        full=job["task"]=="A"
        expected=job.get("prefix",[])
        offset=len(expected)
        req=dict(job,open=True,search=True,transition_limit=budget,audit_root=False,profile1=True,
                 chance_cached=True,chance_full=full,chance_track=not full,
                 chance_online=arm in {"B","C","once","JBK2","D2","GD2"},
                 chance_hard=arm in {"B2","GB2"},first_live=arm=="C",chance_trace=trace)
        if arm=="once":
            req["first_at"]=0
        if arm in {"GJ","GB0","GB2","GD40","GD2"}:
            req["ending_budget"]=32
        if trace:
            req["detail"]=True
        c_receipts,b_receipts=[],[]
        awaiting=[]
        active_c=None
        states=Counter()
        for lane in self.lanes.values():
            lane.clock=Counter()

        def local_root(step):
            return make_root(job,expected+step)

        def extra(message):
            nonlocal active_c
            if "chance_key_request" in message:
                pos=message["chance_key_request"]
                keys=first_world_key(job["seed"],offset+pos)
                awaiting.append((pos,keys))
                return keys
            if "first_offer" in message:
                assert not full and active_c is None
                offer=message["first_offer"]
                tape=offer["tape"]
                if arm=="once":
                    assert not tape and not c_receipts
                r=local_root(tape)
                picks=ordered_candidates(offer)[:4]
                keys=make_keys(r,"online-C",DOSE)
                active_c=(offer,r,picks,keys)
                return dict(actions=[s["path"][0] for s in picks],keys=keys)
            if "first_quotes" in message:
                tick=perf_counter()
                offer,r,picks,keys=active_c
                active_c=None
                buffer=read_quotes(message,picks,r,keys,self.lanes["JB"],offer["deck"])
                raw_rows=(row for batch in message["first_quotes"] for row in batch["rows"])
                for (q,_),raw in zip(buffer,raw_rows,strict=True):
                    if "rejected_public_fields" in raw:
                        q["rejected_public_fields"]=raw["rejected_public_fields"]
                proof_s=self.audit.verify(buffer)
                certified=certified_quotes(buffer,picks)
                best=max(certified,key=certified.__getitem__) if "F" in certified else "F"
                if best!="F" and certified[best]-certified["F"]<=MARGIN:
                    best="F"
                chosen=next(x["path"][0] for x in picks if x["id"]==best)
                bar=next(x for x in offer["prefixes"] if x.get("reference") and "event" in x)
                c_receipts.append(dict(id=r["id"],step=len(offer["tape"]),actor=offer["actor"],chosen=chosen,
                    applied=chosen!=offer["actor"],estimates=certified,candidates=picks,proof_s=proof_s,
                    failure=sorted(x["id"] for x in picks if x["id"] not in certified),
                    host_s=perf_counter()-tick, mechanism=bar["event"]+"/"+bar["binding"]["kind"],
                    public=digest((offer["board"],offer["masked"],offer["deck"])),samples=[x for x,_ in buffer]))
                return chosen
            return self.lanes["JB"].outer(message)

        def score(message):
            label=message["room"]
            hard_model=arm in {"B0","B2","GB0","GB2"} and label in HARD
            model="B40" if hard_model or arm in {"D40","GD40","D2","GD2"} else "JB"
            lane=self.lanes[model]
            states[model+"-menus"]+=1
            best,values=lane.score(message)
            q=message.get("chance_root")
            if q is None:
                return best,values
            step,keys=awaiting.pop()
            assert step==q["entry_step"]+len(q["tape"])
            samples=message["chance_samples"]
            assert [r["key"] for r in samples]==keys
            rows=[normalize(row,lane,message["deck"],q["actor"]) for row in samples]
            for r,raw in zip(rows,samples,strict=True):
                if "rejected_public_fields" in raw:
                    r["rejected_public_fields"]=raw["rejected_public_fields"]
            quote=fmean(r["quote"] for r in rows) if not any("failure" in r for r in rows) else None
            applied=quote is not None and values[best]-quote>MARGIN
            b_receipts.append(dict(step=step,entry=q["entry_step"],actor=q["actor"],quote=quote,applied=applied,
                                   chosen=best,samples=rows,path=message["c_menu"][best]["actions"],
                                   board=digest((q["board"],q["masked"],message["deck"]))))
            return (best+len(values) if applied else best),values

        start=perf_counter()
        world,answers,_=self.bridge.run(req,score,extra,states)
        seconds=perf_counter()-start
        assert not awaiting and active_c is None
        scored=iter(answers)
        for m in world["search_log"]:
            if "chosen" in m or "score_only" in m:
                menu,_,v=next(scored)
                assert menu==m["options"]
                m["scores"]=v
        assert next(scored,None) is None
        data=summarize(world,arm,seconds,dict(states,C_score={k:dict(v.clock) for k,v in self.lanes.items()}),
                       b_receipts,c_receipts)
        data["c_inline_proof_s"]=sum(r["proof_s"] for r in c_receipts)
        data["b_conditional_samples"]=sum(len(r["samples"]) for r in b_receipts)
        if trace:
            data["recorded_queries"]=world["search_log"]
            data["public_steps"]=world["rows"]
        return world,data

    def verify_b(self,world,job,data):
        full=job["task"]=="A"
        fights=world["settled"]
        by_entry={f["entry_step"]:f for f in fights}
        pending=[]
        for q in data["b_receipts"]:
            f=by_entry.get(q["entry"])
            if f is None:
                continue
            if full:
                template=p.full(job["seed"],task="C",act=1,enc=f["enc"],floor=f["floor"],
                                boss=f["boss"],room=f["room"],pct=0,measure_prefix=True)
                root=make_root(template,world["tape"][:q["step"]])
                tape=world["tape"]
            else:
                tape=[a[1] for a in f["actions"]]
                root=make_root(job,job["prefix"]+tape[:q["step"]])
            if q["applied"]:
                log=next(m for m in world["search_log"] if m["step"]==q["step"])
                guard=log.get("ending_recovery")
                path=log["options"][guard["executed"]]["actions"] if guard else q["path"]
                assert tape[q["step"]:q["step"]+len(path)]==path
            pending.extend((r,proof_job(root,r)) for r in q["samples"])
        elapsed=self.audit.verify(pending)
        data["conditional_proof_s"]=elapsed
        data["b_label_verified"]=sum(bool(r.get("verified")) for r,_ in pending)
        supported=all((r.get("verified") or p_ is None) for r,p_ in pending)
        assert supported,"B conditional proof mismatch"

    def battle(self,job,arm,trace=False,budget=96):
        world,data=self.run(job,arm,trace=trace,budget=budget)
        data["actions"]=world.get("chance_actions",[])
        try:
            self.verify_b(world,job,data)
            if world["status"] not in TERMINAL or len(world["settled"])!=1:
                data["failure"]=world["status"]
                return data
            f,=world["settled"]
            tick=perf_counter()
            proof=actual_fight_proof(job,f,self.proof)
            for r in data["c_receipts"]:
                assert f["actions"][r["step"]][1]==r["chosen"]
            data.update(verified=True,proof=digest(proof),proof_wall_s=perf_counter()-tick,
                        hp=f["hp"],win=f["win"],fight=f,actions=f["actions"])
        except Exception:
            data["failure"]=traceback.format_exc()
            self.reset()
        return data

    def world(self,seed,arm,record_world=False,deferred=False,trace=False):
        job=p.full(seed,infer=True,extended=True)
        world,data=self.run(job,arm,trace=trace)
        if deferred:
            return world,data
        self.verify_world(world,job,data)
        return world,data

    def verify_world(self,world,job,data):
        try:
            self.verify_b(world,job,data)
            compact=p.native.compact(world)
            proof,=p.tape_audit.verify([compact],p.AUDIT,simulator=lambda jobs,_:self.act_proof.check(jobs))
            data.update(verified=True,proof=proof,world=compact)
        except Exception:
            data["failure"]=traceback.format_exc()
            self.reset()
        return data
