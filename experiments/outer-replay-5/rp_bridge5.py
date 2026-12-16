"""Post-primary completion of the pre-existing 48-key panel for all parent/cold controls.
Same worlds and same keys. Never enters training, promotion, or headline gate calculations.
"""
from rp_tables5 import *
from rp_proof5 import chain,tracked,INDEX,metrics
from rp_batch5 import run_chains,collect
from rp_pool5 import put5
from rp_points5 import POINTS,BRANCH

ROOT=JOB/"companion"
PLAN=ROOT/"assignment.json.gz"
OUT=ROOT/"complete.json.gz"
FOLD=BRANCH/"confirm/complete.json.gz"
EARLY=BRANCH/"refresh/complete.json.gz"
ROLES=("old","X0","Y0","X","Y")
PAIRS=(("X0","old"),("Y0","old"),("X","X0"),("Y","Y0"),("X","old"),("Y","old"),("Y","X"),("Y0","X0"))


def plan():
    gate(1400000000)
    held=read(POINTS)["params"]["hold"]
    orig=read_ref(read(FOLD)["plan"])["mapping"]
    controls=read_ref(read(EARLY)["plan"])["mapping"]
    assert set(held)==set(orig) and len(held)==12
    groups={}
    extra={}
    for name in held:
        x=controls[name]
        assert all(x[t]==orig[name][t] for t in ("X","Y"))
        assert set(x)==set(ROLES)
        groups[name]=x
        existing={s["key"]:s for a in orig[name].values() for s in a}
        for arm in ROLES:
            assert len(x[arm])<=1
            for entry in x[arm]:
                k=entry["key"]
                if k in existing:
                    assert entry==existing[k]
                else:
                    assert k.startswith(name+"-")
                    assert extra.setdefault(k,entry)==entry
    assert len(extra)==25 and len(set(g["old"][0]["seed"] for g in groups.values()))==12
    assert 25*48*5.5/1.6+630<(CUTOFF-now()).total_seconds()
    reg=dict(time=now().isoformat(),earlier=pin(EARLY),panel=pin(FOLD),subjects=pin(POINTS),
             reason="post-primary follow-up: distinguish loss of the archived or cold solution from a positive mutation",
             design="no re-selection, all assigned hold nodes, same existing test keys and group; 0 delivery only if unreached",
             n=48,groups=groups,extra=extra,code=sha(HERE/"rp_bridge5.py"),workers=4,
             cpu_estimate=6600,bytes_reserved=1400000000,independent_panel=False)
    print(put5(PLAN,reg),flush=True)


def run():
    verify_backend()
    gate(1400000000)
    book=read(PLAN)
    assert book["panel"]==pin(FOLD) and book["earlier"]==pin(EARLY) and book["code"]==sha(HERE/"rp_bridge5.py")
    jobs=[(ROOT/"runs",v,"rp5-confirm-"+k[:7],range(j,j+4))
            for j in range(0,48,4) for k,v in sorted(book["extra"].items())]
    assert len(jobs)==300
    done=collect(run_chains,jobs,book["workers"],"growth-controls",new_search=True)
    scored=defaultdict(list)
    for job,refs in zip(jobs,done,strict=True):
        scored[job[1]["key"]].extend(refs)
    assert set(scored)==set(book["extra"])
    print(put5(OUT,dict(plan=pin(PLAN),receipts=dict(scored))))


def report():
    import gc
    gc.disable()
    gate(160000000,False)
    book=read(PLAN)
    assert pin(PLAN)==read(OUT)["plan"] and book["panel"]==pin(FOLD)
    base=read(FOLD)["scores"]
    extra=read(OUT)["receipts"]
    early=read(EARLY)["scores"]
    q=Counter()
    seen=set()
    scored={}
    for k,refs in extra.items():
        gate(100000000,False)
        rows=[chain(q,p,seen) for p in refs]
        assert [r["index"] for r in rows]==list(range(48))
        assert all(r["origin"]==book["extra"][k]["ref"] and r["tag"]=="rp5-confirm-"+k[:7] for r in rows)
        scored[k]=metrics(rows)
    assert q["n"]==1200 and not set(base)&set(scored)
    combined={k:v["metrics"] for k,v in base.items()}|scored
    measures=[]
    delta_rows=[]
    for name,roles in sorted(book["groups"].items()):
        seed=roles["old"][0]["seed"]
        matrix={}
        keys={}
        for role in ROLES:
            k=roles[role][0]["key"] if roles[role] else None
            keys[role]=k
            row=dict(name=name,seed=seed,arm=role,source=k,delivered=bool(k),new_sample=(k in scored))
            for n,m in ((24,early[k]["metrics"] if k else None),(48,combined[k] if k else None)):
                if k:
                    assert m["n"]==n
                for field in ("p1","p12","z12","z1","first","wins"):
                    row[field+"_"+str(n)]=m[field] if k else 0.
            measures.append(row)
            matrix[role]=row
        for a,b in PAIRS:
            diff={k:matrix[a][k]-matrix[b][k] for k in matrix[a] if k.endswith(("_24","_48"))}
            delta_rows.append(dict(seed=seed,name=name,pair=a+"-"+b,identical=bool(keys[a] and keys[a]==keys[b]),
                       both=bool(keys[a] and keys[b]),**diff))
    summary=[]
    for a,b in PAIRS:
        key=a+"-"+b
        group=[r for r in delta_rows if r["pair"]==key]
        summary.extend(trend(group,("z12_24","z12_48","p12_48","p1_48","z1_48"),pair=key))
    table("growth/controls",measures)
    table("growth/controls_delta",delta_rows)
    table("growth/controls_summary",summary)
    dest=INDEX/"companion.json.gz"
    if not dest.exists():
        print(put5(dest,dict(groups={"companion-controls":q},pins=[pin(PLAN),pin(OUT)],
               code=sha(HERE/"rp_bridge5.py"),at=now().isoformat())))
    print([(r["pair"],r["mean"],r["pos"],r["neg"]) for r in summary if r["metric"]=="z12_48"],flush=True)


if __name__=="__main__":
    {"lock":plan,"run":run,"report":report}[sys.argv[1]]()
