"""Audit adjacent third-act measurements. A segment may have one or two measured enemies."""
from collections import defaultdict
from rp_findings import growth


def segments(waves):
    for batch,panel in sorted(waves.items()):
        states={(s["case"],s["floor"]):s for s in panel["groups"]}
        assert len(states)==len(panel["groups"])
        for entry in growth(panel["groups"]):
            case=entry["case"]
            left,right=(states[case,entry[k]] for k in ("begin","end"))
            assert right["point"]==left["point"]+1 and left["seed"]==right["seed"]
            def outcome(s):
                rows=[m["label"] for m in s["marks"] if m["label"]["stage"]==entry["stage"]]
                assert len(rows)==entry["n"]==len({t["index"] for t in rows})
                assert all(t["enemy"]==entry["enemy"] and t["hp"]=="full" for t in rows)
                return sum(t["win"] for t in rows)
            yield dict(batch=batch,path=panel["plan_detail"]["cases"][case]["ref"]["path"],
                **{k:(" | ".join(v) if isinstance(v,list) else v) for k,v in entry.items()},
                wins_before=outcome(left),wins_after=outcome(right),
                max_before=left["max"],max_after=right["max"],
                hp_before=left["hp"],hp_after=right["hp"])


def screen(rows,cutoff=.20):
    # Exploratory filter picked after looking at the cases. No use for search or model fitting.
    pairs=defaultdict(list)
    for t in rows:
        pairs[t["batch"],t["case"],t["begin"],t["end"]].append(t["delta"])
    both=[a for a in pairs.values() if len(a)==2]
    result=dict(worlds=len({t["seed"] for t in rows}),paths=len({t["path"] for t in rows}),
                segments=len(pairs),comparisons=len(rows),paired=len(both),
                opposite=sum(x*y<0 for x,y in both),cutoff=cutoff)
    for name,sign in (("positive",1),("negative",-1)):
        chosen=[r for r in rows if r["delta"]*sign>=cutoff]
        result[name]=dict(comparisons=len(chosen),worlds=len({t["seed"] for t in chosen}),
            unanimous=sum(r[name]==r["n"] for r in chosen),
            pairs=len({(r["path"],r["begin"]) for r in chosen}),
            wins_unchanged=sum(r["wins_before"]==r["wins_after"] for r in chosen))
    return result
