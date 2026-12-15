"""Separate original outcomes, discovery trials, refreshes and matched diagnostic transitions."""
from collections import Counter,defaultdict
from rp_features3 import metrics,mean,digest
from rp_summary3 import distribution,interval

FIELDS=("p1","z1","p12","z12","carry")


def steps(parent,child):
    def compare(name):
        a=Counter(digest(t) for t in parent["public"][name])
        b=Counter(digest(t) for t in child["public"][name])
        return [sum((a-b).values()),sum((b-a).values())]
    return dict(cards=compare("cards"),counters=compare("counters"),potions=compare("potions"),
                hp=child["public"]["hp"]-parent["public"]["hp"],
                max_hp=child["public"]["cap"]-parent["public"]["cap"],
                mechanism=child["mechanism"]!=parent["mechanism"])


def pairs(a,b):
    def index(rows):
        return {(v["tag"],v["index"],v["key"],v["actor"]):v for v in rows}
    x=index(a)
    y=index(b)
    common=sorted(x.keys()&y.keys())
    if not common:
        return None
    before=metrics([x[k] for k in common])
    after=metrics([y[k] for k in common])
    return dict(n=len(common),p1=dict(Counter(str(int(len(x[k]["bouts"])==2))+str(int(len(y[k]["bouts"])==2)) for k in common)),
                p12=dict(Counter(str(int(x[k]["win"]))+str(int(y[k]["win"])) for k in common)),
                delta={k:after[k]-before[k] for k in FIELDS})


def panel(owners):
    table={}
    for label,src in owners.items():
        if src["meta"]["method"]!="R":
            continue
        rows=src["rows"]
        assays=defaultdict(list)
        used=defaultdict(list)
        for d in rows:
            if not d["inside"]:
                continue
            f=d.get("feedback")
            if f and f["changed_parent"]:
                used[d["origin"]].append(d["index"])
            if d["assay"] and d["end"]<=src["meta"]["cap"]:
                t=d["assay"]
                assays[t["owner"]].extend(t["rows"])
        labels=[]
        edges=[]
        estimates={i:metrics(values) for i,values in assays.items()}
        for i,t in enumerate(rows):
            if not t["inside"] or not t.get("marks"):
                continue
            q=estimates.get(i)
            predecessor=t["origin"]
            labels.append(dict(index=i,origin=predecessor,original=t["status"],marks=len(t["marks"]),
                   exposure="measured" if q else "unknown",entry=t["entrance"],group=t["full_features"],
                   labels=q,sources=t["kinds"],redirected_children=used.get(i,[])))
            if t["source"]!="evolve" or not q or predecessor not in estimates:
                continue
            p=estimates[predecessor]
            delta={k:q[k]-p[k] for k in FIELDS}
            edges.append(dict(parent=predecessor,child=i,before=p,after=q,delta=delta,
                matched=pairs(assays[predecessor],assays[i]),
                change=steps(rows[predecessor],t),regression=t["lineage"]["regress"],
                redirected=t["feedback"]["changed_parent"],parent_result=rows[predecessor]["status"],
                direction="rise" if delta["z1"]>=.05 else "fall" if delta["z1"]<=-.05 else "flat",
                opposite=bool(q["first"] and p["first"] and delta["z1"]*(q["z2"]-p["z2"])<0)))
        table[label]=dict(labels=labels,edges=edges)
    return table


def stages(groups):
    table={}
    for data in groups:
        for label,detail in data["cohort"]["entries"].items():
            obs=data["folds"]["stages"][label]
            records={v["entry"]["index"]:v for v in obs.values()}
            keys=detail["keys"]
            summaries={name:dict(index=i,score=records[i]["metrics"]) for name,i in keys.items()}
            contrasts={}
            for x,y in [("entry","fixed-mid"),("entry","fixed-end"),("fixed-mid","fixed-end"),
                        ("entry","paid-end"),("paid-mid","paid-end"),("fixed-end","paid-end"),("parent","child")]:
                if x in keys and y in keys:
                    a,b=records[keys[x]],records[keys[y]]
                    contrasts[x+" to "+y]=pairs(a["rows"],b["rows"])
            table[label]=dict(results=summaries,contrasts=contrasts)
    by_arm={}
    for arm in ("R","H"):
        trials=[t["contrasts"] for k,t in table.items() if k.startswith(arm+"-")]
        by_arm[arm]={k:{s:interval([t[k]["delta"][s] for t in trials if k in t]) for s in FIELDS}
                      for k in sorted(set().union(*(set(t) for t in trials)))}
    return dict(owners=table,arms=by_arm)


def branch(data):
    table=data["folds"]["branch"]["case"]
    roles=data["cohort"]["labels"]
    specs=data["cohort"]["entries"]["case"]["candidates"]
    entries={x:table[y["key"]] for x,y in zip(roles,specs,strict=True)}
    report={}
    for name,case in entries.items():
        hit=[r for r in case["rows"] if len(r["bouts"])==2]
        hp=[r["bouts"][1]["mark"]["hp"] for r in hit]
        report[name]=dict(metrics=case["metrics"],entry=case["entry"],hp=distribution(hp),
            victory_hp=[r["bouts"][1]["mark"]["hp"] for r in hit if r["win"]],
            potions=dict(Counter(str(len(r["bouts"][1]["entry"]["potions"])) for r in hit)),
            first_drinks=sum(r["bouts"][0]["drink"] for r in case["rows"]))
    tests={n:pairs(entries[n]["rows"],entries["child"]["rows"]) for n in ("parent","masked","H finalist")}
    return dict(roles=report,versus_child=tests)


def lineage(groups,owners):
    table={}
    for group in groups:
        for label,meta in group["cohort"]["entries"].items():
            scores={v["entry"]["index"]:v for v in group["folds"]["diagnostic"][label].values()}
            rows=owners[label]["rows"]
            items=[]
            prev=None
            for i in meta["path"]:
                d=rows[i]
                item=dict(index=i,parent=d["origin"],source=d["source"],back=d["back"],original=d["status"],
                     redirect=bool((d.get("feedback") or {}).get("changed_parent")),depth=d["lineage"]["depth"],
                     dip=d["lineage"]["regress"],measured=None)
                if i in scores:
                    item["measured"]=scores[i]["metrics"]
                    if prev is not None:
                        item.update(reference=prev,changes=steps(rows[prev],d),
                                    paired=pairs(scores[prev]["rows"],scores[i]["rows"]))
                    prev=i
                items.append(item)
            table[label]=items
    return table


if __name__=="__main__":
    from domain3 import HERE,read,sys
    from rp_publish3 import write,phases
    def cohort(group):
        return read(HERE/f"results/chains/{group}.json.gz")
    for tag in sys.argv[1:]:
        if tag=="branch":
            write("learning/branch.json",branch(cohort("branch-pilotA")))
            continue
        owners={p.name.split(".")[0]:read(p) for p in sorted((HERE/"results"/tag/"owners").glob("*.json.gz"))}
        transitions=panel(owners)
        write(f"learning/{tag}-supervision.json.gz",transitions)
        views=stages([cohort(f"stages-{tag}-{p}") for p in phases(tag)])
        write(f"learning/{tag}-growth.json.gz",views)
        if tag=="main":
            write("learning/lineage.json",lineage([cohort("descent-main-"+p) for p in phases(tag)],owners))
        print(tag,sum(len(v["labels"]) for v in transitions.values()),sum(len(v["edges"]) for v in transitions.values()))
