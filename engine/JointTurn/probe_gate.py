"""Independent semantic and probability gates for the revised single-card probe."""
from rollouts import *
from gate import source
from revised_probe import ProbeJudge,integrate
from itertools import combinations
import math

def probability_gate():
    checked=0
    for n in range(1,7):
        a=[i%3 for i in range(n)]
        for m in range(4):
            b=[(i+1)%3 for i in range(m)]
            for take in range(n+1):
                for red in range(m+1):
                    for certain in (-1,0,2):
                        groups=[dict(known=k==certain,middle=a.count(k),discard=b.count(k),legal=1) for k in range(3)]
                        packet=dict(groups=groups,bag=[n,take],shuffle=[m,red])
                        for passed in (None,1.):
                            vals=[-3.,None,8.];raw=11.
                            exact=[]
                            for x in combinations(a,take):
                                for y in combinations(b,red):
                                    found=set(x+y+(() if certain<0 else (certain,)))
                                    priced=[vals[i] for i in found if vals[i] is not None]
                                    if priced:exact.append(max(priced+([] if passed is None else [passed])))
                                    elif 1 in found or passed is None:exact.append(raw)
                                    else:exact.append(passed)
                            val,_=integrate(packet,raw,passed,vals)
                            assert abs(val-sum(exact)/len(exact))<1e-9
                            checked+=1
    p=dict(groups=[dict(known=True,middle=0,discard=0,legal=2)],bag=[0,0],shuffle=[0,0])
    assert integrate(p,50.,20.,[25.])==(25.,0.)
    return checked

def history(scorer):
    rows=p.load(ASSET/"experiment-logs/rep12a-v1/case-menus.json.gz")
    base=next(r for r in read(REPO/"experiments/m1-rep-10a1/fight-entries.json") if r["floor"]==7)
    scenario=p.full(base["seed"],task="C",pct=0,act=1,floor=7,room=base["room"],enc=base["enc"],boss=0,open=True,measure_prefix=True)
    out=[]
    for z in range(0,len(rows),8):
        batch=rows[z:z+8];jobs=[dict(scenario,prefix=m["prefix"],force=m["physical"],history_probe=True) for m in batch]
        old=p.sim(jobs,ORIGINAL_PROBE);new=p.sim(jobs,P10_EXE)
        for r,w,v in zip(batch,old,new):
            f,=w["settled"];g,=v["settled"]
            assert f["hp"]==r["terminal_hp"]==g["hp"] and f["cs"]==g["cs"] and f["actions"]==g["actions"]
            s,b=f["cs"][0];assert b==r["board"]
            cases={}
            for name,x,judge in [("E",w,p.Judge(scorer.value,.1,True)),("F",v,ProbeJudge(scorer.value,.1,True))]:
                packet=x["history_probes"][0]
                judge(dict(c_menu=[dict(end=b)],deck=r["deck"],approx_packets=[packet]))
                detail=judge.rows[0];cases[name]=dict(raw=detail["raw"][0],probe=detail["probe"][0],corrected=.9*detail["raw"][0]+.1*detail["probe"][0],packet=packet,detail=detail["details"][0])
            out.append(dict(turn=r["turn"],plan=r["plan"],actual=f["hp"],cases=cases))
    for a in out:
        for key in ("E","F"):a[key+"_rank"]=1+sum(b["cases"][key]["corrected"]>a["cases"][key]["corrected"] for b in out if b["turn"]==a["turn"])
    p.dump(RAW/"historical-probe.json.gz",out)
    write(OUT/"historical-probe.json",dict(asset=bindings(RAW/"historical-probe.json.gz"),diagnostic_only=True,
        rounds={str(turn):[[a["plan"],a["cases"]["E"]["corrected"],a["cases"]["F"]["corrected"],a["actual"],a["E_rank"],a["F_rank"]] for a in out if a["turn"]==turn] for turn in (4,5)}))

def main():
    sc=Scorer();probs=probability_gate();batch=source("gate",12)[:54]
    jobs=[q for q,g in batch];menus=Counter();leak=[]
    for i in range(0,len(jobs),8):
        a,_,_=sc.run("A",jobs[i:i+8]);f,_,qs=sc.run("F",jobs[i:i+8],detail=True,alpha=0)
        for x,y in zip(a,f):
            fx,=x["settled"];fy,=y["settled"]
            assert fx["actions"]==fy["actions"] and fx["hp"]==fy["hp"] and fx["cs"]==fy["cs"]
            for m,n in zip(x["search_log"],y["search_log"]):
                assert m["options"]==n["options"] and m.get("chosen")==n.get("chosen")
                menus.update(menus=1,C=sum(not r["end"].get("terminal") for r in m["options"]))
                if n.get("scored"):menus.update(n["scored"]["cost"])
            assert len(x["search_log"])==len(y["search_log"])
    assert menus["native_run_settlement"] if "native_run_settlement" in menus else menus.get("method_native_run_settlement",0)>0
    for q,f in batch[:24]:
        trip=[dict(q,one_step=True,detail=True,private_challenge=m) for m in ("base","order","rng")]
        actual,_,queries=sc.run("F",trip,detail=True)
        assert len(queries) in (0,3)
        assert len(queries)==0 or queries[0]==queries[1]==queries[2]
        m=[w["search_log"][0]["options"] for w in actual];assert m[0]==m[1]==m[2]
        leak.append([q["seed"],len(q["prefix"]),bool(queries)])
    history(sc)
    write(OUT/"probe-gate.json",dict(passed=True,probability_cases=probs,old_zero_alpha_native_fights=len(jobs),native_counts=dict(menus),
        hidden_roots=leak,exe=bindings(P10_EXE),probe_target_cap=12,type_cap=6,original_target_cap=8,original_type_cap=4))
if __name__=="__main__":main()
