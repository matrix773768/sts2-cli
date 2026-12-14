"""Ancestor-paired, two-way cross-fitted evaluation of frozen policies."""
from collections import defaultdict
from pathlib import Path
import gzip
import os
import sys
import orjson
import numpy as np

HERE=Path(__file__).resolve().parent
RUN=os.environ.get("OS0_RUN","study01")
if not __debug__ or not RUN.isalnum():
    raise RuntimeError("require assertions and an alphanumeric study id")
ROOT=HERE.parents[2]/"sts2-assets/experiment-logs/outer-search-0"/RUN


def data(path):
    raw=path.read_bytes()
    return orjson.loads(gzip.decompress(raw) if path.suffix==".gz" else raw)


def write(path,value):
    options=orjson.OPT_SORT_KEYS|orjson.OPT_SERIALIZE_NUMPY
    if path.suffix==".gz":
        blob=gzip.compress(orjson.dumps(value,option=options),compresslevel=6,mtime=0)
    else:
        blob=orjson.dumps(value,option=options|orjson.OPT_INDENT_2)+b"\n"
    tmp=path.with_suffix(".writing")
    tmp.write_bytes(blob)
    tmp.replace(path)


def side(a,base):
    """Best observed count, prefer the original path, then stable legal order."""
    best=int(np.argmax(a))
    return base if a[base]==a[best] else best


def effect(x,draws,weight=None):
    x=np.asarray(x,dtype=float)
    w=np.ones(len(x)) if weight is None else np.asarray(weight,dtype=float)
    denom=w[draws].sum(axis=1)
    if w.sum()==0:
        return [None,None,None]
    samples=x[draws].sum(axis=1)[denom>0]/denom[denom>0]
    return [float(x.sum()/w.sum()),*np.percentile(samples,[2.5,97.5]).tolist()]


def corr(x,y):
    x,y=np.asarray(x),np.asarray(y)
    if len(x)<2 or not x.std() or not y.std():
        return None
    return float(np.corrcoef(x,y)[0,1])


def corr_interval(a,b,draws):
    if corr(a,b) is None:
        return [None,None]
    x,y=a[draws],b[draws]
    x-=x.mean(axis=1,keepdims=True)
    y-=y.mean(axis=1,keepdims=True)
    scale=np.sqrt((x*x).sum(axis=1)*(y*y).sum(axis=1))
    keep=scale>0
    return np.percentile((x*y).sum(axis=1)[keep]/scale[keep],[2.5,97.5]).tolist()


def per_root(r,records,width,full):
    n=len(r["choices"])
    metrics=["win","hp","progress","potions","cpu"]
    arr=np.full((2,width,n,len(metrics)),np.nan)
    for x in records:
        index=x["fold"],x["k"],x["option"]
        assert np.isnan(arr[index][0])
        arr[index]=[x[k] for k in metrics]
    assert np.isfinite(arr[:,:,:,[0,1,3,4]]).all()
    assert np.all(arr[:,:,:,0]==arr[:,:,:,0].astype(bool))
    base=r["base"]
    qty=n if full else 2
    a=arr[:,:,:qty,:]
    hold=a.mean(axis=1)
    wins=a[:,:,:,0].cumsum(axis=1)
    result=[]
    for k in [d for d in (4,8,16,32,64) if d<=width]:
        for f in (0,1):
            c=wins[f,k-1]
            i=side(c,base)
            j=side(c[:2],base)
            best=side(wins[f,-1],base)
            other=side(wins[1-f,k-1],base)
            v=hold[1-f]
            series=(c[1]-c[0])/k
            d=v[i,0]-v[base,0]
            result.append(dict(seed=r["seed"],fold=f,dose=k,base=base,choice=i,ref=best,
                legacy=v[base,0],search=v[i,0],gain=d,selected_gain=(c[i]-c[base])/k,
                pair_choice=j,pair_gain=v[j,0]-v[base,0],extra=v[i,0]-v[j,0],
                extra_acts=int(i!=j),other_upgrade=int(i>1),
                switched=int(i!=base),same_max=int(i==best),same_other=int(i==other),
                rest=v[0,0],smith=v[1,0],signed=series,rest_vs_smith=v[1,0]-v[0,0],
                select_zero=int(not c.any()),select_both_zero=int(not c[:2].any()),
                paired_win_only=float((a[1-f,:,i,0]>a[1-f,:,base,0]).mean()),
                paired_loss_only=float((a[1-f,:,i,0]<a[1-f,:,base,0]).mean()),
                tie=int(c[0]==c[1]),to_smith=int(i!=0 and base==0),to_rest=int(i==0 and base!=0),
                hp=v[i,1]-v[base,1],progress=v[i,2]-v[base,2],potions=v[i,3]-v[base,3],
                candidate_count=qty,full_cost=k*qty,cpu_cost=a[f,:k,:,4].sum(),
                pairs_cpu=a[f,:k,:2,4].sum()))
    return result


def summarize(rows,assigned,draws):
    n=len(rows)//2
    assert n>0 and rows[0]["dose"]==rows[-1]["dose"]
    assert all(x["seed"]==y["seed"] and x["fold"]==0 and y["fold"]==1 for x,y in zip(rows[::2],rows[1::2]))
    mat=lambda k:np.array([r[k] for r in rows],float).reshape(n,2)
    mean=lambda k:mat(k).mean(axis=1)
    gain=mean("gain")
    switches=mean("switched")
    a,b=mat("signed").T
    keep=(a!=0)&(b!=0)
    signed=mean("rest_vs_smith")
    st=dict(n=n,assigned=assigned,decisions=2*n,dose=rows[0]["dose"],
        conditional=effect(gain,draws),switch_only=effect(gain,draws,switches),
        switch_fraction=effect(switches,draws),extra_vs_pair=effect(mean("extra"),draws),
        gain_pair=effect(mean("pair_gain"),draws),upgrade_minus_rest=effect(signed,draws),
        delta_quantiles=np.percentile(signed,[10,25,50,75,90]).tolist(),
        counts_upgrade_win_tie_loss=[int((signed>0).sum()),int((signed==0).sum()),int((signed<0).sum())],
        mean_abs_difference=float(abs(signed).mean()),fold_corr=corr(a,b),nonzero=int(keep.sum()),
        direction=float((a[keep]*b[keep]>0).mean()) if keep.any() else None,
        concordant=int((a*b>0).sum()),direction_ci=effect(a*b>0,draws,keep)[1:],
        fold_corr_ci=corr_interval(a,b,draws),
        same_max_ci=effect(mean("same_max"),draws)[1:],
        same_other_ci=effect(mean("same_other"),draws)[1:],
        signs_all=float((np.sign(a)==np.sign(b)).mean()),switched=int(switches.sum()*2),
        net_with_fallback=float(gain.sum()/assigned),roots_changed=int((switches>0).sum()),
        switched_both=int((switches==1).sum()),
        same_nonbase=int(((switches==1)&(mean("same_other")==1)).sum()),
        changed_win_tie_loss=[int(((mat("switched")==1)&mask).sum()) for mask in
            (mat("gain")>0,mat("gain")==0,mat("gain")<0)],
        all_zero_pair=int((mean("select_both_zero")==1).sum()),
        all_zero_menu=int((mean("select_zero")==1).sum()),
        same_sample_pair_max=float(np.maximum(0,mean("rest")-mean("legacy")).mean()+
            np.maximum(0,mean("smith")-mean("legacy")).mean()),
        net_roots=[int((gain>0).sum()),int((gain==0).sum()),int((gain<0).sum())])
    for key in ["legacy","search","selected_gain","same_max","same_other","rest","smith","tie","to_smith",
                "to_rest","extra_acts","other_upgrade","hp","progress","potions","full_cost","cpu_cost","pairs_cpu",
                "paired_win_only","paired_loss_only"]:
        vals=mat(key)
        st[key]=float(vals[np.isfinite(vals)].mean()) if np.isfinite(vals).any() else None
    st["progress_n"]=int(np.isfinite(mat("progress")).sum())
    assert np.isclose(st["paired_win_only"]-st["paired_loss_only"],st["conditional"][0])
    st["wins_per_1000_full"]=1000*gain.mean()/st["full_cost"]
    st["wins_per_cpu_hour"]=3600*gain.mean()/st["cpu_cost"]
    if st["cpu_cost"]>st["pairs_cpu"]:
        st["extra_wins_per_cpu_hour"]=3600*st["extra_vs_pair"][0]/(st["cpu_cost"]-st["pairs_cpu"])
        st["extra_wins_per_1000_full"]=1000*st["extra_vs_pair"][0]/(st["full_cost"]-2*st["dose"])
    return st


def panel(role):
    lock=data(ROOT/"freeze.json")
    sources=data(ROOT/(role+".json.gz"))
    full=role=="wide"
    width=lock["wide"]["holdout"] if full else lock["holdout"]
    ordered=sources["roots"]
    ids=[r["seed"] for r in ordered]
    assert ids==[s for s in lock["roles"][role] if s not in {r[0] for r in sources["exclusions"]}]
    assert lock["primary"]==64 and lock["margin"]==0 and lock["folds"]==2
    batches=[]
    records=defaultdict(list)
    for path in sorted((ROOT/"plans").glob(role+"*.json.gz")):
        proof=data(ROOT/"audits"/path.name)
        scale=proof["costs"]["cpu"]/sum(row["cpu_ns"] for row in proof["rows"])
        for row in proof["rows"]:
            records[row["seed"]].append(dict(row,cpu=row["cpu_ns"]*scale))
        batches.append(dict(name=path.name,costs=proof["costs"],totals=proof["totals"]))
    assert len(records)==len(ordered) and set(records)==set(ids)
    key_owners={}
    actor_owners={}
    for seed,xs in records.items():
        for row in xs:
            owner=(seed,row["fold"],row["k"])
            assert key_owners.setdefault(row["world"],owner)==owner
            assert actor_owners.setdefault(row["actor"],owner)==owner
    assert len(key_owners)==len(ordered)*width*2
    rows=[]
    groups=defaultdict(list)
    for r in ordered:
        seed=r["seed"]
        rows+=per_root(r,records[seed],width,full)
        hp=r["pre"]["hp"]/r["pre"]["max"]
        groups[r["boss"]].append(seed)
        groups["hp_"+("low" if hp<lock["hp_bins"][1] else "middle" if hp<lock["hp_bins"][2] else "high")].append(seed)
        groups["full" if hp==1 else "hurt"].append(seed)
        groups["deck_lt25" if len(r["pre"]["deck"])<lock["size_cut"] else "deck_ge25"].append(seed)
        groups["rep5_"+r["choices"][1]["upgrade"]["after"]["card_type"]].append(seed)
    generator=np.random.default_rng(lock["bootstrap_seed"])
    def boot(n):
        return generator.integers(0,n,size=(lock["bootstrap"],n))
    draws=boot(len(ids))
    by_dose=[summarize([r for r in rows if r["dose"]==k],len(lock["roles"][role]),draws)
             for k in lock["doses"] if k<=width]
    main=[r for r in rows if r["dose"]==width]
    slices={label:summarize([r for r in main if r["seed"] in seeds],len(seeds),boot(len(seeds)))
            for label,seeds in sorted(groups.items())}
    # Preserve complete paired data without private run state.
    write(HERE/(role+"-pairs.json.gz"),rows)
    out=dict(role=role,by_dose=by_dose,slices=slices,batches=batches,exclusions=sources["exclusions"],
        roots=[dict(seed=r["seed"],boss=r["boss"],hp=r["pre"]["hp"],max=r["pre"]["max"],base=r["base"],
                    upgraded=r["choices"][1]["upgrade"]["card"],rest_hp=r["choices"][0]["state"]["hp"],
                    count=len(r["choices"]),deck_size=len(r["pre"]["deck"])) for r in ordered])
    write(HERE/(role+"-results.json"),out)
    for d in by_dose:
        print(role,d["dose"],d["conditional"],d["switched"],d["fold_corr"],d["extra_vs_pair"],flush=True)
    return out


if __name__=="__main__":
    for role in sys.argv[1:]:
        panel(role)
