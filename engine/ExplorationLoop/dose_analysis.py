"""Audit archived FIX inputs and separate prospective O32 from O96 transfer."""
from collections import Counter,defaultdict
from statistics import fmean
from time import perf_counter,time
import gzip

import numpy as np
import torch

from dose_paths import DOSES,LOOP0,LOOP1,OUT,RAW,cutoff,open_pin,pin,read,save,sha
from dose_fit import load_checkpoint,make_model
from loop1_fit import CData,candidates,diagnose,setup,write_tensor
from loop1_analysis import head_to_head
from loop_analyze import load_root,labels
from analysis_search import cluster_interval
from pipeline import p
from search_census import rank

AXES=("enemy","player","cards","intent","effects")


def fast_pinned(ref):
    file=open_pin(ref)
    payload=file.read_bytes()
    return p.orjson.loads(gzip.decompress(payload) if file.suffix==".gz" else payload)


def audit(gen,point,base,old_training_worlds):
    t=perf_counter()
    cache=load_checkpoint(point["features"])
    fs=point["production"]
    selected=set(point["selected"])
    cases={}
    nat=[]
    counter=Counter()
    bank=CData()
    ids=[]
    for pinn in fs:
        x=fast_pinned(pinn)
        assert x["policy"]["arm"]=="FIX" and x["policy"]["roll"]==32 and x["policy"]["weight"]==base
        for row in x["rows"]:
            assert row["verified"] and len(row["proof"])==64
            assert row["seed"] not in old_training_worlds
            old_training_worlds.add(row["seed"])
            counter["natural_fights"]+=1
            a=row.get("group")
            if a and a["root"]["id"] in selected:
                k=a["root"]["id"]
                assert a["roll"]==32 and a["gen"]==96 and a["weight"]==base and k not in cases
                c,y=candidates(bank,a)
                cases[k]=dict(seed=row["seed"],fingerprint=pinn,mode=a["mix"]["mode"],mechanisms=a["mix"]["mechanisms"],
                             win=[[b["fight"]["win"] for b in a["labels"] if b["candidate"]==q["id"]]
                                  for q in a["mix"]["routes"]],y=y)
                ids.append((k,list(c),y))
                counter["routes"]+=len(a["labels"])
                counter["roots"]+=1
            f=row["fight"]
            if f["cs"]:
                cs=[bank.add(c,row["deck"]) for _,c in f["cs"]]
                nat.append(dict(seed=row["seed"],offset=row["offset"],room=row["room"],ids=cs,target=f["hp"]))
                counter["natural_C"]+=len(cs)
    cached=[(q["id"],q["c"],q["y"]) for q in cache["groups"]]
    assert ids==cached and nat==cache["natural"] and cases.keys()==selected
    rebuilt=bank.tensors()
    assert all(torch.equal(v,cache["tensors"][k]) if isinstance(v,torch.Tensor) else v==cache["tensors"][k]
               for k,v in rebuilt.items())
    return cases,dict(counter,gen=gen,cached_encoding_exact=True,source=point["features"],
                      files=len(fs),seconds=perf_counter()-t)


def assign(weights,y,case):
    valid=[i for i,v in enumerate(case["c"]) if v>=0 or y[i]>0]
    return max(valid or [0,1],key=weights.__getitem__)


def compare(rows):
    if not rows:return dict(roots=0)
    abs_err=[v for q in rows for v in q["abs"]]
    diffs=[q["diff_error"] for q in rows]
    nonzero=[q for q in rows if q["truth_diff"] and q["pred_diff"]]
    near=[q for q in nonzero if abs(q["truth_diff"])<=2.]
    near_error=[q["diff_error"] for q in rows if abs(q["truth_diff"])<=2.]
    opportunity,ci=cluster_interval([dict(q,gain=q["gain"]) for q in rows])
    return dict(roots=len(rows),C=len(abs_err),abs_mae=fmean(abs(v) for v in abs_err) if abs_err else None,
           abs_rmse=fmean(v*v for v in abs_err)**.5 if abs_err else None,
           CC_RMSE=fmean(v*v for v in diffs)**.5,CC_MAE=fmean(abs(v) for v in diffs),
           nonzero=len(nonzero),agree=sum(q["truth_diff"]*q["pred_diff"]>0 for q in nonzero),
           near_nonzero=len(near),near_agree=sum(q["truth_diff"]*q["pred_diff"]>0 for q in near),
           near_roots=len(near_error),near_RMSE=fmean(v*v for v in near_error)**.5 if near_error else None,
           near_MAE=fmean(abs(v) for v in near_error) if near_error else None,
           mean_change=sum(q["base_pick"]!=q["new_pick"] for q in rows),
           gain=opportunity,ci95=ci,rescue=sum(q["rescue"] for q in rows),added=sum(q["added"] for q in rows))


def diagnostic(pack,pred,base,metadata):
    final=[]
    for case in pack["groups"]:
        rid=case["id"]
        m=metadata[rid]
        v=pred["rows"][rid]["values"]
        b=base["rows"][rid]["values"]
        y=[fmean(x) for x in case["y"]]
        j,i=assign(b,y,case),assign(v,y,case)
        wa=list(m["win"][j])
        wb=list(m["win"][i])
        n=max(len(wa),len(wb))
        if i==j:
            rescue=added=0
        else:
            rescue=sum(not a and b for a,b in zip(wa*(n//len(wa)),wb*(n//len(wb)),strict=True))
            added=sum(a and not b for a,b in zip(wa*(n//len(wa)),wb*(n//len(wb)),strict=True))
        final.append(dict(id=rid,seed=case["seed"],room=case["room"],
                          mode=m["mode"],mechanisms=m["mechanisms"],abs=[x-t for x,t,c in zip(v,y,case["c"],strict=True) if c>=0],
                          pred_diff=v[0]-v[1],truth_diff=y[0]-y[1],diff_error=(v[0]-v[1])-(y[0]-y[1]),
                          base_pick=j,new_pick=i,gain=y[i]-y[j],rescue=rescue,added=added))
    sub={"all":final}
    for r in ("Ordinary","Elite","Boss"):
        sub[r]=[q for q in final if q["room"]==r]
    for i,axis in enumerate(AXES):
        sub[axis]=[q for q in final if len(q["mechanisms"])>i and q["mechanisms"][i]>0]
    sub["competitive"]=[q for q in final if q["mode"]=="competitive"]
    sub["broad"]=[q for q in final if q["mode"]=="broad"]
    return dict(rows=final,summary={k:compare(v) for k,v in sub.items()})


def expanded_bank():
    code=CData()
    before=[]
    after=[]
    meta={}
    selection=[]
    study=read(LOOP0/"formal.json")
    for q in study["roots"]:
        if q["panel"]!="representative":continue
        spec,truth,term=load_root(q,8,"formal")
        first=spec["policies"]["M"][:2]
        deck=spec["public"]["deck"]
        ids=[code.add(spec["choices"][a]["endpoint"],deck) for a in first]
        fields={k:spec["root"][k] for k in ("id","seed","room")}
        record=dict(fields,c=ids)
        m32=[labels(truth,term,8,32,"primary",a) for a in first]
        h96=[labels(truth,term,8,96,"holdout",a) for a in first]
        before.append(dict(record,y=[[z[0] for z in r] for r in m32]))
        after.append(dict(record,y=[[z[0] for z in r] for r in h96]))
        meta[q["id"]]=dict(O32=[list(z[1] for z in r) for r in m32],O96=[list(z[1] for z in r) for r in h96])
        selection.append(dict(id=q["id"],asset=q["asset"],design=q["design"],routes=first))
    tensors=code.tensors()
    return {"O32":dict(groups=before,tensors=tensors),"O96":dict(groups=after,tensors=tensors)},meta,selection


def full_fixed(base,points,learned):
    t=perf_counter()
    panels,meta,selection=expanded_bank()
    data=write_tensor(RAW/"fixed-dev"/"expanded.pt",dict(panels=panels,meta=meta,selection=selection))
    refs={a:{r["gen"]:r["ref"] for r in rows} for a,rows in learned.items()}
    refs["E4"]={x["gen"]:x["training"]["learning"]["weight"] for x in points}
    result={}
    for k,pack in panels.items():
        m={rid:dict(win=r[k],mode="M",mechanisms=[]) for rid,r in meta.items()}
        native,_=make_model(base,"cpu",False)
        base_p=diagnose(native,pack,"cpu",max_roots=512)
        result[k]={"JB":diagnostic(pack,base_p,base_p,m)["summary"]}
        for arm,refs_ in refs.items():
            result[k][arm]={}
            for gen,weight in refs_.items():
                if time()+20>=cutoff("safe"):break
                native.load_state_dict(load_checkpoint(weight)["model"])
                predictions=diagnose(native,pack,"cpu",max_roots=512)
                result[k][arm][gen]=diagnostic(pack,predictions,base_p,m)["summary"]
    return dict(asset=data,panels=result,seen=len(selection),seconds=perf_counter()-t)


def delta_boot(aa,bb):
    assert all(len(q["abs"])==len(r["abs"]) for q,r in zip(aa,bb,strict=True))
    x=np.array([[sum(v*v for v in q["abs"]),sum(w*w for w in r["abs"]),q["diff_error"]**2,r["diff_error"]**2,len(q["abs"])]
               for q,r in zip(aa,bb,strict=True)])
    u,ix=np.unique([r["seed"] for r in aa],return_inverse=True)
    total=np.zeros((len(u),5))
    den=np.zeros(len(u))
    np.add.at(total,ix,x)
    np.add.at(den,ix,1)
    rng=np.random.default_rng(1411)
    i=rng.integers(0,len(u),size=(2500,len(u)))
    sums=total[i].sum(axis=1)
    den_sample=den[i].sum(axis=1)
    z=(sums[:,:4]/np.column_stack((sums[:,4],sums[:,4],den_sample,den_sample)))**.5
    v=x.sum(axis=0)
    val=(v[:4]/np.array([v[4],v[4],len(x),len(x)]))**.5
    return {key:dict(delta=float(val[a]-val[b]),ci=np.quantile(z[:,a]-z[:,b],[.025,.975]).tolist())
            for key,a,b in (("abs",0,1),("CC",2,3))}


def main():
    setup()
    source=read(OUT/"input-contract.json")
    progress=read(OUT/"fit-progress.json")
    learned=progress["arms"]
    prior=read(LOOP1/"generation-progress.json")["points"]["FIX"]
    common=min(len(x) for x in learned.values())
    fixed={}
    worlds=set()
    phases=[]
    prospective=defaultdict(list)
    within={}
    device="cuda" if torch.cuda.is_available() else "cpu"
    for q in source["generations"]:
        g=q["gen"]
        if time()+40>=cutoff("safe"):break
        pack=load_checkpoint(q["features"])
        meta,evidence=audit(g,q,source["base"],worlds)
        phases.append(evidence)
        forward=fast_pinned(read(OUT/f"forward-{g:02}.json")["asset"]) if (OUT/f"forward-{g:02}.json").exists() else None
        if forward is None:continue
        refs=forward["before"]
        output={arm:diagnostic(pack,pred,refs["JB"],meta) for arm,pred in refs.items()}
        for arm,r in output.items():
            if 2<=g<=min(10,common+1):prospective[arm].extend(r["rows"])
        path=RAW/"forward"/f"gen-{g:02}-metrics.json.gz"
        save(path,output)
        fixed[g]=dict(asset=pin(path),summary={k:v["summary"] for k,v in output.items()})
        if g in (1,5,10):
            within[g]={}
            model,_=make_model(source["base"],device,False)
            for arm,history in learned.items():
                if len(history)<g:continue
                samples=[]
                for r in history[g-1]["curve"]:
                    model.load_state_dict(load_checkpoint(r["archive"])["model"])
                    pred=diagnose(model,pack,device,max_roots=512)
                    samples.append(dict(epoch=r["epoch"],summary=diagnostic(pack,pred,refs["JB"],meta)["summary"]))
                within[g][arm]=samples
    save(OUT/"audit.json",dict(generations=phases,worlds=len(worlds),
         totals={k:sum(r[k] for r in phases) for k in ("roots","routes","natural_fights","natural_C")}))
    assert len(phases)==10 and len(worlds)==6460
    paired={}
    for a,b in (("E16","E4"),("E64","E4"),("E64","E16"),("E16","JB"),("E64","JB")):
        z,w=prospective[a],prospective[b]
        if z and len(z)==len(w):
            assert all(q["id"]==r["id"] for q,r in zip(z,w,strict=True))
            paired[a+"/"+b]=delta_boot(z,w)
    g1=learned["E16"][0]
    h1=learned["E64"][0]
    x=load_checkpoint(g1["ref"])
    y=load_checkpoint(next(r["archive"] for r in h1["curve"] if r["epoch"]==16))
    nested=dict(first_E16_equals_E64_epoch16=all(torch.equal(v,y["model"][k]) for k,v in x["model"].items()),
                same_sampler=x["sampler"]==y["sampler"],same_schedule=x["schedule"]==y["schedule"])
    at4=load_checkpoint(next(r["archive"] for r in h1["curve"] if r["epoch"]==4))
    original4=load_checkpoint(prior[0]["training"]["learning"]["weight"])
    nested["first_E64_epoch4_equals_E4"]=all(torch.equal(v,original4["model"][k]) for k,v in at4["model"].items())
    nested["all_common_generations_same_schedule"]=all(a["sequence"]==b["sequence"] for a,b in zip(learned["E16"][:common],learned["E64"][:common],strict=True))
    assert all(nested.values()),nested
    initial=read(LOOP1/"final.json")["results"]["FIX"]
    source_final=read(OUT/"battle-final.json")
    limit=read(OUT/"fit-complete.json")["arms"]
    extended=full_fixed(source["base"],prior,learned)
    raw=read(OUT/"fit-complete.json")
    output=dict(audit=sha(OUT/"audit.json"),nested=nested,sample=raw["e4"],gen_metrics=fixed,common=common,
                prospective={a:compare(rows) for a,rows in prospective.items() if rows},paired=paired,within=within,
                fixed=extended,battle=head_to_head(dict(results={"E4":initial,**source_final["results"]})))
    save(OUT/"analysis.json",output)
    print("analysis",len(phases),len(worlds),nested,limit,flush=True)


if __name__=="__main__":
    main()
