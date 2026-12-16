"""Same archive in all arms. All slates first, all fresh 4-key qualifications, then 16, then 48."""
from domain5 import *
from rp_design5 import DESIGN,spec,RANK
from rp_pool5 import owners,put5
from rp_select3 import blind,promote,stable
from rp_features3 import metrics
from statistics import fmean
from collections import Counter,defaultdict

PLACE=JOB/"fixed"
SLATES=PLACE/"slates.json.gz"
RULE=DESIGN/"learning.json"
PHASES=(("qualify",4,6),("screen",16,2),("confirm",48,1))


def top(rows,arm,scores,n):
    chosen=[]
    for j in range(n):
        unique=[v for v in rows if all(v["entrance"]!=w["entrance"] for w in chosen)]
        varied=[v for v in unique if all(v["mechanism"]!=w["mechanism"] for w in chosen)]
        chosen.append(max(varied or unique,key=lambda t:(scores[t["key"]][arm],-t["index"])))
    return [v["key"] for v in chosen]


def choose():
    gate(850000000)
    model_book=JOB/"learn/complete.json.gz"
    rules=read(RULE)
    assert read(model_book)["source"]==pin(RULE) and rules["source"]["rp_pick5.py"]==sha(HERE/"rp_pick5.py")
    slate={}
    entries={}
    snapshots={}
    for d,ref in zip(sorted(owners(),key=lambda d:d["meta"]["seed"]),read(model_book)["models"][:-1],strict=True):
        seed=d["meta"]["seed"]
        model=read(open_pin(ref))
        assert model["held"]==seed and seed not in model["donors"] and seed not in model["previous"]["donors"]
        rows=d["rows"]
        assert {t["key"] for t in rows}==set(model["scores"])
        original=blind(rows,d["meta"]["cap"])
        assert original==d["blind"]
        by_id={t["index"]:t["key"] for t in rows}
        n=len(original)
        entries.update({t["key"]:spec(t) for t in rows})
        slate[str(seed)]={arm:([by_id[t["index"]] for t in original] if arm=="H" else
                          top(rows,arm,model["scores"],n)) for arm in RANK}
        snapshots[str(seed)]=ref
        assert all(len(keys)==len(set(keys))==n for keys in slate[str(seed)].values())
        assert n==(3 if seed==2035923168 else 6)
    assert len(slate)==25 and sorted(map(int,slate))==rules["seeds"]
    print("qualifying",sum(len(set(k for row in a.values() for k in row)) for a in slate.values()),flush=True)
    print(put5(SLATES,dict(at=now().isoformat(),rules=pin(RULE),models=snapshots,slate=slate,entries=entries)),flush=True)


def book(folder,slate,values,n):
    used=Counter()
    for s,arms in slate.items():
        for arm,keys in arms.items():
            used.update(keys)
    physical=sum(n for k in used)
    logical=sum(n*used[k] for k in used)
    assert set(used)==set(values)
    # Index all physical references exactly once, retain per-arm stand-alone costs.
    totals={}
    for arm in RANK:
        counts=Counter()
        for g in slate.values():
            for k in g[arm]:
                counts.update(values[k]["cost"])
        totals[arm]=counts
    assert logical==sum(c["chains"] for c in totals.values())
    return dict(physical=physical,logical=logical,uses=used,standalone=totals)


def phase(name,n,width,original,prior,workers,executor,tag):
    from rp_batch5 import collect,run_chains
    base=PLACE/name
    out=base/"complete.json.gz"
    chosen=read(prior)["slate" if name=="qualify" else "next"]
    assert all(len(ks)==(3 if width==6 and int(s)==2035923168 else width)
               for s,g in chosen.items() for ks in g.values())
    ordered=sorted({k for g in chosen.values() for ids in g.values() for k in ids},key=lambda k:sig([name,k]))
    plan=dict(slate=chosen,tag=tag,n=n,prior=pin(prior),entries=ordered)
    lock=base/"plan.json.gz"
    if not lock.exists():
        put5(lock,plan)
    assert plan==read(lock)
    if out.exists():
        assert read(out)["lock"]==pin(lock)
        return out
    tasks=[(base/"runs",original["entries"][k],tag,range(i,i+4)) for i in range(0,n,4) for k in ordered]
    print(name,len(ordered),len(tasks),now(),flush=True)
    refs=collect(run_chains,tasks,workers,"fixed-"+name,executor,new_search=True)
    table=defaultdict(list)
    for task,group in zip(tasks,refs,strict=True):
        table[task[1]["key"]].extend(group)
    values={}
    for key,rr in table.items():
        d=[read(open_pin(r)) for r in rr]
        assert [t["index"] for t in d]==list(range(n))
        assert all(t["tag"]==tag and t["origin"]==original["entries"][key]["ref"] for t in d)
        values[key]=dict(metrics=metrics(d),refs=rr,cost=dict(chains=n,cpu=sum(t["cpu"] for t in d),
            proof=sum(t["proof"] for t in d),bytes=sum(t["ref"]["bytes"] for t in d),
            fights=sum(len(t["bouts"]) for t in d),transitions=sum(t["profile"]["transitions"] for t in d)))
    accounting=book(base,chosen,values,n)
    nxt=defaultdict(dict)
    for s,g in chosen.items():
        for arm,keys in g.items():
            by_i={original["entries"][k]["index"]:k for k in keys}
            ids=promote({i:values[k]["metrics"] for i,k in by_i.items()},2 if name=="qualify" else 1)
            nxt[s][arm]=[by_i[i] for i in ids]
    print(name,accounting["physical"],accounting["logical"],flush=True)
    print(put5(out,dict(lock=pin(lock),results=values,next=dict(nxt),cost=accounting)),flush=True)
    return out


def execute(workers):
    from rp_batch5 import ProcessPoolExecutor
    gate(2000000000)
    verify_backend()
    if not SLATES.exists():
        choose()
    source=read(SLATES)
    prior=SLATES
    assert source["rules"]==pin(RULE)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for (name,n,width),tag in zip(PHASES,read(RULE)["tags"],strict=True):
            prior=phase(name,n,width,source,prior,workers,pool,tag)
    print(pin(prior),flush=True)


def delivery():
    original=read(SLATES)
    screen=read(PLACE/"screen/complete.json.gz")
    confirm=read(PLACE/"confirm/complete.json.gz")
    rows=[]
    for s,g in sorted(screen["next"].items()):
        for arm,ids in g.items():
            k,=ids
            a,b=[fold["results"][k]["metrics"] for fold in (screen,confirm)]
            rows.append(dict(seed=int(s),arm=arm,id=k,width=len(original["slate"][s][arm]),stable=int(stable(a,b)),
                             screen=a["wins"],**b))
    return rows


if __name__=="__main__":
    execute(int(sys.argv[1]))
