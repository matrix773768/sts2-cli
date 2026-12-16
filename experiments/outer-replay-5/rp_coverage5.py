"""Read-only ranks and overlap after every candidate has gone through its assigned folds."""
from rp_tables5 import *
from rp_proof5 import tracked
from rp_select3 import blind
from rp_folds5 import PANEL,HOME,STUDY
from rp_pick5 import top


def check_ranks():
    gate(90000000,False)
    plan=read(PANEL)
    registry=read_ref(read(STUDY)["study"])
    qualify,screen,confirm=[read(HOME/f"{stage}/complete.json.gz") for stage in ("qualify","screen","confirm")]
    by_arm=[]
    indexes=[]
    finalists=[]
    for p in registry["files"]:
        gate(90000000,False)
        g=tracked(p)
        assert g["method"]=="H"
        seed=str(g["seed"])
        entries=plan["roster"][seed]
        all_rows=[tracked(v) for v in g["receipts"]]
        known=blind(all_rows,g["cap"])
        seats={t["index"]:t["kind"] for t in known}
        arr=[]
        for t in all_rows:
            if t["inside"] and t.get("marks") and t["status"] in ("Victory","Death"):
                t["key"]=f'f-H-{seed}-{t["index"]:05d}'
                arr.append(t)
        scores=plan["support"][seed]
        assert len(scores)==len(arr) and set(entries)=={"H","joint","resource"}
        assert entries["H"]==[f'f-H-{seed}-{t["index"]:05d}' for t in known]
        for a in ("joint","resource"):
            assert entries[a]==top(arr,a,scores,len(known))
        mapped={t["key"]:t for t in arr}
        fixed=entries["H"][:1]
        for a,ids in entries.items():
            by_arm.append(dict(seed=seed,arm=a,size=len(arr),original_deep=sum(len(t["marks"])>1 for t in arr),
                width=len(ids),overlap=len(set(ids)&set(entries["H"])),
                fixed_included=bool(fixed and fixed[0] in ids),
                reserve_included=bool(len(fixed) and len(entries["H"])>=2 and entries["H"][1] in ids),
                fixed_confirmed=bool(fixed and fixed[0] in screen["next"][seed][a]),
                nominated_deep=sum(len(mapped[k]["marks"])>1 for k in ids),
                screened_deep=sum(len(mapped[k]["marks"])>1 for k in qualify["next"][seed][a]),
                finalist_deep=sum(len(mapped[k]["marks"])>1 for k in screen["next"][seed][a])))
        for t in arr:
            k=t["key"]
            d=dict(seed=seed,key=k,paid=t["cpu"],channel=seats.get(t["index"]),original_first=t["marks"][0]["z"],
                original_last=t["marks"][1]["z"] if len(t["marks"])==2 else None,
                nominees=[a for a,ids in entries.items() if k in ids],**scores[k])
            for a in ("joint","resource"):
                d[a+"_rank"]=1+sum((scores[o["key"]][a],-o["index"])>(scores[k][a],-t["index"]) for o in arr)
            for n,book in ((4,qualify),(16,screen),(48,confirm)):
                if k in book["results"]:
                    m=book["results"][k]["metrics"]
                    d.update({field+"_"+str(n):m[field] for field in ("first","wins","z12")})
            if k in confirm["results"]:
                finalists.append(dict(key=k,**t["public"]))
            indexes.append(d)
    table("fresh/ranks",indexes)
    table("fresh/overlap",by_arm)
    small("fresh/builds.json.gz",finalists)
    for mode in ("H","joint","resource"):
        grp=[r for r in by_arm if r["arm"]==mode]
        print(mode,[(k,sum(r[k] for r in grp)) for k in ("width","overlap","fixed_included","reserve_included",
            "nominated_deep","screened_deep","finalist_deep")])


if __name__=="__main__":
    import gc
    gc.disable()
    check_ranks()
