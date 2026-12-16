"""Post-decision diagnostics only. The comparison set is the union of final tested representatives."""
from rp_tables5 import *
from rp_pick5 import PLACE,SLATES,RULE
from rp_select3 import stable

def report():
    gate(200000000,False)
    lock=sha(RESULTS/"selection/gate.json")
    slates=read(SLATES)["slate"]
    a,b,c=[read(PLACE/k/"complete.json.gz") for k in ("qualify","screen","confirm")]
    entries=[]
    losses=[]
    gaps=[]
    chosen=[]
    for seed,own in sorted(slates.items()):
        gate(200000000,False)
        s=int(seed)
        d=read(JOB/f"population/{s}.json.gz")
        by={r["key"]:r for r in d["rows"]}
        first,last=d["meta"]["first"],d["meta"]["second"]
        scores=read(JOB/f"learn/models/{seed}.json.gz")
        assert s==scores["held"] and s not in scores["donors"]
        winners={arm:ks[0] for arm,ks in b["next"][seed].items()}
        options=sorted(set(winners.values()))
        if not last:
            for k in options:
                if c["results"][k]["metrics"]["first"]:
                    for p in c["results"][k]["refs"]:
                        fights=read_ref(p)["bouts"]
                        if len(fights)==2:
                            last=fights[-1]["mark"]["enemy"]
                            break
                    break
        def measure(k):
            return c["results"][k]["metrics"]
        best=max(options,key=lambda k:(measure(k)["wins"],measure(k)["z12"],measure(k)["p1"],-by[k]["index"]))
        full=len(own["H"])==6
        for k in options:
            pub=by[k]["public"]
            y=measure(k)
            x=b["results"][k]["metrics"]
            source=scores["scores"][k]
            entry=dict(seed=s,key=k,full=full,first_enemy=first,last_enemy=last,
                 represented=[arm for arm,v in winners.items() if v==k],best=k==best,screen=x["wins"],
                 p1_screen=x["p1"],z12_screen=x["z12"],robust=stable(x,y),
                 first_qualification=a["results"][k]["metrics"]["p1"],
                 **{field:y[field] for field in ("n","first","wins","z1","p1","z12","p12","z2","hp_last","carry")},
                 hp=pub["hp"],cap=pub["cap"],tail=pub["tail"],fairy=pub["fairy"],potions=pub["potions"],
                 **{t:source[t] for t in ("V4","joint","resource","single")})
            entries.append(entry)
            chosen.append(dict(key=k,**pub))
        for arm,k in winners.items():
            miss="kept" if best==k else "screen" if best in a["next"][seed][arm] else "qualify" if best in own[arm] else "slate"
            moves={field:measure(best)[field]-measure(k)[field] for field in ("wins","z12","p12","p1")}
            losses.append(dict(seed=s,full=full,arm=arm,chosen=k,reference=best,reference_wins=measure(best)["wins"],
                   options=len(options),miss=miss,selected_first=own[arm][0]==k,**moves))
        for base in ("H","resource","V4","single"):
            x,y=measure(winners[base]),measure(winners["joint"])
            comparable=x["first"]*y["first"]>0
            change=y["z12"]-x["z12"]
            source=(y["p1"]-x["p1"])*(y["z2"]+x["z2"])/2 if comparable else None
            finish=(y["z2"]-x["z2"])*(y["p1"]+x["p1"])/2 if comparable else None
            if comparable:
                assert abs(source+finish-change)<1e-10
            gaps.append(dict(seed=s,full=full,base=base,first=first,last=last,both=comparable,
                             changed=winners["joint"]!=winners[base],p1=y["p1"]-x["p1"],
                             p12=y["p12"]-x["p12"],z12=change,via_first=source,via_last=finish))
    assert len(entries)==len(c["results"]) and lock==sha(RESULTS/"selection/gate.json")
    table("selection/representatives",entries)
    small("selection/builds.json.gz",chosen)
    table("selection/misses",losses)
    table("selection/decomposition",gaps)
    print("representatives",len(entries),sum(r["first"] for r in entries),sum(r["wins"] for r in entries))
    print("tested winners",[(r["key"],r["wins"],r["represented"]) for r in entries if r["wins"]],flush=True)
    print(Counter((r["arm"],r["miss"]) for r in losses if r["full"] and r["wins"]>0))


if __name__=="__main__":
    report()
