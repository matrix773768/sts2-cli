"""Offline, frozen-query diagnostics for two independently observed, crossed HP/damage witnesses."""
import math
from collections import Counter
from amplitude import *
EPS=1e-4

def dominance_interval(z,v,i,others):
    lo=0.;hi=math.inf
    for k in others:
        gap=float(z[i]-z[k]);slope=float(v[i]-v[k])
        if slope==0:
            if gap<=0:return None
        elif slope>0:lo=max(lo,-gap/slope)
        else:hi=min(hi,-gap/slope)
    if hi<=lo:return None
    return dict(infimum=lo,upper=None if math.isinf(hi) else hi,at_zero=all(z[i]>z[k] for k in others))

def category(d,gap):
    if d < -EPS:return "wrong"
    if d <= EPS:return "near_zero"
    return "correct_insufficient" if gap+d<=0 else "correct_sufficient"

def summarize(rows):
    import numpy as np
    def descr(values):
        if not values:return None
        return dict(n=len(values),quantiles=np.quantile(values,[0,.25,.5,.75,.9,1]).tolist(),mean=float(np.mean(values)))
    def ratio(k):return dict(Counter(r[k] for r in rows if r[k] is not None))
    return dict(rows=len(rows),groups=len(set(r["group"] for r in rows)),reference_best=sum(r["is_ref"] for r in rows),
        ref_gap=descr([r["vs_ref_gap"] for r in rows]),witness_gap=descr([r["vs_other_gap"] for r in rows]),
        witness_slope=descr([r["vs_other_slope"] for r in rows]),vs_reference_classes=ratio("ref_class"),
        vs_witness_classes=ratio("witness_class"),ref_never=sum(r["cross_ref"] is None for r in rows if not r["is_ref"]),
        all_never=sum(r["cross_all"] is None for r in rows),all_upper_bounded=sum(r["cross_all"] is not None and r["cross_all"]["upper"] is not None for r in rows),
        ref_threshold=descr([r["cross_ref"]["infimum"] for r in rows if not r["is_ref"] and r["cross_ref"]]),
        all_threshold=descr([r["cross_all"]["infimum"] for r in rows if r["cross_all"]]),
        strict_top_by_alpha={format(a,"g"):sum(r["tops"][i] for r in rows) for i,a in enumerate(LEVELS)})
def main():
    import numpy as np
    import importlib.util
    spec=importlib.util.spec_from_file_location("frozen_demand_fit",HERE.parent/"DemandActor/fit.py")
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    features=module.features
    cfg=js(assets.verify(HEAD));model={k:np.asarray(v,dtype=np.float64) for k,v in cfg.items()}
    def gate(a,l):
        x=np.array([a/24,l/8,math.sqrt(a)/4,math.copysign(math.sqrt(abs(l)),l)/3])
        return model["read"]*(1+np.tanh(model["encoder"]@x+model["offset"]))
    g0=gate(0,0);rows=[];audit={}
    for name,filename in (("learning","train"),("validation","validation-certified")):
        src=gz(assets.resolve("experiment-logs/rep9d0-hp-v2/"+filename+".json.gz"))
        pairs=[];slices=[];reject=Counter()
        for g in src:
            x,y=g["routes"];ix,iy=x["chosen"][0],y["chosen"][0]
            if ix==iy:reject["same_first"]+=1;continue
            if x["keys"][0]!=y["keys"][0] or x["physical"][0]!=y["physical"][0] or x["logits"][0]!=y["logits"][0]:
                reject["unequal_first_frame_scores_or_menu"]+=1;continue
            if (x["a"]-y["a"])*(x["l"]-y["l"])<=0:reject["no_crossed_effect"]+=1;continue
            pairs.append(g);slices.append(dict(routes=[dict(x,j=x["i"]+1)]))
        q,z,offset,sizes,err=features(slices);q=q.detach().cpu().numpy();z=z.detach().cpu().numpy()
        opposite=[dict(routes=[dict(g["routes"][1],j=g["routes"][1]["i"]+1)]) for g in pairs]
        q2,z2,offset2,sizes2,err2=features(opposite)
        assert np.array_equal(offset,offset2) and np.array_equal(sizes,sizes2)
        query_diff=float(np.max(np.abs(q-q2.detach().cpu().numpy())))
        base_diff=float(np.max(np.abs(z-z2.detach().cpu().numpy())))
        assert max(query_diff,base_diff)<1e-4
        for j,g in enumerate(pairs):
            start=offset[j];m=sizes[j];sl=slice(start,start+m)
            h=np.tanh(np.tanh(q[sl].astype(np.float64)/3)@model["candidate"].T+model["bias"])
            base=z[sl].astype(np.float64);ref=base+h@g0;best=int(ref.argmax())
            for idx,r in enumerate(g["routes"]):
                other=g["routes"][1-idx];i=r["chosen"][0];k=other["chosen"][0];v=h@(gate(r["a"],r["l"])-g0)
                gap=float(ref[i]-ref[best]);slope=float(v[i]-v[best]);og=float(ref[i]-ref[k]);os=float(v[i]-v[k])
                comp=[k for k in range(m) if k!=i]
                rows.append(dict(group=name+"/"+str(j),part=name,role="attack" if r["a"]>other["a"] else "defense",world=g["world"],
                    root=g["root"],state=r["keys"][0],goal=[r["a"],r["l"]],effective=i,other=k,ref_best=best,is_ref=i==best,
                    ref_logits=ref.tolist(),delta=v.tolist(),vs_ref_gap=gap,vs_ref_slope=slope,vs_other_gap=og,vs_other_slope=os,
                    ref_class=category(slope,gap) if i!=best else None,witness_class=category(os,og),cross_ref=dominance_interval(ref,v,i,[best]) if i!=best else None,
                    cross_all=dominance_interval(ref,v,i,comp),tops=[bool(all((ref[i]-ref[k])+a*(v[i]-v[k])>0 for k in comp)) for a in LEVELS]))
        audit[name]=dict(raw=len(src),kept=len(pairs),reject=reject,frozen_base_max_error=max(err,err2),
                         paired_query_max_difference=query_diff,paired_base_max_difference=base_diff)
    zipout(OUT/"witness-scores.json.gz",rows)
    save(RESULT/"direction.json",dict(epsilon=EPS,audit=audit,groups={k:summarize([r for r in rows if k in ("all",r["part"],r["part"]+"/"+r["role"])]) for k in ("all","learning","validation","validation/attack","validation/defense")}))
if __name__=="__main__":main()
