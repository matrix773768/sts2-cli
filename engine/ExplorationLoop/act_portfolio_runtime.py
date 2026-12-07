"""Frozen Act-I policies and native room-based scorer dispatch."""
from collections import Counter
from time import perf_counter,perf_counter_ns

import night_portfolio_runtime as frozen
import pipeline
from pipeline import Native,digest as native_digest,p
from act_portfolio_paths import ASSET, HARD_ROOMS, JB, NIGHT, ORDINARY_ROOMS, OUT, P5B, RAW, REPO, TEACHER_B, TEMP, checked, digest, pin, read, save


def teacher_for(arm,room):
    return TEACHER_B if arm=="B-Hard" and room in HARD_ROOMS else JB


def lock():
    night=read(NIGHT/"teachers.json")
    port=read(P5B/"policy-lock.json")["teacher"]
    assert night==port
    teachers={k:night["policies"][k] for k in (JB,TEACHER_B)}
    for name,t in teachers.items():
        assert t["budget"]=="O96" and t["restorable"] and not t["known_termination"]
        assert t["contract"]["actor"]=="U5313" and not t["contract"]["r_admission"]
        checked(t["weight"])
    outside=read(REPO/"experiments/m1-rep-15-portfolio-5b/source-contract.json")["policy"]
    bxl=read(REPO/"experiments/m1-rep-11d/model-index.json")["frozen_best"]
    assert outside["card_rewards"]==bxl and bxl["step"]==32000
    assert checked(outside["outside"])[0].resolve()==(p.native.OUTSIDE/"capacity.bin").resolve()
    assert checked(outside["outside_metadata"])[0].resolve()==(p.native.OUTSIDE/"capacity.json").resolve()
    assert checked(outside["combat"])[0].resolve()==(p.native.W/"capacity.bin").resolve()
    assert checked(p.native.PINS["frozen_best"])[0].resolve()==checked(bxl)[0].resolve()
    assert outside["combat"]["sha256"]==night["actor"]["sha256"]
    actor_meta=pin(p.native.W/"capacity.json")
    outside_sources={k:outside[k] for k in ("outside","outside_metadata","card_rewards","combat")}
    outside_sources["combat_metadata"]=actor_meta
    b_point=read(TEMP/"value/B/points/16384.json")["deployment"]
    assert b_point["sha256"]==teachers[TEACHER_B]["weight"]["sha256"]
    proof=read(REPO/"experiments/m1-rep-12b-night/final-seal.json")["run_auditor"]
    assert proof["sha256"]=="f3cda4e6d9a3a60e59af6b5173e29b918d7e6c2a6ae6499b27db3a6db2e1cea6"
    checked(proof)
    checked(night["reference"])
    checked(night["physical"])
    collector=read(OUT/"build.json")["binary"]
    checked(collector)
    policy=dict(runtime=night,teachers=teachers,outside=outside_sources,collector=collector,full_proof=proof,
                ordinary=sorted(ORDINARY_ROOMS),hard=sorted(HARD_ROOMS),
                mode="U5313 v0.113.0 Ironclad A10 NoSL, O96, B-XL@32000 rewards and frozen REP-5 other decisions")
    path=OUT/"policy-lock.json"
    if path.exists():
        assert digest(read(path))==digest(policy)
    else:
        save(path,policy)
    return policy


def search_digest(world,menus):
    entries=[]
    scored=iter(menus)
    for a in world["search_log"]:
        info={k:v for k,v in a.items() if k not in ("act1_room","act1_entry","generation_ns")}
        values=None
        if "chosen" in info or "score_only" in info:
            _,n,values=next(scored)
            assert n==info.get("chosen",info.get("score_only"))
        entries.append((info,values))
    assert next(scored,None) is None
    return native_digest(entries)


def native_detail(w,menus):
    scored=iter(menus)
    delayed=[]
    opportunities=streak=longest=0
    by_fight=Counter()
    repeated=Counter()
    for m in w["search_log"]:
        if "chosen" not in m and "score_only" not in m:
            streak=0
            continue
        _,_,values=next(scored)
        if "chosen" not in m:
            streak=0
            continue
        wins=[c["end"]["hp"] for c in m["options"] if c["end"].get("terminal") and c["end"]["hp"]>0]
        act1_entry=m.get("act1_entry",-1)
        if wins:
            opportunities+=1
        if wins and not m["options"][m["chosen"]]["end"].get("terminal"):
            by_fight[act1_entry]+=1
            streak=streak+1 if repeated.get("entry")==act1_entry else 1
            repeated["entry"]=act1_entry
            longest=max(longest,streak)
            delayed.append(dict(step=m["step"],entry=act1_entry,terminal_hp=max(wins),predicted=values[m["chosen"]]))
        else:
            streak=0
    assert next(scored,None) is None
    return dict(opportunities=opportunities,deferrals=delayed,max_consecutive=longest,
                longest_fight=max((len(f["actions"]) for f in w["settled"]),default=0),
                longest_delayed_fight=max(by_fight.values(),default=0),
                invalid=sum(m["stats"].get("invalid",0) for m in w["search_log"]),
                transitions=sum(m["stats"]["steps"] for m in w["search_log"]),queries=len(w["search_log"]),
                deployed=sum("chosen" in m for m in w["search_log"]))


def keep(world):
    keys=("world","status","boss","reached","steps","hash","tape","cards","maps","settled","picks","all_card_picks",
          "end","unsupported","terminal_inventory","act1_rooms")
    return {k:world[k] for k in keys if k in world}


class Session:
    def __init__(self,policy):
        self.policy=policy
        folder=RAW/"native"
        folder.mkdir(parents=True,exist_ok=True)
        pipeline.RAW=p.native.LOG=p.wire.LOG=frozen.RAW=frozen.accepted.RAW=folder
        p.torch.set_num_threads(1)
        self.bank=frozen.Runtime(policy["runtime"])
        self.workers={}
        self.load={}
        self.last=None
        for name in (JB,TEACHER_B):
            t=perf_counter_ns()
            self.bank.scorer(name)
            self.load[name]=perf_counter_ns()-t

    def close(self):
        for v in self.workers.values():
            v.close()
        self.workers.clear()

    def reset(self):
        self.close()

    def play(self,seed,arm,*,external=None,fixed=None,diagnostic=False):
        b=self.policy["collector"] if external is None else external
        if b["sha256"] not in self.workers:
            self.workers[b["sha256"]]=Native(ASSET/b["path"],True)
        wire=self.workers[b["sha256"]]
        out=Counter()
        calls=Counter()
        assigned={}
        current=None
        def score(q):
            nonlocal current
            t=perf_counter_ns()
            tagged=q.get("act1_room","Unknown")
            entry=q.get("act1_entry",-1)
            name=fixed if fixed is not None else teacher_for(arm,tagged)
            old=assigned.setdefault(entry,(tagged,name))
            assert old==(tagged,name)
            scorer=self.bank.policies[name]
            timing=perf_counter_ns()-t
            out["dispatch_ns"]+=timing
            out["scorer_switches"]+=int(self.last is not None and self.last!=name)
            if self.last is not None and self.last!=name:
                out["scorer_switch_ns"]+=timing
            if current!=entry:
                out["scored_fights"]+=1
                current=entry
            self.last=name
            calls[entry]+=1
            if isinstance(scorer,pipeline.Lane):
                scorer.clock=out
                return scorer.score(q)
            return scorer.score(q,out)
        base=seed if isinstance(seed,dict) else p.full(seed,infer=True,extended=True)
        job=dict(base,open=True,search=True,transition_limit=96,extended=True,room_dispatch=external is None)
        t=perf_counter()
        w,menus,_=wire.run(job,score,self.bank.outside,out)
        elapsed=perf_counter()-t
        assert w["world"]==job["seed"] and all(m["stats"]["steps"]<=96 for m in w["search_log"])
        native=native_detail(w,menus)
        dispatch=[]
        if external is None:
            trace={e["step"]:e for e in w["act1_rooms"]}
            assert len(trace)==len(w["act1_rooms"])
            assert set(assigned)<=set(trace)
            for entry,e in trace.items():
                room=e["room"]
                name=fixed if fixed is not None else teacher_for(arm,room)
                if entry in assigned:
                    assert assigned[entry]==(room,name)
                dispatch.append(dict(e,teacher=name,calls=calls[entry],unknown=room not in HARD_ROOMS|ORDINARY_ROOMS))
            for f in w["settled"]:
                e=trace[f["entry_step"]]
                assert (e["floor"],e["enc"],e["room"])==(f["floor"],f["enc"],f["room"])
        if diagnostic:
            return dict(world=keep(w),clock=out,wall=elapsed,native=native,dispatch=dispatch,
                        menu_sha=search_digest(w,menus),job=job)
        return dict(world=keep(w),clock=out,wall=elapsed,native=native,dispatch=dispatch)
