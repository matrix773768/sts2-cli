"""Paired summaries and strategy-level action differences for the five cases."""
from collections import Counter
from hashlib import sha256
from itertools import combinations
import re

import numpy as np

from review_paths import OUT,RAW,read,receipt,save,verify_asset
from classic import ARCHIVED,entries
from pipeline import digest


def interval(values,tag):
    v=np.asarray(values,dtype=np.float64)
    assert v.ndim==1 and len(v)>=2
    seed=int.from_bytes(sha256(tag.encode()).digest()[:8],"little")
    indices=np.random.default_rng(seed).integers(0,len(v),size=(4000,len(v)))
    return dict(mean=float(v.mean()),CI95=np.quantile(v[indices].mean(1),[.025,.975]).tolist(),n=len(v))


def field(f,key):
    if key=="win":
        return float(f["win"])
    return f[key]


def death_blow(e):
    return e["hp"]>0 and (e["max_hp"]==999999999 or e["intent"]=="DeathBlow")


def post_window(row,cond):
    endpoint=cond["endpoint"]
    c=row["fight"]
    if not endpoint or not any(death_blow(e) for e in endpoint.get("enemies",[])):
        return None
    if not any(e["hp"]>0 and e["intent"]=="DeathBlow" for e in endpoint["enemies"]):
        return None
    return float(c["win"] or any(b["round"]>endpoint["round"] and b["hp"]>0 for _,b in c["cs"]))


def win_by(f,deadline):
    return float(f["win"] and bool(f["cs"]) and f["cs"][-1][1]["round"]<=deadline)


def summarize(source):
    out={}
    for ref in source["roots"]:
        if "raw" not in ref:
            out[ref["root"]]=dict(error=ref.get("error"))
            continue
        payload=read(verify_asset(ref["raw"]))
        opt={x["id"]:x for x in payload["options"]}
        group={k:{} for k in opt}
        discards=Counter()
        for r in payload["rows"]:
            k=r["candidate"]
            if r["verified"]:
                token=(r["split"],r["draw"],r["sample"])
                assert token not in group[k]
                group[k][token]=r
            else:
                discards[k]+=1
        all_rows={}
        for k,d in group.items():
            co=opt[k]
            row=dict(option=co,verified=len(d),rejected=discards[k])
            if d:
                fs=[r["fight"] for r in d.values()]
                row["by_batch"]={part:{v:float(np.mean([field(r["fight"],v) for key,r in d.items() if key[0]==part]))
                                          for v in ("hp","win","potions")}
                                 for part in ("first","second") if any(key[0]==part for key in d)}
                row["mean"]={v:float(np.mean([field(r,v) for r in fs])) for v in ("hp","win","potions")}
                row["winner_rounds"]=dict(Counter(f["cs"][-1][1]["round"] for f in fs if f["win"] and f["cs"]))
                if all(f["cs"] or not f["win"] for f in fs):
                    row["win_by_round"]={str(r):float(np.mean([win_by(f,r) for f in fs]))
                                         for r in (5,6,9,10,11,12)}
                sample=[post_window(r,co) for r in d.values()]
                if all(v is not None for v in sample):
                    row["survive_next_DeathBlow"]=interval(sample,ref["root"]+k+"survive")
            all_rows[k]=row
        contrasts={}
        for a,b in combinations(group,2):
            overlap=sorted(group[a].keys()&group[b].keys())
            if len(overlap)<2:
                continue
            pair={}
            for name in ("hp","win","potions"):
                d=[field(group[a][k]["fight"],name)-field(group[b][k]["fight"],name) for k in overlap]
                pair[name]=interval(d,ref["root"]+a+"/"+b+name)
                pair[name]["by_batch"]={split:float(np.mean([v for k,v in zip(overlap,d) if k[0]==split]))
                                        for split in ("first","second") if any(k[0]==split for k in overlap)}
            for deadline in (5,10):
                samples=[(group[a][k]["fight"],group[b][k]["fight"]) for k in overlap]
                if all(z["cs"] or not z["win"] for pair_ in samples for z in pair_):
                    pair[f"win_by_{deadline}"]=interval(
                        [win_by(x,deadline)-win_by(y,deadline) for x,y in samples],ref["root"]+a+"/"+b+str(deadline))
            contrasts[a+" minus "+b]=pair
        out[ref["root"]]=dict(options=all_rows,paired=contrasts,deployable=payload["deployable"])
    return out


def binding(row):
    action=row["action"]
    ident=re.match(r"PlayCard \{ hand_idx: (\d+), target: (None|Some\((\d+)\)) \}",action)
    if not ident:
        return action
    card=row["board"]["hand"][int(ident[1])]
    target=int(ident[3]) if ident[3] else None
    return dict(card=card,target=target)


def canonical(board):
    return {**board,"hand":sorted(digest(c) for c in board["hand"])}


def first_strategy(a,b):
    collapsed=[]
    for i,(x,y) in enumerate(zip(a,b)):
        if x["action"]==y["action"] and x["native"]==y["native"]:
            continue
        ax,by=binding(x),binding(y)
        if i+1<len(a) and i+1<len(b) and ax==by and canonical(a[i+1]["board"])==canonical(b[i+1]["board"]):
            collapsed.append(i)
            continue
        return dict(step=i,round=x["board"]["round"],reference=ax,challenger=by,
                    equal_public_root=canonical(x["board"])==canonical(y["board"]),duplicate_slot_collapsed=collapsed)
    return dict(step=None,duplicate_slot_collapsed=collapsed)


def strategy():
    history={c["case"]["case"]:c for c in entries()}
    outcomes=[]
    for b in read(OUT/"battles.json"):
        if not b["verified"]:
            continue
        data=read(verify_asset(b["raw"]))
        c=history[b["case"]]
        cases={a:first_strategy(c["full"][k]["run"]["rows"],data["world"]["rows"]) for a,k in ARCHIVED.items()}
        outcomes.append(dict(case=b["case"],model=b["model"],comparisons=cases))
    save(OUT/"strategy-divergence.json",outcomes)


if __name__=="__main__":
    result={}
    for role in ("old-C","B40","supplement-old-C","supplement-B40","phase-old-C","phase-B40"):
        path=OUT/f"conditions-{role}.json"
        assert path.exists(),role
        r=read(path)
        result[role]=dict(dose=r["dose_per_batch"],roots=summarize(r))
    p=RAW/"conditional-summary.json.gz"
    save(p,result)
    counts={k:dict(roots=len(v["roots"]),pairs=sum(len(r.get("paired",{})) for r in v["roots"].values()),
                   verified=sum(a["verified"] for r in v["roots"].values() for a in r.get("options",{}).values()))
            for k,v in result.items()}
    save(OUT/"conditional-summary.json",dict(raw=receipt(p),counts=counts,
         intervals="pairs share the entire starting physical condition; 4000 paired bootstrap replicates of independent sample keys; descriptive"))
    strategy()
    print(counts,flush=True)
