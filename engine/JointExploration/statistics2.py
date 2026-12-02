"""Root-local coverage, equal-slot mixture, conditional response and paired world bootstrap."""
from collections import Counter,defaultdict
from itertools import combinations
import numpy as np
from joint import *
from mix2 import mixed,cells,frontier

def one(g,lock):
    obs=g["attempts"];arm={t:sorted([r for r in obs if r["arm"]==t],key=lambda x:x["rep"]) for t in "ABCDEFG"}
    arm["M"]=mixed(g,lock["guided"],lock["ordinary"])
    for left,right in (("C","D"),("E","F")):
        assert all(p["first_logits"]==q["first_logits"] for p,q in zip(arm[left],arm[right]))
    for tag in "BG":assert len({tuple(r["first_logits"]) for r in arm[tag]})==1
    first_keys={r["path"][0][0] for r in obs if r["path"]}
    assert len(first_keys)<=1
    outcomes={t:cells(rr) for t,rr in arm.items()}
    fronts={k:frontier(set().union(*(outcomes[t] for t in k))) for k in ("ABC","ABCDEF","ABCDEFG")}
    def meet(r,goal):return r["alive"] and r["damage"]>=goal[0] and r["loss"]<=goal[1]
    out={};base=outcomes["A"]
    for t,rr in arm.items():
        c=outcomes[t];n=len(rr);condition=t in "CDEFG"
        m=dict(n=n,routes=len({r["route"] for r in rr}),successors=len({r["succ"] for r in rr if r["succ"]}),
            effects=len({(r["damage"],r["loss"]) for r in rr}),growth=len({r["growth"] for r in rr}),
            prep_routes=len({r["route"] for r in rr if r["setup"]}),
            complex_routes=len({r["route"] for r in rr if r["setup"] and len({v[3] for v in r["path"] if v[3]})>=3}),
            deaths=sum(not r["alive"] for r in rr),wins=sum(r["boundary"]=="win" for r in rr),
            drinks=sum(r["drinks"] for r in rr),strength_up=sum(r["strength"]>0 for r in rr),
            damage=sum(r["damage"] for r in rr),loss=sum(r["loss"] for r in rr),
            fixed_grid_coverage=sum(any(meet(r,d) for r in rr) for d in GRID),
            fixed_slot_success=sum(meet(r,GRID[r["rep"]]) for r in rr) if n==9 else sum(meet(rr[0],d) for d in GRID),
            fixed_slot_any=int(any(meet(r,GRID[r["rep"]]) for r in rr)) if n==9 else int(any(meet(rr[0],d) for d in GRID)))
        for k,f in fronts.items():
            m["front_"+k]=len(c&f);m["new_"+k]=len((c&f)-base)
            if t in k and t!="A":
                other=set().union(*(outcomes[u] for u in k if u!=t))
                m["exclusive_"+k]=len((c&f)-other)
        m["fixed_slot_n"]=9
        if first_keys:
            ranks=[r["first_logits"] for r in rr]
            assert all(ranks) and len({len(v) for v in ranks})==1
            m["first_decision_root"]=1
            m["first_greedy_reversal"]=int(len({v.index(max(v)) for v in ranks})>1)
            m["first_score_changes"]=int(len({tuple(v) for v in ranks})>1)
        else:
            m.update(first_decision_root=0,first_greedy_reversal=0,first_score_changes=0)
        m["assigned_success"]=sum(r["strict"] is True for r in rr) if condition else None
        m["assigned_any"]=int(any(r["strict"] for r in rr)) if condition else None
        m["collision_pairs"]=sum(a["route"]==b["route"] for a,b in combinations(rr,2))
        different=[(a,b) for a,b in combinations(rr,2) if a["goal"]!=b["goal"]]
        m["cross_target_pairs"]=len(different) if condition else 0
        m["cross_target_same"]=sum(a["route"]==b["route"] for a,b in different) if condition else 0
        if condition:
            goals=[r["goal"] for r in rr];m["unique_goals"]=len(set(map(tuple,goals)))
            m["over_visible_hp"]=sum(d[0]>g["scale"]["enemy_hp"] for d in goals)
            m["budget_at_lethal_hp"]=sum(d[1]>=g["scale"]["player_hp"] for d in goals)
            m["above_attack_estimate"]=sum(d[0]>1.5*g["scale"]["attack"] for d in goals)
            m["above_pressure_estimate"]=sum(d[1]>g["scale"]["pressure"] for d in goals)
            m["negative_steps"]=sum(v[4][1]<0 for r in rr for v in r["path"])
            m["negative_trials"]=sum(any(v[4][1]<0 for v in r["path"]) for r in rr)
            m["decision_steps"]=sum(len(r["path"]) for r in rr)
            m["end_over_budget"]=sum(r["loss"]>r["goal"][1] for r in rr)
        if n==9:
            # Signed increase in damage as attack target rises; signed reduction in loss as budget tightens.
            labels=g["adaptive"] if t in "EF" else GRID
            dx=[rr[i+2]["damage"]-rr[i]["damage"] for i in (0,3,6) if labels[i+2][0]>labels[i][0]]
            dl=[rr[i+6]["loss"]-rr[i]["loss"] for i in range(3) if labels[i+6][1]>labels[i][1]]
            m["damage_response"]=sum(dx)/len(dx) if dx else None
            m["loss_response"]=sum(dl)/len(dl) if dl else None
        out[t]=m
    increment={}
    for tag in "DCFEGM":
        f=fronts["ABCDEFG"];b=outcomes["B"];c=outcomes[tag]
        increment[tag]=dict(method_only=len((f&c)-base-b),B_only=len((f&b)-base-c))
    return dict(world=g["world"],family=g["family"],kind=g["kind"],source=g["source"],scale=g["scale"],grid=g["adaptive"],
                arms=out,versus_B=increment,front={k:sorted(f) for k,f in fronts.items()})

PAIRS=("DC","EC","FD","DB","FB","GB","DG","FG","MB","FE","CB")
def aggregate(rs):
    aa={};dd={};n=len(rs)
    for t in rs[0]["arms"]:
        mm=[r["arms"][t] for r in rs];summed={}
        for k in mm[0]:
            v=[m[k] for m in mm if m[k] is not None]
            if v:summed[k]=sum(v)
            if k in ("damage_response","loss_response"):summed[k+"_n"]=len(v)
        aa[t]=summed
    ix=np.random.default_rng(92021).integers(n,size=(2048,n))
    for a,b in PAIRS:
        row={}
        for k in ("routes","successors","effects","new_ABCDEFG","new_ABCDEF","prep_routes","fixed_grid_coverage","damage_response","loss_response","assigned_any"):
            xs=[(r["arms"][a].get(k),r["arms"][b].get(k)) for r in rs]
            valid=[i for i,(x,y) in enumerate(xs) if x is not None and y is not None]
            if not valid:continue
            v=np.array([xs[i][0]-xs[i][1] for i in valid])
            draws=ix if len(v)==n else np.random.default_rng(92021).integers(len(v),size=(2048,len(v)))
            ci=np.quantile(v[draws].mean(1),[.025,.975])
            row[k]=dict(mean=float(v.mean()),ci=ci.tolist(),n=len(v),plus=int((v>0).sum()),minus=int((v<0).sum()))
        dd[a+"-"+b]=row
    reference={}
    for t in rs[0]["versus_B"]:
        reference[t]={k:sum(r["versus_B"][t][k] for r in rs) for k in ("method_only","B_only")}
    response={}
    for t in "BCDEFG":
        response[t]={}
        for k in ("damage_response","loss_response"):
            v=np.array([r["arms"][t][k] for r in rs if r["arms"][t][k] is not None])
            if len(v):
                sub=np.random.default_rng(92021).integers(len(v),size=(2048,len(v)))
                response[t][k]=dict(n=len(v),mean=float(v.mean()),ci=np.quantile(v[sub].mean(1),[.025,.975]).tolist())
    return dict(roots=n,front_sizes={k:sum(len(r["front"][k]) for r in rs) for k in rs[0]["front"]},arms=aa,paired=dd,
                versus_B=reference,response=response)

def main(panel):
    lock=js(RESULT/"mix-lock.json");stats=[];times=defaultdict(Counter);verified=0
    combos=Counter();a_values=Counter();l_values=Counter();slots=defaultdict(Counter)
    for p in sorted((OUT/panel).glob("*.gz")):
        b=gz(p);verified+=b["verified"]
        for t,v in b["timing"].items():times[t].update(v)
        for g in b["groups"]:
            stats.append(one(g,lock))
            for a,l in g["adaptive"]:combos[a,l]+=1;a_values[a]+=1;l_values[l]+=1
            for r in g["attempts"]:
                s=slots[r["arm"]+"/"+str(r["rep"])]
                s.update(n=1,damage=r["damage"],loss=r["loss"],met=int(r["strict"] is True),alive=int(r["alive"]))
                if r["goal"] is not None:s.update(target_damage=r["goal"][0],budget=r["goal"][1])
    assert len(stats)==(TARGET if panel=="confirm" else 128)==len({r["world"] for r in stats})
    zipout(OUT/(panel+"-per-root.json.gz"),stats)
    by=defaultdict(list)
    for r in stats:
        for name in {"all",r["kind"],r["source"]}:by[name].append(r)
    sets={name:aggregate(rows) for name,rows in by.items() if name!="confirm"}
    for t,v in times.items():
        m=sets["all"]["arms"][t];v["per1000"]=1000*m["new_ABCDEFG"]/v["n"];v["per_minute"]=60*m["new_ABCDEFG"]/(v["native"]+v["decode"])
    save(RESULT/(panel+"-stats.json"),dict(panels=sets,timing=times,verified_9d1=verified))
    save(RESULT/(panel+"-goals.json"),dict(combinations=[[a,l,n] for (a,l),n in sorted(combos.items())],damage=a_values,loss=l_values,
        slot_totals=slots))
if __name__=="__main__":main(sys.argv[1])
