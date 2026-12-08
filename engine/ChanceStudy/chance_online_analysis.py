"""Pair the original intervention and the preselected extended cost control by entrance."""
from collections import Counter
from statistics import fmean

from chance_analyze import clustered
from chance_design import room
from chance_paths import OUT, open_pin, read, save


def accepted(refs):
    valid={}
    for ref in refs:
        row=read(open_pin(ref))
        if "error" in row or not all(x["verified"] for x in row["values"].values()):
            continue
        key=row["entry"]["key"]
        assert key not in valid
        valid[key]=row
    return valid


def compare(rows, challenger, control):
    games=[(a["entry"]["job"]["seed"],a["values"][challenger],b["values"][control]) for a,b in rows]
    return dict(n=len(games),gain=clustered([(seed,x["hp"]-y["hp"]) for seed,x,y in games]),
                rescued=sum(x["win"] and not y["win"] for _,x,y in games),
                added=sum(y["win"] and not x["win"] for _,x,y in games),
                potion_difference=fmean([x["potions"]-y["potions"] for _,x,y in games]) if games else None,
                challenge_s=sum(x["wall_s"] for _,x,_ in games),
                control_s=sum(y["wall_s"] for _,_,y in games))


def analysis():
    original=read(OUT/"online.json")
    base=accepted(original["files"])
    more_file=OUT/"extended-cost.json"
    comp=None
    if more_file.exists():
        extension=read(more_file)
        controls=accepted(extension["fights"])
        control=extension["arm"]
        joined=[]
        for k in sorted(base.keys() & controls.keys()):
            a,b=base[k],controls[k]
            assert a["entry"]==b["entry"]
            assert a["values"]["O96"]["actions"]==b["values"]["O96"]["actions"]
            assert a["values"]["O96"]["hp"]==b["values"]["O96"]["hp"]
            joined.append((a,b))
        strata={"all":joined,"Hard":[(a,b) for a,b in joined if room(a["entry"]["job"])!="Ordinary"]}
        for name in ("Ordinary","Elite","Boss"):
            strata[name]=[(a,b) for a,b in joined if room(a["entry"]["job"])==name]
        comp=dict(arm=control,compared={name:compare(rows,"CHANCE",control) for name,rows in strata.items()},
                  versus_o96={name:compare([(b,b) for _,b in rows],control,"O96") for name,rows in strata.items()},
                  same_baseline_trace=len(joined),
                  total_normalized_cost=(sum(b["values"][control]["wall_s"] for _,b in joined)/
                                         sum(b["values"]["O96"]["wall_s"] for _,b in joined))/
                                         (sum(a["values"]["CHANCE"]["wall_s"] for a,_ in joined)/
                                         sum(a["values"]["O96"]["wall_s"] for a,_ in joined)) if joined else None)
    hard=[(a,a) for a in base.values() if room(a["entry"]["job"])!="Ordinary"]
    arms=list(original["result"]["summary"])
    hard_stats={k:compare(hard,k,"O96") for k in arms}
    quotes=[q for row in base.values() for q in row["values"]["CHANCE"]["receipts"]]
    mechanisms=Counter(q.get("mechanism","error") for q in quotes)
    applied=Counter(q["mechanism"] for q in quotes if q["applied"])
    summary=dict(hard=hard_stats,mechanism_queries=mechanisms,mechanism_applied=applied,
                 sample_verification=Counter("verified" if s.get("verified") else "failed"
                                             for q in quotes for s in q["samples"]),
                 actual_proof=len(base)*len(arms),ordinary=original["result"]["summary"]["CHANCE"].get("Ordinary"),
                 extended_cost=comp)
    save(OUT/"online-analysis.json",summary)
    print("online",len(base),hard_stats["CHANCE"],"extended comparator",comp["same_baseline_trace"] if comp else 0)


if __name__=="__main__":
    analysis()
