"""Check all recorded modes and real frontier shapes without using held-out worlds."""
import json,sqlite3,statistics,time
from collections import Counter
from settings import *
from produce import compact
from replay import expanded
from library import dominates
from bench import seal
def main():
    A,B,C,E=[read(OUT/(k+"8-control.json.gz")) for k in "ABCE"]
    refs=read(OUT/"d-refs.json.gz")
    named={k:read(OUT/("timed-"+k+"-control.json.gz")) for k in ("A","B","C","local")}
    counts=Counter();prefixes=[];hands=[];relics=[];length=[];formatted=0
    for i,(a,b,c,e,r) in enumerate(zip(A,B,C,E,refs,strict=True)):
        assert a[0]==b[0]==c[0]==e[0]
        assert b[1]==c[1]==e[1] and b[2]==c[2] and c[3]==e[3]
        assert named["A"][i]==a and named["B"][i]==b and named["C"][i]==c
        ep=read(OUT/"D/episodes"/(r["id"]+".json.gz"))
        steps=ep["steps"];edges=ep["boundaries"];events=read(OUT/"D/events"/(r["id"]+".json.gz"))["steps"]
        n=edges[0][0]+1;local=named["local"][i];n=local[0][4]
        projected=[(s["key"],s["native"],expanded(s["board"],ep["cards"]),s["full_menu"]) for s in steps[:n]]
        expected=[[k,dict(cb,board=expanded(cb["board"],ep["cards"]))] for k,cb in edges if k<n]
        assert local[1]==seal([projected,expected]) and local[3]==seal(events[:n])
        if local[0][1]=="BoundaryC":assert expected[-1][1]["draw"]>=0
        else:assert local[0]==a[0]
        counts["local_"+local[0][1]]+=1
        counts["full"]+=1;counts["events"]+=sum(len(rows) for parts in events for label,rows in parts)
        counts["boundary"]+=len(edges);counts["c"]+=sum(cb["draw"]>=0 for k,cb in edges)
        counts["decisions"]+=len(steps);hands.append(len(steps[0]["board"]["hand"]));relics.append(ep["entry"]["relics"]);length.append(len(steps))
        formatted+=sum(2*len(s["full_menu"])+len(s["menu"])+1 for s in steps)
    panel=read(OUT/"panel.json.gz")
    def dist(xs):
        xs=sorted(xs);return [xs[0],xs[len(xs)//2],xs[-1]]
    save("checks",dict(counts=counts,menu_strings=formatted,prefix=dist([len(r["prefix"]) for r in panel]),hands=dist(hands),relics=dist(relics),
                       fight_length=dist(length),strata=Counter(str((r["act"],r["room"])) for r in panel)))
    assert read(OUT/"clean-B-control.json.gz")==B and read(OUT/"clean-E-control.json.gz")==E
    assert read(OUT/"direct-F-control.json.gz")==C
    for r in refs:
        for folder in ("episodes","events"):
            name=r["id"]+".json.gz"
            assert read(OUT/"F"/folder/name)==read(OUT/"D"/folder/name)
    save("verified",dict(matched_battles=len(refs),direct_episode_event_files=2*len(refs),
                        exact_primary_detail=True,replay_event_and_boundary_identity=True,local_prefix_identity=True))
if __name__=="__main__":main()
