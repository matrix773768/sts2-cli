from panels import *
import math
from itertools import combinations
def probability_test():
    # Includes a retained type overlapping the two random pools and a partial reshuffle.
    checks=0
    for n in range(1,6):
        for t in range(n+1):
            for u in range(4):
                for v in range(u+1):
                    pool=[i%3 for i in range(n)];other=[(i+1)%3 for i in range(u)]
                    for sure in (-1,0,2):
                        gs=[dict(known=k==sure,middle=pool.count(k),discard=other.count(k)) for k in range(3)]
                        packet=dict(groups=gs,bag=[n,t],shuffle=[u,v])
                        vals=[-2.,18.,7.];no=1.
                        actual=[max([no,*([vals[sure]] if sure>=0 else []),*[vals[k] for k in x+y]]) for x in combinations(pool,t) for y in combinations(other,v)]
                        assert math.isclose(best_expectation(packet,3,no,vals),sum(actual)/len(actual),abs_tol=1e-10)
                        checks+=1
    write(OUT/"probability-check.json",dict(enumerated_cases=checks,passed=True))
def native_gate():
    source=roots("gate",8);v=value()
    # Compare entire actual physical tapes under alpha zero on both executables.
    js=[dict(j,open=True,search=True) for j,_ in source]
    first=Judge(v,0);legacy=sim(js,BASE_EXE,None,first)
    other=Judge(v,0);current=sim([dict(j,probe=True) for j in js],EXE,None,other)
    cases=[];agree=0;realc=0;terminal=0
    for j,a,b in zip(js,legacy,current):
        f,=a["settled"];g,=b["settled"];assert a["tape"]==b["tape"] and f==g
        for ma,mb in zip(a["search_log"],b["search_log"]):
            assert ma["options"]==mb["options"] and ma.get("chosen")==mb.get("chosen")
            assert ma["prefixes"]==mb["prefixes"] and ma["stats"]==mb["stats"]
            agree+=1;realc+=sum(not o["end"].get("terminal") for o in ma["options"]);terminal+=sum(bool(o["end"].get("terminal")) for o in ma["options"])
        assert len(a["search_log"])==len(b["search_log"])
        for m in a["search_log"]:
            if len(m["options"])<2:continue
            cases.append(dict(j,prefix=j["prefix"]+[v[1] for v in f["actions"][:m["step"]]],one_step=True,probe=True,witness=True))
            break
    # Same native menu, every raw score/probe packet, target, ranking and decision under hidden interventions.
    count=Counter();examples=[]
    for j in cases:
        queries=[]
        def score(q):
            clean=orjson.dumps(q,option=orjson.OPT_SORT_KEYS);sc=Judge(v,.25);idx=sc(q)
            queries.append((hashlib.sha256(clean).hexdigest(),idx,sc.rows[0]["raw"],sc.rows[0]["probe"]));return idx
        runs=sim([dict(j,private_challenge=t) for t in ("none","order","rng")],EXE,None,score)
        assert len(queries)==3 and queries[0]==queries[1]==queries[2],(j["seed"],len(j["prefix"]),queries)
        board=runs[0]["rows"][0]["board"];count.update(roots=1,rng=1,order_actually_swappable=len(board["bag"])>=2)
        examples.append([j["seed"],len(j["prefix"]),queries[0][0]])
    assert count["order_actually_swappable"] and realc and any(r["cost"].get("attempts",0)>0 for r in other.rows)
    write(OUT/"native-gate.json",dict(fights=len(js),identical_actual_tapes=True,menu_parity=agree,real_C=realc,real_terminals=terminal,
          hidden=dict(count),packet_sha=examples,old_exe=sha(BASE_EXE),new_exe=sha(EXE)))
if __name__=="__main__":
    probability_test()
    if len(sys.argv)>1:native_gate()

