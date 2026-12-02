"""Equal-budget native validation and root-paired intervals. Scoring witnesses are handled separately."""
from collections import Counter,defaultdict
import numpy as np
from amplitude import *
from coverage import frontier
from select_amp import read_groups,entropy_stats

def collect(panel):
    gg=read_groups(panel);expected={"dev":128,"confirm":TARGET,"greedy":64,"stream-dev":32,"stream-confirm":64}[panel]
    assert len(gg)==len({g["world"] for g in gg})==expected
    mainpane="confirm" if "confirm" in panel else "dev"
    aa={g["world"]:next(r for r in g["attempts"] if r["arm"]=="A") for g in read_groups(mainpane)}
    rows=[];ident=Counter();max_err=0.;slot_stats=defaultdict(Counter)
    for g in gg:
        obs=defaultdict(list)
        for r in g["attempts"]:
            if r["arm"]!="R":obs[r["arm"]].append(r)
        obs["A"]=[aa[g["world"]]]
        for v in obs.values():v.sort(key=lambda r:r["rep"])
        tag="q" if panel=="greedy" else "s";one=obs[tag+"1"];zero=obs[tag+"0"]
        def cell(r):return (r["boundary"],r["a"],r["l"])
        cells={t:{cell(r) for r in rr if r["alive"]} for t,rr in obs.items()}
        f=frontier(set().union(*cells.values()))
        sums={}
        for t,rr in obs.items():
            assert len(rr)==(1 if t=="A" else 9)
            if t.startswith(tag):
                for j,r in enumerate(rr):
                    zref=np.array(zero[j]["first"],dtype=np.float32);zreq=np.array(one[j]["first"],dtype=np.float32)
                    expected_logits=zref+np.float32(r["alpha"])*(zreq-zref)
                    if r["alpha"]==1:expected_logits=zreq
                    error=np.max(np.abs(expected_logits-np.asarray(r["first"],dtype=np.float32)),initial=0)
                    max_err=max(max_err,float(error));assert error<1e-5
            base=cells["A"]
            scores=[bool(r["alive"] and r["a"]>=GRID[r["rep"]][0] and r["l"]<=GRID[r["rep"]][1]) for r in rr]
            for r,score in zip(rr,scores):
                if r["goal"] is not None:assert r["goal"]==GRID[r["rep"]] and score==r["strict"]
                assert len(r["deltas"])==r["steps"]+int(g["kind"]=="C")
                a=l=0
                for j,(da,dl) in enumerate(r["deltas"]):
                    i=j-int(g["kind"]=="C")
                    if i>=0:assert r["path"][i][2]==([max(0,r["goal"][0]-a),r["goal"][1]-l] if r["goal"] is not None else None)
                    a+=da;l+=dl
                assert (a,l)==(r["a"],r["l"])
                if g["kind"]=="C":assert r["commit"]["goal"]==r["goal"]
                slot_stats[t+"/"+str(r["rep"])].update(n=1,success=score,damage=a,loss=l)
            comparison=[(r,one[i],zero[i]) for i,r in enumerate(rr)]
            def top(r):return r["first"].index(max(r["first"])) if r["first"] else None
            m=dict(n=len(rr),strict=sum(scores) if t!="A" else sum(aa[g["world"]]["alive"] and aa[g["world"]]["a"]>=a and aa[g["world"]]["l"]<=l for a,l in GRID),
                routes=len({r["route"] for r in rr}),effects=len({(r["a"],r["l"]) for r in rr}),succ=len({r["succ"] for r in rr if r["succ"]}),
                damage=sum(r["a"] for r in rr),loss=sum(r["l"] for r in rr),death=sum(not r["alive"] for r in rr),
                win=sum(r["boundary"]=="win" for r in rr),drinks=sum(r["drinks"] for r in rr),
                prep_routes=len({r["route"] for r in rr if r["prep"]}),front=len(f&cells[t]),new=len((f&cells[t])-base),
                changed_routes_vs1=sum(r["route"]!=d["route"] for r,d,_ in comparison),
                changed_effects_vs1=sum((r["a"],r["l"])!=(d["a"],d["l"]) for r,d,_ in comparison),
                changed_routes_vs0=sum(r["route"]!=z["route"] for r,_,z in comparison),
                changed_effects_vs0=sum((r["a"],r["l"])!=(z["a"],z["l"]) for r,_,z in comparison),
                first_flip_ref=sum(top(r)!=top(z) for r,_,z in comparison),first_eligible=sum(bool(r["first"]) for r in rr),
                actual_effect_varies=int(len({(r["a"],r["l"]) for r in rr})>1),
                route_varies=int(len({r["route"] for r in rr})>1))
            m["rate"]=m["strict"]/9
            if len(rr)==9:
                m["attack_response"]=sum(rr[i+2]["a"]-rr[i]["a"] for i in (0,3,6))/3
                m["defense_response"]=sum(rr[i+6]["l"]-rr[i]["l"] for i in range(3))/3
            else:m["attack_response"]=m["defense_response"]=0.
            sums[t]=m
        if panel=="dev":
            for r in one:
                old=next(x for x in g["attempts"] if x["arm"]=="R" and x["rep"]==r["rep"])
                assert old["full_digest"]==r["full_digest"] and old["logit_digest"]==r["logit_digest"]
                ident.update(attempts=1,steps=r["steps"],logits=r["candidate_scores"])
        rows.append(dict(world=g["world"],kind=g["kind"],source=g["source"],front=sorted(f),arms=sums))
    zipout(OUT/(panel+"-per-root.json.gz"),rows)
    def summary(sub):
        n=len(sub);arms={};paired={}
        indices=np.random.default_rng(92145).integers(n,size=(2048,n))
        for t in sub[0]["arms"]:
            m={k:sum(r["arms"][t][k] for r in sub) for k in sub[0]["arms"][t]};arms[t]=m
            if t=="A":continue
            for base in (tag+"1",tag+"0","G","H","B"):
                if t==base or base not in sub[0]["arms"]:continue
                if t in ("G","H","B") and base not in ("B","H"):continue
                rr={}
                for k in ("rate","attack_response","defense_response","new","routes"):
                    v=np.array([r["arms"][t][k]-r["arms"][base][k] for r in sub])
                    rr[k]=dict(mean=float(v.mean()),ci=np.quantile(v[indices].mean(1),[.025,.975]).tolist())
                paired[t+"-"+base]=rr
        return dict(n=n,front=sum(len(r["front"]) for r in sub),arms=arms,paired=paired)
    names={"all","B","C"}|{r["source"] for r in rows if r["source"]!="confirm"}
    sets={k:summary([r for r in rows if k in ("all",r["kind"],r["source"])]) for k in sorted(names)}
    ent={}
    for t in sets["all"]["arms"]:
        if t=="A":continue
        temperature=js(RESULT/"selection.json")["temperature"] if t=="H" else 1.5
        ent[t]=entropy_stats(gg,t,temperature)
    save(RESULT/(panel+"-results.json"),dict(panels=sets,slots=slot_stats,entropy=ent,identity=ident,first_interpolation_max_error=max_err))
if __name__=="__main__":collect(sys.argv[1])
