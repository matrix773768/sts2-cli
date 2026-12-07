"""Evaluate the frozen opening choices on 2B's two certified outcome batches."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter

import numpy as np

from pilot_portfolio_run import native_proof_matches
from pipeline import digest as native_digest
from route_portfolio_fit import errors
from route_portfolio_paths import JB,NAMES,OUT,P2B,RAW,checked,digest,pin,read,save
from scale_portfolio_stats import Design,performance
from special_portfolio_data import get

DOSES=(16,32,64,100)
FIXED="B-16384"
HISTORY="frozen-encounter"


def checked_shard(arg):
    ref,index,roots,plan,public_sha=arg
    shard=get(ref)
    rid=shard["root"]
    if rid not in index:
        return None
    r=roots[rid]
    i=index[rid]
    name=shard["policy"]
    f=("A","B").index(shard["phase"])
    assert shard["seed"]==r["seed"] and shard["public_sha"]==public_sha[rid]
    assert shard["identity"]==plan["policies"][name]["strategy_sha"]
    first=shard["first"]
    y=[]
    p=[]
    for j,row in enumerate(shard["rows"],first):
        assert row["index"]==j and row["key"]==r["conditions"][shard["phase"]][j] and row["verified"]
        fight=row["fight"]
        assert native_proof_matches(row["proof"],fight) and fight["entry"]==r["hp"] and fight["enc"]==r["encounter"]
        assert row["hp"]==fight["hp"] and row["potions"]==fight["potions"] and row["win"]==(row["hp"]>0)
        y.append(row["hp"])
        p.append(row["potions"])
    assert len(y)==20
    return i,NAMES.index(name),f,first,y,p


def arrays(panel,plan):
    index={r["id"]:i for i,r in enumerate(panel)}
    roots={r["id"]:r for r in read(P2B/"root-plan.json")["roots"] if r["id"] in index}
    public=read(P2B/"public-gate.json")["roots"]
    public_sha={k:native_digest(public[k]) for k in index}
    refs=read(P2B/"replay-index.json")["files"]
    assert len(panel)==len(roots)==len(index)==84
    hp=np.full((len(panel),len(NAMES),2,100),np.nan)
    pot=np.full_like(hp,np.nan)
    with ThreadPoolExecutor(10) as ex:
        for result in ex.map(checked_shard,((r,index,roots,plan,public_sha) for r in refs)):
            if result is None:
                continue
            i,j,fold,step,y,p=result
            use=i,j,fold,slice(step,step+20)
            assert np.isnan(hp[use]).all()
            hp[use]=y
            pot[use]=p
    assert np.isfinite(hp).all() and np.isfinite(pot).all()
    return hp,pot


def ratio(x,y,d):
    numerator,denominator=d.mean(x),d.mean(y)
    target=d.summary(y)
    result=dict(fraction=float(numerator/denominator) if denominator else None,denominator=target,ci95=None)
    if target["ci95"][0]>0:
        u,v=d.draws(x),d.draws(y)
        keep=v>0
        result["ci95"]=np.quantile(u[keep]/v[keep],[.025,.975]).tolist()
    return result


def contrast(x,y,d):
    dif=x-y
    return dict(gain=d.summary(dif.mean(axis=(1,2))),
                rescued=int(((x>0)&(y==0)).sum()),new_deaths=int(((x==0)&(y>0)).sum()))


def outcomes(h,p,panel,encounters):
    count=len(panel)
    picks={JB:np.zeros((count,2),dtype=int),FIXED:np.full((count,2),NAMES.index("TEMP-2C-B-16384"),dtype=int)}
    encmap=np.array([NAMES.index(encounters[r["encounter"]]) for r in panel])
    picks[HISTORY]=np.column_stack((encmap,encmap))
    for name in panel[0]["choices"]:
        v=np.array([r["choices"][name] for r in panel])
        picks[name]=np.column_stack((v,v))
    for dose in DOSES:
        chosen=h[:,:,:,:dose].mean(axis=3).argmax(axis=1)
        picks[f"K{dose}"]=chosen[:,::-1]
    x=np.arange(count)[:,None]
    f=np.arange(2)
    value={name:h[x,index,f] for name,index in picks.items()}
    pot={name:p[x,index,f] for name,index in picks.items()}
    oracle=h.argmax(axis=1)
    value["Oracle"]=np.take_along_axis(h,oracle[:,None],axis=1)[:,0]
    pot["Oracle"]=np.take_along_axis(p,oracle[:,None],axis=1)[:,0]
    return value,pot,picks


def groups(panel,h,value,pot,picks):
    summaries={}
    for g in ("Hard","Elite","Boss",*sorted({r["encounter"] for r in panel})):
        ix=[i for i,r in enumerate(panel) if g in ("Hard",r["room"],r["encounter"])]
        rows=[panel[i] for i in ix]
        if not rows:
            continue
        d=Design(rows)
        entry=np.array([r["hp"] for r in rows])
        jb=value[JB][ix]
        fixed=value[FIXED][ix]
        k64=value["K64"][ix]
        r={}
        for name,raw in value.items():
            x=raw[ix]
            p=pot[name][ix]
            total=performance(x.reshape(len(ix),-1),jb.reshape(len(ix),-1),p.reshape(len(ix),-1),entry,d)
            total["against"]={k:contrast(x,value[k][ix],d) for k in (JB,FIXED,HISTORY)}
            total["both_batches"]={phase:performance(x[:,f],jb[:,f],p[:,f],entry,d) for f,phase in enumerate(("A","B"))}
            total["K64_fraction"]=dict(total=ratio((x-jb).mean(axis=(1,2)),(k64-jb).mean(axis=(1,2)),d),
                                       over_B=ratio((x-fixed).mean(axis=(1,2)),(k64-fixed).mean(axis=(1,2)),d))
            if name in picks:
                freq=picks[name][ix]
                total["picks"]={phase:Counter(NAMES[i] for i in freq[:,f]) for f,phase in enumerate(("A","B"))}
            r[name]=total
        targets=(h[ix,1:]-h[ix,:1]).mean(axis=(2,3))
        m={k:errors(np.array([r["prediction"][k] for r in rows]),targets,d) for k in rows[0]["prediction"]}
        summaries[g]=dict(count=len(ix),encounters=Counter(r["encounter"] for r in rows),routes=r,prediction=m)
    return summaries


def run():
    t=perf_counter()
    frozen=read(OUT/"frozen-predictions.json")
    checked(frozen["model"])
    panel=frozen["panel"]
    assert frozen["panel_sha"]==digest([r["id"] for r in panel]) and len({r["seed"] for r in panel})==84
    assert frozen["champion"]==read(OUT/"learning.json")["champion"]
    plan=read(P2B/"policy-plan.json")
    h,p=arrays(panel,plan)
    values,potions,picks=outcomes(h,p,panel,plan["historical_five_map"])
    result=groups(panel,h,values,potions,picks)
    prior=read(P2B/"analysis.json")["panels"]["Hard"]
    for dose in DOSES:
        a=result["Hard"]["routes"][f"K{dose}"]["gain"]["mean"]
        b=prior["doses"][str(dose)]["symmetric"]["gain"]["mean"]
        assert abs(a-b)<1e-9,(dose,a,b)
    dest=RAW/"frozen-panel-outcomes.json.gz"
    save(dest,dict(panel=[r["id"] for r in panel],teachers=NAMES,hp=h.tolist(),potions=p.tolist(),
                  choices={k:v.tolist() for k,v in picks.items()}))
    save(OUT/"evaluation.json",dict(panel=result,release=digest(frozen),raw=pin(dest),roots=len(panel),
         verified=int(h.size),elapsed=perf_counter()-t,champion=frozen["champion"]))
    print("5A 2B",len(panel),"common roots,",h.size,"verified outcomes",flush=True)


if __name__=="__main__":
    run()
