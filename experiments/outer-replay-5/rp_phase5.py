"""Hindsight profile among distinct, physically tested final representatives. No selection authority."""
from rp_tables5 import *
from rp_proof5 import tracked
from rp_marks import TEST,QUEEN,AEON

def extract(scope):
    gate(130000000,False)
    root=JOB/scope
    tag="selection" if scope=="fixed" else "fresh"
    screen=read(root/"screen/complete.json.gz")
    result=read(root/"confirm/complete.json.gz")
    selected=defaultdict(list)
    for seed,choices in screen["next"].items():
        for mode,ids in choices.items():
            for k in ids:
                selected[k].append(mode)
    assert set(selected)==set(result["results"])
    rows=[]
    common={}
    builds=[]
    for j,(k,x) in enumerate(sorted(result["results"].items())):
        if j%6==0:
            gate(100000000,False)
        previous=screen["results"][k]["metrics"]
        assert previous["n"]==16 and x["metrics"]["n"]==48
        high=previous["p1"]>=.5
        bunch=[]
        first=[]
        for i,ref in enumerate(x["refs"]):
            trace=tracked(ref)
            seed=trace["seed"]
            assert trace["index"]==i
            key=(trace["key"],trace["actor"])
            assert common.setdefault((seed,i),key)==key
            entry=trace["bouts"][0]
            a=entry["mark"]
            first.append(a["enemy"])
            if len(trace["bouts"])<2:
                continue
            end=trace["bouts"][1]
            b=end["mark"]
            enemy=b["enemy"]
            bits=dict(seed=seed,key=k,arms=selected[k],high_screen=high,first=a["enemy"],last=enemy,
                   hp_first=a["hp"],hp_post=entry["after"]["hp"],hp=b["hp"],cap=b["cap"],
                   n=len(end["entry"]["potions"]),phase=b["stage"],z=b["z"],rounds=b["rounds"],
                   win=trace["win"],i=i,hash=ref["sha256"])
            if enemy==TEST:
                bits.update(phase2=b["stage"]>=1,phase3=b["stage"]>=2)
            if enemy==QUEEN and not b["won"]:
                assert any(unit[0]=="TorchHeadAmalgam" for unit in b["raw"])
                assert any(unit[0]=="Queen" for unit in b["live"])
                # rp_marks.progress removes all zero-HP units from the live list.
                bits.update(summon_dead=not any(unit[0]=="TorchHeadAmalgam" for unit in b["live"]))
            bunch.append(bits)
        actual=x["metrics"]
        assert len(bunch)==actual["first"] and sum(t["win"] for t in bunch)==actual["wins"]
        assert len(set(first))==1
        builds.append(dict(seed=seed,key=k,arms=selected[k],high_screen=high,first_enemy=first[0],
                 last=bunch[0]["last"] if bunch else None,p1_screen=previous["p1"],p1=actual["p1"],first=actual["first"],
                 wins=actual["wins"],z12=actual["z12"],z2=actual["z2"],hp=actual["hp_last"],
                 **{f:sum(t[f] for t in bunch if f in t) for f in ["phase2","phase3","summon_dead"]}))
        rows.extend(bunch)
    if rows:
        table(tag+"/arrivals",rows)
    if builds:
        table(tag+"/profiles",builds)
    out=[]
    for enemy in (TEST,QUEEN,AEON):
        for subset in ("all","high","hp50"):
            g=[t for t in rows if t["last"]==enemy and (subset=="all" or
                 (t["high_screen"] if subset=="high" else t["hp"]>=50))]
            if not g:
                continue
            out.append(dict(enemy=enemy,condition=subset,n=len(g),worlds=len({t["seed"] for t in g}),
                        builds=len({t["key"] for t in g}),max_weight=max(Counter(t["seed"] for t in g).values())/len(g),
                        **{name:sum(t[name] for t in g if name in t) for name in ("win","phase2","phase3","summon_dead")},
                        **{name:avg(t[name] for t in g) for name in ("hp","hp_post","rounds","z","n") if name!="n"}))
    if out:
        table(tag+"/opponents",out)
    print(scope,"screen-high",sum(t["high_screen"] for t in builds),"physical",len(builds),len(rows),flush=True)
    print([tuple(t[k] for k in ("enemy","condition","n","worlds","phase2","phase3","win")) for t in out])


if __name__=="__main__":
    assert sys.argv[1] in ("fixed","future")
    extract(sys.argv[1])
