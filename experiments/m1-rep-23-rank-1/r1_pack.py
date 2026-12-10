"""Merge verified labels by native room and independently sampled condition key."""
from argparse import ArgumentParser
from collections import Counter
from time import perf_counter

import numpy as np

from r1_entry import ROOT, output, pin, read, save
from r1_plan import conditions, TIERS
from r1_recovery import accepted
from r1_model import BOSSES, SCHEMA
from rank_inventory import read_gzip
from rank_model import context
from bv_features import Codec

ARRAYS=("ids","group","tags","nums","rt","rn","res")
STATS=("Y","death","potions","actions","L")


def completed(root, names, role, plan):
    records,files,seals={},[],[]
    for name in names:
        folder=root/name
        intake=accepted(folder,plan)
        if intake is not None:
            assert role=="train"
            files.append(pin(folder/"recovery.json"))
            for r in intake:
                records[r["index"],r["role"]]=r
            continue
        config=read(folder/"config.json")
        assert config["plan"]==plan
        if role=="confirm":
            assert config["seal"]
            seals.append(config["seal"])
        jobs=[read(p) for p in (folder/"jobs").glob("*.json")]
        assert jobs and all(j["active_after"]==0 for j in jobs)
        manifest=folder/"result.json"
        if manifest.is_file():
            raw=read(manifest)["accepted"]
            files.append(pin(manifest))
        else:
            raw=[read(p) for p in (folder/"progress").glob("*.json")]
            files.extend(pin(p) for p in (folder/"progress").glob("*.json"))
            staged={(r["role"],r["index"]):r for r in raw}
            raw=[]
            closed=set()
            for task in config["selected"]:
                part,i=task["role"],task["index"]
                if part in closed:
                    continue
                if (part,i) not in staged:
                    closed.add(part)
                else:
                    raw.append(staged[part,i])
        for r in raw:
            if r["valid"] and (r["role"].startswith("train") if role=="train" else r["role"]==role):
                key=(r["index"],r["role"])
                assert key not in records or records[key]["menu"]==r["menu"]
                records[key]=r
    assert not seals or all(seal==seals[0] for seal in seals)
    return records,files,seals[0] if seals else None


def assure(row, expected, src, alternatives):
    r=row["root"]
    menu=row["menu"]
    assert row["valid"] and row["proof"]==expected["proof"] and menu["id"]==expected["id"]
    assert r["source"]==src and r["alternatives"]==alternatives
    planned=list(conditions(menu,src,r["pool"],row["role"]))
    assert len(row["scenarios"])==len(planned)
    for active,trial in zip(row["scenarios"],planned,strict=True):
        assert active["scenario"] in trial and len(active["options"])==4
    return row["scenarios"]


def aggregates(rows,src,folds):
    totals=np.zeros((folds,3,4,len(STATS)),dtype=np.float64)
    counts=np.zeros((folds,3),dtype=np.int32)
    seen=set()
    for record in rows:
        s=record["scenario"]
        i=TIERS.index(s["tier"])
        f=s["fold"] if folds==2 else 0
        assert s["key"] not in seen and s["mode"]=="full"
        seen.add(s["key"])
        assert all(o["h"]==src["max"] and o["L"]==o["h"]-o["Y"] and "technical" not in o for o in record["options"])
        totals[f,i]+=np.array([[o[x] for x in STATS] for o in record["options"]])
        counts[f,i]+=1
    np.divide(totals,counts[:,:,None,None],out=totals,where=counts[:,:,None,None]>0)
    return totals,counts


def eligible(roots, records, role, probe=False):
    if role=="train":
        return [r for r in roots if not probe or (r["index"],"train1") in records]
    expected=Counter(r["stratum"] for r in roots if not r["reserve"])
    used=Counter()
    out=[]
    for r in roots:
        if (r["index"],role) in records and used[r["stratum"]]<expected[r["stratum"]]:
            out.append(r)
            used[r["stratum"]]+=1
    return out


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("plan")
    cli.add_argument("role",choices=("train","dev","confirm"))
    cli.add_argument("runs",nargs="+")
    cli.add_argument("--probe",action="store_true")
    args=cli.parse_args()
    start=perf_counter()
    assert not args.probe or args.role=="train"
    plan=ROOT/args.plan/"plan.json"
    plan_ref=pin(plan)
    panel=read(plan)
    records,files,seal=completed(ROOT,args.runs,args.role,plan_ref)
    codec=Codec()
    indices,contexts,bosses,stats,counts,bxl,rows=([] for _ in range(7))
    folds=1 if args.role=="train" else 2
    roots=eligible(panel["sources"][args.role],records,args.role,args.probe)
    for entry in roots:
        i=entry["index"]
        menu=entry["menu"]
        if args.role=="train":
            old=read_gzip(entry["old"])
            assert old["menu"]==menu and old["valid_full"]
            src,alternatives=(old[k] for k in ("source","alternatives"))
            parts=[r for r in old["scenarios"] if r["scenario"]["mode"]=="full"]
            assert len(parts)==8
            reused=entry["old"]
            provenance=[]
            for role in ("train1","train2","train3"):
                if (i,role) not in records:
                    continue
                r=records[i,role]
                new=read_gzip(r["menu"])
                parts.extend(assure(new,r,src,alternatives))
                provenance.append(dict(role=role,label=r["menu"],proof=r["proof"]))
        else:
            r=records[i,args.role]
            current=read_gzip(r["menu"])
            src,alternatives=(current["root"][x] for x in ("source","alternatives"))
            parts=assure(current,r,src,alternatives)
            reused=None
            provenance=[dict(role=args.role,label=r["menu"],proof=r["proof"])]
        measured,dose=aggregates(parts,src,folds)
        assert (dose[:,:2]>0).all()
        stats.append(measured)
        counts.append(dose)
        indices.append([codec.add_build(c) for c in alternatives])
        contexts.extend(context(c,c["max"]) for c in alternatives)
        bosses.extend([BOSSES.index(src["boss"])]*4)
        bxl.append(menu["bxl"])
        facts=[c if c else None for c in menu["cards"]]
        rows.append(dict(index=i,id=menu["id"],seed=menu["seed"],coverage=entry["coverage"],floor=menu["floor"],
             act=menu["act"],boss=src["boss"],max_hp=src["max"],bxl=menu["bxl"],cards=facts,
             permanent_cards=[c["kind"] for c in src["deck"]],
             defense=menu["defense"],dose=dose.tolist(),previous=reused,previous_proof=entry.get("old_proof"),
             assessments=provenance))
    assert rows and (args.probe or args.role!="train" or len(rows)==1022)
    stats=np.array(stats,dtype=np.float32)
    counts=np.array(counts)
    path=output()/"panel.npz"
    np.savez_compressed(path,**dict(zip(ARRAYS,codec.build_arrays(),strict=True)),
          context=np.array(contexts,dtype=np.float32),boss=bosses,indices=np.array(indices,dtype=np.int32),
          hp=stats[...,0],win=np.where(counts[:,:,2,None]>0,1-stats[:,:,2,:,1],0).astype(np.float32),
          mask=(counts.sum(1)>0).astype(np.float32),stats=stats,dose=counts,bxl=bxl)
    index=output()/"index.json.gz"
    save(index,rows)
    med=Counter("/".join(map(str,d)) for d in counts.sum(1))
    expected={"dev":48,"confirm":64}.get(args.role,1022)
    save(output()/"result.json",dict(role=args.role,schema=SCHEMA,plan=plan_ref,records=files,
         panel=pin(path),index=pin(index),valid=len(rows),expected=expected,weight_seal=seal,
        complete=len(rows)==expected,representative_probe=args.probe,
        verified_conditions=counts.sum((0,1)).tolist(), menu_doses=dict(med),
        distinct_ancestors=len({r["seed"] for r in rows}),elapsed=perf_counter()-start))
    print(args.role,"packed",len(rows),"menu doses",dict(med),flush=True)


if __name__=="__main__":
    main()
