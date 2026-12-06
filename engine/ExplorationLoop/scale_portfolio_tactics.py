"""Describe paired native combat routes and retain reviewable public C examples."""
from collections import Counter
from gzip import decompress

import numpy as np
import orjson
from scale_portfolio_ledger import phase_actions
from scale_portfolio_paths import ASSET, DRAWS, NAMES, RAW
from scale_portfolio_stats import Design, PAIRS


def first_difference(a,b):
    return next((i for i,(x,y) in enumerate(zip(a,b)) if x!=y),min(len(a),len(b)))


def tactics(h,p,tapes,cuts,roots):
    result={}
    n=len(roots)
    for i,j in PAIRS:
        label=NAMES[i]+"|"+NAMES[j]
        arrays={k:np.zeros(n) for k in ("different","early","middle","late","rescue","added","same_hp_different")}
        first=[]
        transitions=Counter()
        for r in range(n):
            for fold in range(2):
                for k in range(DRAWS):
                    x,y=tapes[r,i,fold,k],tapes[r,j,fold,k]
                    c,d=cuts[r,i,fold,k],cuts[r,j,fold,k]
                    a,b=h[r,i,fold,k],h[r,j,fold,k]
                    arrays["rescue"][r]+=(a>0 and b==0)
                    arrays["added"][r]+=(a==0 and b>0)
                    if x==y:
                        continue
                    arrays["different"][r]+=1
                    arrays["same_hp_different"][r]+=(a==b)
                    xphase=phase_actions(x,c)
                    yphase=phase_actions(y,d)
                    for z,u,v in zip(("early","middle","late"),xphase,yphase,strict=True):
                        arrays[z][r]+=(u!=v)
                    at=first_difference(x,y)
                    first.append(at)
                    left=x[at].split(" ",1)[0] if at<len(x) else "AlreadyFinished"
                    right=y[at].split(" ",1)[0] if at<len(y) else "AlreadyFinished"
                    transitions[left,right]+=1
        out={}
        for name in ("Hard","Elite","Boss"):
            ix=np.array([m for m,r in enumerate(roots) if name=="Hard" or r["room"]==name])
            if not len(ix):
                continue
            des=Design([roots[m] for m in ix],n=64)
            metrics={name:float(des.mean(values[ix])/(2*DRAWS)) for name,values in arrays.items()}
            gain=(h[ix,i]-h[ix,j]).mean(axis=(1,2))
            metrics.update(hp_delta=float(des.mean(gain)),
                           potions_delta=float(des.mean((p[ix,i]-p[ix,j]).mean(axis=(1,2)))),
                           winner_flip=int((arrays["rescue"][ix]+arrays["added"][ix]).sum()))
            out[name]=metrics
        out.update(first_diff_step_median=float(np.median(first)) if first else None,
                   first_diff_p25=float(np.quantile(first,.25)) if first else None,
                   first_diff_p75=float(np.quantile(first,.75)) if first else None,
                   first_action_families=[dict(left=x,right=y,count=k) for (x,y),k in transitions.most_common(10)])
        result[label]=out
    return result


def recommend(h,tapes,cuts,roots,files):
    """Post-hoc mechanism review only, with both batches visible."""
    by_path={f["path"]:f for f in files}
    d=np.stack([h[:,i].mean(axis=-1)-h[:,j].mean(axis=-1) for i,j in PAIRS],axis=1)
    seen=set()
    suggestions=[]
    for k,(i,j) in enumerate(PAIRS):
        for e in sorted({row["encounter"] for row in roots}):
            positive=[r for r,row in enumerate(roots) if row["encounter"]==e and min(d[r,k])>.5]
            negative=[r for r,row in enumerate(roots) if row["encounter"]==e and max(d[r,k])<-.5]
            if not positive or not negative:
                continue
            a=max(positive,key=lambda r:min(d[r,k]))
            b=min(negative,key=lambda r:max(d[r,k]))
            strength=min(float(min(d[a,k])),float(-max(d[b,k])))
            suggestions.append((strength,(a,b),k,"same encounter with opposite advantage"))
    candidates=[]
    for _,indices,k,kind in sorted(suggestions,reverse=True):
        if len(candidates)>=6:
            break
        if any(r in seen for r in indices):
            continue
        seen.update(indices)
        candidates.extend((r,k,kind) for r in indices)
    if len(candidates)<6:
        ranking=sorted(((float(min(abs(d[r,k]))),r,k) for r in range(len(roots)) for k in range(len(PAIRS))
                       if np.sign(d[r,k,0])==np.sign(d[r,k,1]) and min(abs(d[r,k]))>.5),reverse=True)
        for _,r,k in ranking:
            if r not in seen:
                candidates.append((r,k,"consistent cross-batch gap"))
                seen.add(r)
            if len(candidates)>=6:
                break

    def keyed_row(root,policy,fold,index):
        for f in (RAW/"conditions"/str(root["seed"])/policy).glob(f"{fold}-*.json.gz"):
            ref=by_path.get(f.relative_to(ASSET).as_posix())
            if ref is None:
                continue
            shard=orjson.loads(decompress(f.read_bytes()))
            for row in shard["rows"]:
                if row["index"]==index:
                    return ref,row
        raise KeyError((root["id"],policy,fold,index))

    output=[]
    for r,k,reason in candidates:
        i,j=PAIRS[k]
        if d[r,k].mean()<0:
            i,j=j,i
            signed=-d[r,k]
        else:
            signed=d[r,k]
        # Select the first witnessed physical divergence on fold A when both routes contain a C.
        witness=next((index for index in range(DRAWS)
                      if cuts[r,i,0,index] and cuts[r,j,0,index] and tapes[r,i,0,index]!=tapes[r,j,0,index]),None)
        if witness is None:
            continue
        root=roots[r]
        a,b=tapes[r,i,0,witness],tapes[r,j,0,witness]
        step=first_difference(a,b)
        reference=[]
        for model in (i,j):
            ref,row=keyed_row(root,NAMES[model],"A",witness)
            cs=row["fight"]["cs"]
            earlier=[z for z in cs if z[0]<step]
            first_after=next((z for z in cs if z[0]>=step),None)
            reference.append(dict(policy=NAMES[model],hp=row["hp"],potions=row["potions"],asset=ref,
                                  before=earlier[-1] if earlier else None,after=first_after,
                                  actual_actions=row["fight"]["actions"]))
        output.append(dict(root=root["id"],encounter=root["encounter"],seed=root["seed"],reason=reason,
                           leading_policy=NAMES[i],other_policy=NAMES[j],advantage_hp=signed.tolist(),
                           at_native_step=step,fold="A",index=witness,conditional_key=root["conditions"]["A"][witness],
                           arms=reference))
    return output
