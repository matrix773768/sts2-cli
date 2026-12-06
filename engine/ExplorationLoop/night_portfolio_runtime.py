"""Frozen five-policy O96 scoring with common native deterministic C bindings."""
from collections import Counter
from multiprocessing.util import Finalize
import sys
from time import perf_counter

import pilot_portfolio_run as accepted
from estimate import compare_candidate
from pipeline import Lane, digest as native_digest, p
from shared_paths import PINS
from night_portfolio_paths import ASSET, B, HERE, JB, NAMES, OUT, P2B, RAW, checked, digest, read, save

LIVE=None


def freeze():
    history=read(P2B/"policy-plan.json")
    assert tuple(history["names"])==NAMES
    assert all(a["budget"]=="O96" and a["compatible"] and a["restorable"] and not a["known_termination"]
               for a in history["policies"].values())
    for ref in (history["reference"],history["conditional"],history["proof"],history["actor"],
                *(a["weight"] for a in history["policies"].values()),PINS["greedy"]):
        checked(ref)
    history.update(physical=PINS["greedy"],portfolio2b_sha=digest(read(P2B/"policy-plan.json")))
    dest=OUT/"teachers.json"
    if dest.exists():
        assert read(dest)==history
    else:
        save(dest,history)
    return history


class Runtime(accepted.Session):
    def scorer(self,name):
        """Prepare the same library scorer as the accepted 2A deployment."""
        if name not in self.policies:
            if name in accepted.TEMP:
                directory=str(HERE.with_name("TemporalNight"))
                if directory not in sys.path:
                    sys.path.append(directory)
                from night_menu_score import LegacyScorer, TemporalScorer
                from night_paths import arm_directory
                from value_train import deploy
                arm,step=accepted.TEMP[name]
                receipt=read(arm_directory(arm)/"points"/f"{step:05}.json")
                assert receipt["deployment"]["sha256"]==self.plan["policies"][name]["weight"]["sha256"]
                model,_=deploy(arm,receipt)
                self.policies[name]=TemporalScorer(model) if arm=="N1" else LegacyScorer(model)
            else:
                lane=Lane("O96","compact")
                ref=self.plan["policies"][name]["weight"]
                lane.sc.model.load_state_dict(p.torch.load(ASSET/ref["path"],map_location="cpu",weights_only=False)["model"])
                self.policies[name]=lane
        return self.policies[name]

    def play(self,job,name,engine="conditional"):
        self.scorer(name)
        return super().play(job,name,engine)

    def menu_score(self,name,opts,deck):
        s=self.scorer(name)
        query=dict(c_menu=opts,deck=deck)
        meter=Counter()
        if isinstance(s,Lane):
            s.clock=meter
            return s.score(query)
        return s.score(query,meter)

    def gate(self,plan,selected):
        book=[]
        for item in selected:
            for name in NAMES:
                entry=item["entry"]
                ref,rm,_=self.play(entry["job"],name,"reference")
                trial,tm,_=self.play(entry["job"],name)
                baseline=accepted.fingerprint(ref,rm)
                assert baseline==accepted.fingerprint(trial,tm)
                old=item["policies"][name]
                assert all(baseline[k]==old[k] for k in ("hp","win","entry","potions","tape"))
                assert accepted.historic_score(old,entry)==baseline["score"]
                book.append(dict(id=item["id"],teacher=name,exact=baseline))
        return book

    def natural(self,entry,name=JB):
        job=dict(entry["job"],audit_log=True,audit_root_public=True)
        w,scored,clock=self.play(job,name)
        f=accepted.deployed(w)
        tape=[v[1] for v in f["actions"]]
        replay,=p.sim([dict(entry["job"],open=True,search=False,force=tape)],ASSET/self.plan["physical"]["path"])
        rf,=replay["settled"]
        assert rf==f and replay["hash"]==w["hash"],("independent natural restore",entry["id"],name)
        assert f["enc"]==entry["encounter"] and f["entry"]==entry["hp"] and f["before"]==entry["before"]
        assert [w["cards"][v] for v in f["deck"]]==entry["deck"]
        scores=iter(scored)
        for m in w["search_log"]:
            if "chosen" in m or "score_only" in m:
                options,answer,values=next(scores)
                assert m["options"]==options and m.get("chosen",m.get("score_only"))==answer
                m["scores"]=values
        assert next(scores,None) is None
        return w,f,native_digest(rf),clock

    def conditional(self,root,route,name,key,perturb=None,entry=False):
        if entry:
            job=dict(root["job"],audit_root_public=True,paired_sample=key)
        else:
            job=dict(root["job"],audit_root_public=True,paired_sample=key,audit_force=route["path"],measure_prefix=True)
        if perturb is not None:
            job["paired_scramble_first"]=perturb
        try:
            w,menus,timing=self.play(job,name)
        except (OSError,RuntimeError) as e:
            self.reset()
            return dict(status="native_error",error=str(e),verified=False,hp=None),None
        assert w["audit_root_public"]==root["public"],("conditional public root",root["id"],name)
        row=dict(status=w["status"],hp=None,verified=False,steps=w["steps"],timing=timing,
                 restore_us=w["restore_us"],scores=native_digest([(a,s) for _,a,s in menus]))
        delays=[]
        streak=0
        max_streak=0
        chance=0
        for m,(_,c,v) in zip((m for m in w["search_log"] if "chosen" in m or "score_only" in m),menus,strict=True):
            wins=[o["end"]["hp"] for o in m["options"] if o["end"].get("terminal") and o["end"]["hp"]>0]
            if "chosen" not in m or not wins:
                streak=0
                continue
            chance+=1
            if m["options"][c]["end"].get("terminal"):
                streak=0
            else:
                streak+=1
                max_streak=max(max_streak,streak)
                delays.append([m["step"],max(wins),v[c]])
        row.update(opportunities=chance,deferrals=delays,max_streak=max_streak,
                   transitions=sum(m["stats"]["steps"] for m in w["search_log"]))
        if w["status"] not in accepted.SETTLED:
            row["failure_detail"]=dict(tape=w["tape"],last_menus=w["search_log"][-3:])
            return row,None
        f=accepted.deployed(w)
        if not entry:
            compare_candidate(route,f,w["search_log"])
            if not route["endpoint"].get("terminal") and len(f["actions"])>len(route["path"]):
                assert all(m["step"]>=len(route["path"]) for m in w["search_log"])
        assert f["win"] or f["hp"]==0
        row["fight"]=f
        check=dict(root["job"],open=True,search=False,force=[],paired_sample=key,paired_audit=[v[1] for v in f["actions"]])
        return row,check

    def prove(self,rows,checks):
        t=perf_counter()
        physical=self.proof
        try:
            proofs=p.sim(checks,physical) if checks else []
        except (OSError,RuntimeError):
            proofs=[]
            for q in checks:
                try:
                    one,=p.sim([q],physical)
                except (OSError,RuntimeError) as e:
                    one=dict(status="native_proof_error",error=str(e))
                proofs.append(one)
        for row,proof in zip((r for r in rows if "fight" in r),proofs,strict=True):
            f=row["fight"]
            row["proof"]=proof
            row["verified"]=accepted.native_proof_matches(proof,f)
            if row["verified"]:
                row.update(hp=f["hp"],win=f["win"],potions=f["potions"])
        return perf_counter()-t


def start():
    global LIVE
    accepted.RAW=RAW
    LIVE=Runtime(read(OUT/"teachers.json"))
    Finalize(None,LIVE.close,exitpriority=20)
