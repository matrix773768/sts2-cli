"""Replay a common physical prefix across searchers and decompose candidate, score and deployment gaps."""
from crossed import *
from gate import source
from collections import defaultdict
from statistics_value import clustered

ARMS=("A","B","K","C","S","D")
FOCUS=("C","S","D")

def read_battles(arm):
    folder=RAW/"independent-battle"/arm
    data={}
    for path in folder.glob("*.json.gz"):
        shard=p.load(path);assert shard["native_verified"]
        for r in shard["rows"]:data[(r["world"],r["entry_step"])]=r
    return data

def restored(row):
    return p.full(row["world"],task="C",pct=0,act=1,floor=row["floor"],room=row["room"],enc=row["enc"],boss=int(row["room"]=="Boss"),
       prefix=row["source"],measure_prefix=True)

def cases(targeted=False):
    baseline=read_battles("A");other={k:read_battles(k) for k in FOCUS};picked={};bad=[]
    for arm in FOCUS:
        rank=sorted(baseline,key=lambda k:(other[arm][k]["win"],other[arm][k]["hp"]-baseline[k]["hp"],k))
        for room in ("Monster","Elite","Boss"):
            r=next((key for key in rank if baseline[key]["win"] and baseline[key]["room"]==room and key not in picked),None)
            if r:
                picked[r]=arm;bad.append((r,arm,baseline[r],other[arm][r]))
        for key in rank:
            if len([k for k,v in picked.items() if v==arm])>=6:break
            if key not in picked and baseline[key]["win"]:
                picked[key]=arm;bad.append((key,arm,baseline[key],other[arm][key]))
    natural=source("dev",16)
    # Equally spaced natural roots, untouched by the capability comparisons.
    chosen=natural[::max(1,len(natural)//28)][:28]
    out=[]
    for q,f in chosen:
        for offset in (0,min(5,len(f["actions"])-1)):
            out.append((dict(q,prefix=q["prefix"]+[i[1] for i in f["actions"][:offset]],one_step=True,detail=True),"uniform_development"))
    for key,arm,ref,challenger in bad:
        x=ref["actions"];y=challenger["actions"]
        offset=next((i for i,(a,b) in enumerate(zip(x,y)) if a!=b),0)
        original=restored(ref)
        out.append((dict(original,prefix=original["prefix"]+x[:offset],one_step=True,detail=True),"observed_failure_"+arm))
    if targeted:
        out=[]
        for left,right in [("C","S"),("C","D"),("S","D")]:
            comparisons=[]
            for key in sorted(other[left]):
                a,b=other[left][key],other[right][key]
                offset=next((i for i,(u,v) in enumerate(zip(a["actions"],b["actions"])) if u!=v),None)
                if offset is not None:comparisons.append((a,b,offset))
            # Select by source order and physical divergence, before reading
            # either contender's outcome at the changed decision.
            step=max(1,len(comparisons)//28)
            for a,b,offset in comparisons[::step][:28]:
                original=restored(a)
                out.append((dict(original,prefix=original["prefix"]+a["actions"][:offset],one_step=True,detail=True),
                    "first_divergence_"+left+"_"+right))
    unique={}
    for q,tag in out:unique[(q["seed"],len(q["prefix"]))]=(q,tag)
    return list(unique.values()),bad

def signature(b):
    return hashlib.sha256(j.dumps(b,option=j.OPT_SORT_KEYS)).hexdigest()

def menu_oracle(config,targeted=False):
    sc=Cross(config);roots,bad=cases(targeted)
    immutable=[dict(q) for q,_ in roots]
    arms={}
    for arm in ARMS:
        def run(block):
            return sc.run_alt(arm,block,True)[0]
        with ThreadPoolExecutor(8) as pool:
            arms[arm]=[r for rs in pool.map(run,[immutable[i:i+8] for i in range(0,len(roots),8)]) for r in rs]
        print("menus",arm,len(arms[arm]),flush=True)
    forced=[];observations=[];input_id=[]
    for idx,(q,tag) in enumerate(roots):
        board_by={arm:arms[arm][idx]["rows"][0]["board"] for arm in ARMS}
        assert all(v==board_by["A"] for v in board_by.values()),q["seed"]
        arm_records={};union={}
        for arm in ARMS:
            r=arms[arm][idx];m,=r["search_log"];a=r["rows"][0]["native"]
            choices=m["options"]
            made=[tuple(c["actions"]) for c in choices]
            chosen=tuple(choices[m["chosen"]]["actions"]) if "chosen" in m else (a,)
            # A and K1 may score a menu that is ineligible for deployment.
            verified_scores={}
            if "scored" in m:
                ix=m.get("scored_indices",list(range(len(made))))
                verified_scores={made[i]:m["scored"]["raw"][k] for k,i in enumerate(ix)}
            arm_records[arm]=dict(paths=made,choice=chosen,deployed="chosen" in m,reference=m["has_reference"] if "has_reference" in m else False,
                active=m.get("actual_reveal"),fallback=m.get("fallback","chosen" not in m),
                scores=[[k,v] for k,v in verified_scores.items()],route_log=m)
            for route,c in zip(made,choices):
                known=union.setdefault(route,[])
                if not any(v==c["end"] for v in known):known.append(c["end"])
            union.setdefault(chosen,[])
        assert all(routes for routes in union)
        obs=dict(index=idx,world=q["seed"],offset=len(q["prefix"]),floor=q["floor"],room=q["room"],enc=q["enc"],label=tag,prefix=q["prefix"],board=board_by["A"],arms=arm_records)
        observations.append(obs)
        for actions,endpoint in union.items():
            job={k:v for k,v in q.items() if k not in ("one_step","detail")}
            forced.append(dict(job,force=list(actions),search=False,open=True))
            input_id.append((idx,actions,endpoint))
    results=[]
    def one(chunk):
        return p.sim(chunk,p.wire.TEACH)
    for pos in range(0,len(forced),320):
        js=forced[pos:pos+320]
        with ThreadPoolExecutor(10) as pool:
            worlds=[r for rs in pool.map(one,[js[i:i+10] for i in range(0,len(js),10)]) for r in rs]
        for i,w in enumerate(worlds):
            idx,route,endpoints=input_id[pos+i];f,=w["settled"]
            actual=[a[1] for a in f["actions"]]
            valid=actual[:len(route)]==list(route)
            c=next((b for step,b in f["cs"] if step+1==len(route)),None)
            expected=[]
            for ep in endpoints:
                good=(len(actual)==len(route) and f["hp"]==ep["hp"]) if ep.get("terminal") else c==ep
                expected.append(good)
            results.append(dict(root=idx,route=route,actual_hp=f["hp"],win=f["win"],potions=f["potions"],valid=valid,endpoints_equal=expected,real_C=c,real_actions=actual))
        print("native_candidate_replays",len(results),"/",len(forced),flush=True)
    table=defaultdict(dict)
    for r in results:
        if r["valid"]:table[r["root"]][r["route"]]=r
    by=defaultdict(Counter);diffs=defaultdict(list);paired_decomposition=defaultdict(list)
    for root in observations:
        data=table[root["index"]]
        for arm,m in root["arms"].items():
            c=by[arm];c["roots"]+=1
            deploy=m["deployed"];chosen=tuple(m["choice"])
            good=[data[tuple(a)] for a in m["paths"] if tuple(a) in data and all(data[tuple(a)]["endpoints_equal"])]
            if chosen not in data:continue
            if not good:c["no_certified_candidate"]+=1;continue
            best=max(r["actual_hp"] for r in good)
            merged=max(r["actual_hp"] for r in data.values() if r["endpoints_equal"] and all(r["endpoints_equal"]))
            c.update(available_roots=1,certified_candidates=len(good),deployed=deploy,
                     closed_reference=m["reference"],active=bool(m["active"] is not None),menu_best_hp=best,union_best_hp=merged)
            which="deployed" if deploy else "fallback"
            delta=best-data[chosen]["actual_hp"]
            c.update({which+"_roots":1,which+"_regret":delta})
            diffs[arm].append([root["world"],merged-best,delta,which])
        a0=root["arms"]["A"]
        a_good=[data[x]["actual_hp"] for x in a0["paths"] if x in data and all(data[x]["endpoints_equal"])]
        for arm in ("K",*FOCUS):
            m=root["arms"][arm]
            g=[data[x]["actual_hp"] for x in m["paths"] if x in data and all(data[x]["endpoints_equal"])]
            if a_good and g and a0["choice"] in data and m["choice"] in data:
                paired_decomposition[arm].append([root["world"],max(g)-max(a_good),
                    (max(g)-data[m["choice"]]["actual_hp"])-(max(a_good)-data[a0["choice"]]["actual_hp"])])
    extra={}
    for arm,data in paired_decomposition.items():
        ws=[r[0] for r in data]
        extra[arm]=dict(n=len(data),best_candidate_hp_difference=clustered(ws,[r[1] for r in data]),
           selected_shortfall_difference=clustered(ws,[r[2] for r in data]))
    suffix="-divergence" if targeted else ""
    archive=RAW/("diagnosis-candidate-modeled-roots"+suffix+".json.gz");write(archive,dict(roots=observations,forced=results))
    write(OUT/("diagnostic-candidates"+suffix+".json"),dict(roots=len(roots),counterfactual_trajectories=len(results),
        valid_routes=sum(r["valid"] for r in results),certified_endpoint_comparisons=sum(sum(r["endpoints_equal"]) for r in results),
        differing_endpoints=sum(sum(not x for x in r["endpoints_equal"]) for r in results),by={k:dict(v) for k,v in by.items()},
        paired=extra,artifact=bindings(archive),limits="Observed HP from a single native realized world under frozen U5313 continuation. Menus may be bounded by random events. Retrospective roots and uniform development roots are recorded."))
    if not targeted:cases_archive(sc,bad,observations)

def cases_archive(sc,bad,observations,suffix=""):
    selected=[]
    for key,arm,baseline,other in bad[:12]:
        j0=dict(restored(baseline),detail=True)
        rows={}
        for k in ("A","B","K",arm):
            ws,_,req=sc.run_alt(k,[j0],True);w,=ws;f,=w["settled"]
            acts=[a[1] for a in f["actions"]]
            verified,=p.sim([dict(j0,force=acts)],p.wire.TEACH)
            g,=verified["settled"]
            assert [x[1] for x in g["actions"]]==acts and g["hp"]==f["hp"] and g["win"]==f["win"]
            if k=="A":assert acts==baseline["actions"]
            if k==arm:assert acts==other["actions"]
            rows[k]=dict(actions=acts,hp=f["hp"],won=f["win"],states=w["rows"],menus=w["search_log"],settlement=f["after"],endpoints=f["cs"],requests=req)
        selected.append(dict(world=key[0],entry_step=key[1],enc=baseline["enc"],room=baseline["room"],challenger=arm,
            entry_hp=baseline["entry"],loss_change=baseline["hp"]-other["hp"],native_prefix=j0["prefix"],arms=rows))
        print("case",len(selected),key,arm,flush=True)
    path=RAW/("diagnosis-failed-battles"+suffix+".json.gz");write(path,selected)
    write(OUT/("diagnostic-case-index"+suffix+".json"),dict(n=len(selected),artifact=bindings(path),cases=[{k:v for k,v in case.items() if k not in ("arms","native_prefix")} for case in selected]))
if __name__=="__main__":
    cfg=read(OUT/"protocol.json")["policy"]
    if "--d-cases" in sys.argv:
        _,bad=cases()
        cases_archive(Cross(cfg),[v for v in bad if v[1]=="D"],[],"-D")
    else:menu_oracle(cfg,"--divergence" in sys.argv)
