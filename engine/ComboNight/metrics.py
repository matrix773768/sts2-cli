"""Paired ability, cost efficiency, and true-turn coverage from native trajectories."""
from study import *
from collections import defaultdict,Counter
from bisect import bisect_left
from statistics_value import clustered
def describe(r):
    tally=Counter(fights=1,hp=r["hp"],loss=r["entry"]-r["hp"],wins=int(r["win"]),deaths=int(not r["win"]),potions=r["potions"])
    tape=tuple(a[1] for a in r["actions"]);turns={bisect_left(r["C_steps"],a[0]):[set(),set(),set()] for a in r["actions"]}
    for m in r["menus"]:
        st=m["stats"];opts=m["options"];turn=turns[bisect_left(r["C_steps"],m["step"])]
        live={o["state"] for o in opts if not r["states"][o["state"]].get("terminal")};deploy="chosen" in m
        turn[0].update(live);turn[1].update(tape[:m["step"]]+tuple(o["actions"]) for o in opts)
        if deploy:turn[2].update(tape[:m["step"]]+tuple(o["actions"]) for o in opts)
        assert st.get("invalid",0)==0,(r["world"],m["step"],st)
        tally.update(queries=1,legal=m["legal"],admitted=st.get("admitted",0),transitions=st["steps"],candidates=len(opts),query_unique_c=len(live),
            comparable=len(opts)>=2,deployable=deploy,changed=deploy and m["chosen"]!=0,fallback=not deploy and "actual_reveal" not in m,
            chance=st.get("chance",0),unknown_draw=st.get("unknown_draw",0),selected_reveal="actual_reveal" in m,
            no_ref=not m["has_reference"],budget=st.get("budget_frontiers",0),invalid=st.get("invalid",0),
            order_unlock=st.get("order_unlock",0),target_rebind=st.get("target_rebind",0),mechanism_block=st.get("mechanism_block",0),
            cache_hits=st.get("cache_hits",0),logical=st.get("logical",st["steps"]),generation_ns=m["generation_ns"],inference_ns=m.get("inference_ns",0))
        for trial in m.get("trace",[]):
            if trial["trial"]>0:
                tag=m["plans"][trial["trial"]-1]["tag"];tally["attempt/"+tag]+=1
                if trial["exit"] in ("boundary","terminal"):tally["complete/"+tag]+=1
    for c,paths,deployed in turns.values():
        tally.update(turns=1,unique_c=len(c),full_paths=len(paths),deployable_paths=len(deployed),zero_turn=not paths)
    return tally
def stats(t):
    rate=lambda k,n:t[k]/t[n] if t[n] else None
    return dict(count=dict(t),hp=rate("hp","fights"),loss=rate("loss","fights"),win=rate("wins","fights"),death=rate("deaths","fights"),steps=rate("transitions","fights"),
        candidates_per_turn=rate("full_paths","turns"),c_per_100=100*rate("unique_c","transitions") if t["transitions"] else None,
        deployable_per_100=100*rate("deployable_paths","transitions") if t["transitions"] else None,zero_turn=rate("zero_turn","turns"),fallback=rate("fallback","queries"))
def analyze(stage,keys,sources=None):
    sources=sources or {}
    by={};rows={};clock={}
    prior={};evidence={}
    available={"costs":"costs","factorial":"factorial","cache-dev":"cache-contrast"} if stage=="modules" else {}
    for a in keys:
        folder=LOG/sources.get(a,stage)/a;clock[a]=load(folder/"clock.json");t=defaultdict(Counter);rs={}
        name=available.get(sources.get(a,stage))
        if name:
            if name not in prior:
                aggregate=OUT/(name+"-metrics.json");outcomes=LOG/(name+"-outcomes.json.gz")
                prior[name]=(load(aggregate),load(outcomes))
                evidence[name]=dict(aggregate_sha=sha(aggregate),settlements_sha=sha(outcomes))
            aggregate,outcomes=prior[name]
            assert aggregate["clock"][a]==clock[a]
            saved=outcomes[a];rs={(w,e):v for w,e,*v in saved}
            assert len(rs)==len(saved)==clock[a]["fights"]==aggregate["arms"][a]["all"]["count"]["fights"]
            rows[a]=rs;by[a]=aggregate["arms"][a]
            continue
        for p in sorted(folder.glob("*.json.gz")):
            for r in load(p)["rows"]:
                k=(r["world"],r["entry_step"]);assert k not in rs
                rs[k]=[r["hp"],int(r["win"]),r["entry"],r["potions"],len(r["belt"]),r["room"]]
                c=describe(r)
                for b in ("all","room/"+("ordinary" if r["room"] in ("Normal","Weak") else r["room"]),"belt/"+("present" if r["belt"] else "empty")):t[b].update(c)
        rows[a]=rs;by[a]={k:stats(v) for k,v in t.items()}
    pairs={}
    for j,a in enumerate(keys):
        for b in keys[:j]:
            assert rows[a].keys()==rows[b].keys();r=sorted(rows[a]);x=rows[a];y=rows[b];res={}
            for group,ks in [("all",r),("empty",[k for k in r if not x[k][4]]),("no_drink",[k for k in r if x[k][3]==y[k][3]==0])]+[("room/"+room,[k for k in r if ("ordinary" if x[k][5] in ("Weak","Normal") else x[k][5])==room]) for room in ("ordinary","Elite","Boss")]:
                if not ks:continue
                cs=lambda i:clustered([k[0] for k in ks],[x[k][i]-y[k][i] for k in ks])
                res[group]=dict(hp=cs(0),win=cs(1),potions=cs(3),rescues=sum(x[k][1]>y[k][1] for k in ks),extra_deaths=sum(x[k][1]<y[k][1] for k in ks))
            pairs[a+"-"+b]=res
    for name,(aggregate,_) in prior.items():
        shared=sorted(pairs.keys() & aggregate["pairs"].keys())
        for comparison in shared:assert pairs[comparison]==aggregate["pairs"][comparison],(name,comparison)
        evidence[name]["identical_overlapping_pairs"]=shared
    dump(LOG/(stage+"-outcomes.json.gz"),{a:[[w,e,*v] for (w,e),v in rr.items()] for a,rr in rows.items()})
    dump(OUT/(stage+"-metrics.json"),dict(arms=by,clock=clock,pairs=pairs))
    if evidence:dump(OUT/(stage+"-reused-statistics.json"),evidence)
if __name__=="__main__":
    specs=[s.split("@",1) for s in sys.argv[2].split(",")]
    analyze(sys.argv[1],[s[0] for s in specs],{s[0]:s[1] for s in specs if len(s)>1})
