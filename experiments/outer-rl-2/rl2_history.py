"""Re-price the complete historical shared first generation before fitting."""
from rl2_env import OLD, JOB, pin, open_pin, read, save
from rl_backend import JOB as ZERO
from rl2_reward import parts,price,matches
from rl_ledger import inventory,ledger
from collections import Counter
from time import perf_counter
import gzip
import numpy as np
import orjson


def main():
    started=perf_counter()
    folder=ZERO/"panels/train-1"
    manifest={r["path"]:r for r in read(OLD/"external-index.json.gz")}
    rows=[]
    status=Counter()
    for seed in read(folder/"plan.json")["seeds"]:
        receipt=read(folder/f"{seed}.receipt.json")
        ref=receipt["file"]
        assert manifest[ref["path"]]==ref
        record=orjson.loads(gzip.decompress(open_pin(ref).read_bytes()))
        status[record["status"]]+=1
        assert record["verified"] and record["seed"]==seed
        if not receipt["resolved"]:
            continue
        assert record["reward_replayed"]
        w=record["world"]
        book=ledger(w,[])
        x=parts(**{k:book[k] for k in "FBUND"})
        matches(price(x)[:2],record["reward"]["R"])
        boss=w["act2_milestones"]["boss1"]
        if boss:
            u0,n0=inventory(w["rows"][0]["ov_pre"])
            u,n=inventory(boss["state"])
            d=sum(max(0,(f["entry"]-f["hp"])/f["before"][0]-.15) for f in w["settled"]
                  if f["entry_step"]<boss["step"] and f["room"] in ("Weak","Normal","Ordinary"))
            first=parts(1,1,max(0,u-u0),max(0,n-n0),d)
        else:
            first=x
        stage="win" if book["B"]==2 else "a"+str(book["B"]+1)+("-boss" if w["settled"][-1]["boss"] else "-before")
        rows.append(dict(seed=seed,stage=stage,first=first,total=x,score=price(x),file=ref))
    save(JOB/"history.json.gz",rows)
    def stats(a):
        return dict(mean=a.mean(0).tolist(),variance=a.var(0).tolist(),
                    q=np.percentile(a,[0,5,25,50,75,95,100],axis=0).tolist())
    def describe(rs):
        scores=np.array([r["score"] for r in rs])
        first=np.array([price(r["first"]) for r in rs])
        return dict(n=len(rs),score=stats(scores),parts=stats(np.array([r["total"] for r in rs])),
                    first=stats(first),second=stats(scores-first))
    def group(stage):
        return [r for r in rows if r["stage"]==stage]
    scores=np.array([r["score"] for r in rows])
    lower=scores[:,0,None]<scores[None,:,0]
    stages=sorted(set(r["stage"] for r in rows))
    wins=np.array([r["score"] for r in group("win")])
    report=dict(status=status,order=["P","AB","C","D"],parts=["P","weakU","weakN","weakD","strongU","strongN","strongD"],
        overall=describe(rows),correlation=np.corrcoef(scores.T).tolist(),different=int(lower.sum()),
        inversion=(scores[:,None,:]>scores[None,:,:])[lower].mean(0).tolist(),
        stages={s:describe(group(s)) for s in stages},
        beat_win={s:(np.array([r["score"] for r in group(s)])[:,None,:]>wins[None,:,:]).mean((0,1)).tolist()
                  for s in stages if s!="win"},history=pin(JOB/"history.json.gz"),wall=perf_counter()-started)
    save(JOB/"history.json",report)
    print(status,report["overall"]["score"]["mean"],report["inversion"],report["beat_win"])


if __name__=="__main__":
    main()
