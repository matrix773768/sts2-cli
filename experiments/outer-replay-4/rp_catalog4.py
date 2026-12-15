"""Rebuild old qualification slates without opening screen or confirmation results."""
from collections import defaultdict,Counter
from rp_features3 import digest,structure,metrics
from rp_select3 import blind


def catalog(owners):
    totals=Counter()
    table={}
    for key,t in sorted(owners.items()):
        assert key.startswith("H-")
        rows=t["rows"]
        grouped=defaultdict(list)
        for d in rows:
            if d["inside"] and d.get("marks"):
                assert d["status"]=="Death" and d["arm"]=="H"
                assert digest(d["public"])==d["full_features"] and structure(d["public"])==d["mechanism"]
                grouped[d["mechanism"]].append(d["index"])
        chosen=blind(rows,t["meta"]["cap"])
        covered={z["mechanism"] for z in chosen}
        late={m for m,ids in grouped.items() if any(len(rows[j]["marks"])==2 for j in ids)}
        missing=sorted(set(grouped)-covered,key=lambda m:digest(["REPLAY4/omission1",key,m]))
        items=[]
        for m in missing[:4]:
            i=min(grouped[m],key=lambda j:digest(["rp4/sample",key,m,j]))
            items.append(dict(index=i,key=m,eligible=len(missing),probability=min(1,4/len(missing))/len(grouped[m])))
        stats=dict(n=sum(map(len,grouped.values())),groups=len(grouped),covered=len(covered),
                   late=len(late),miss=len(late-covered),sample=len(items))
        totals.update(stats)
        table[key]=dict(stats=stats,original=[v["index"] for v in chosen],omitted=items)
    assert totals==dict(n=1851,groups=1753,covered=63,late=203,miss=188,sample=40)
    return dict(worlds=table,totals=dict(totals))


def records(s):
    return [(g,x) for g,t in s.items() for x in t["rows"] if x.get("marks") and x["inside"]]


def discovery(owners):
    result={}
    for name,t in sorted(owners.items()):
        assert name.startswith("R-")
        samples=defaultdict(list)
        for row in t["rows"]:
            if row["assay"] and row["end"]<=t["meta"]["cap"]:
                q=row["assay"]
                d=t["rows"][q["owner"]]
                assert d["index"]==q["owner"]<=row["index"]
                for r in q["rows"]:
                    assert r["tag"]=="rp3-search-main" and r["origin"]==d["file"] and r["before"]==d["state"]
                    samples[d["index"]].append(r)
        for k,v in samples.items():
            result[(name,k)]=metrics(v)
    assert len(result)==603 and sum(v["n"] for v in result.values())==1496
    return result
