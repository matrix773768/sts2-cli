"""Read the FULL primary receipts and compute uncertainty on independent games."""
from night import *
import orjson,gzip,math
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from time import sleep
import numpy as np

KEYS=("act1","reach2","win","rooms","elite","deck","relics","upgrades","potions","bossHP","loss","rest","skip","picks","changed","progress")

def extract(ref):
    p=ASSET/ref["path"]
    raw=p.read_bytes()
    assert sha256(raw).hexdigest()==ref["sha256"] and len(raw)==ref["bytes"]
    data=orjson.loads(gzip.decompress(raw))
    w,=data["worlds"]
    assert data["seed"]==w["seed"]
    seed=w["seed"]
    counts=Counter()
    if w["full"]:
        proof=w["verified"]
        for k in ("b","c"):
            n=sum(len(t[2]) for t in proof["tapes"][k+"_receipts"])
            assert n==proof["counts"].get(k+"_passed",0)
            counts[k]=n
        counts["rejected"]=len(proof["rejected"])
        counts["fights"]=w["fights"]
    if not w["resolved"]:
        assert (w["status"]=="ActionLimit" and w["full"]) or (not w["full"] and open_pin(w["quarantine"]))
        return seed,None,counts,{},w["status"],data["spec"]
    assert w["full"] and w["reward"]["replayed"]
    m=w["metrics"]
    assert m["clear2"]==int(w["status"]=="Boss2Clear")
    decisions=defaultdict(Counter)
    for d in w["decisions"]:
        assert w["tape"][d["step"]]==d["choice"]
        typ=d["reason"]
        if typ not in ("sample","greedy","learned"):
            assert d["choice"]==d["base"]
            continue
        row=decisions[str(d["act"])+"/"+d["kind"]]
        row["n"]+=1
        row["changes"]+=int(d["choice"]!=d["base"])
        if typ=="sample":
            assert abs(sum(d["probs"])-1)<1e-8 and abs(math.log(d["probs"][d["index"]])-d["logp"])<1e-7
            row["sample"]+=1
        if "scores" in d:
            row["best_changes"]+=int(d["best"]!=d["base"])
    fields=[m["clear1"],m.get("reach2",0),m["clear2"],len(w["ordinary"]),m.get("a1_elite",0)+m.get("a2_elite",0),
       m["deck"],m["relics"],m["upgrades"],m["potions"],sum(h for a,h,s in w["boss"] if a==2),
       sum(r[3] for r in w["ordinary"]),m.get("rest",0),m.get("card_skip",0),m.get("card_menus",0),
       sum(t["changes"] for t in decisions.values()),w["ledger"]["R"][0]]
    return seed,fields,counts,dict(decisions),w["status"],data["spec"]


def validate_panel(name):
    folder=JOB/"panels"/name
    result=read(folder/"result.json")
    plan=read(open_pin(result["plan"]))
    assert plan["spec"]["name"]==name
    refs=[]
    for seed in plan["seeds"]:
        item=read(folder/f"{seed}.receipt.json")
        assert item["seed"]==seed and item["spec"]==plan["spec"]
        refs.append(item["file"])
    status,decisions,proof,rows=Counter(),defaultdict(Counter),Counter(),[]
    with ThreadPoolExecutor(max_workers=3) as pool:
        for seed,record,count,details,outcome,spec in pool.map(extract,refs):
            assert spec==plan["spec"] and seed==plan["seeds"][len(rows)]
            status[outcome]+=1
            for k,v in details.items():
                decisions[k].update(v)
            proof.update(count)
            rows.append([seed,record])
    assert status==result["status"] and len(rows)==result["families"]
    mat=np.array([x for _,x in rows if x is not None])
    n=len(mat)
    assert n==result["effective"] and n+status["ActionLimit"]==result["full"]
    assert n>0
    means=dict(zip(KEYS,mat.mean(0).tolist()))
    p=means["win"]
    z=1.95996398454
    half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))
    ci=[(p+z*z/(2*n)+s*half)/(1+z*z/n) for s in (-1,1)]
    aux=dict(conversion=p/max(1e-10,means["reach2"]),bossHP=means["bossHP"]/max(1e-10,means["reach2"]),
             loss=means["loss"]/means["rooms"],skip=means["skip"]/max(1e-10,means["picks"]))
    return dict(name=name,plan=result["plan"],attempts=len(rows),n=n,status=status,proof=proof,
        wins=status["Boss2Clear"],means=means,conditional=aux,wilson=ci,decisions=dict(decisions),rows=rows,
        fingerprint=sha256(orjson.dumps(refs)).hexdigest())


def panel(name):
    path=JOB/f"analysis/{name}.json.gz"
    if not path.exists():
        with exclusive("stats-"+name):
            if not path.exists():
                data=validate_panel(name)
                save(path,data)
    return read(path)


def compare(left,right):
    assert [r[0] for r in left["rows"]]==[r[0] for r in right["rows"]]
    joint=[(a,b) for (_,a),(_,b) in zip(left["rows"],right["rows"]) if a is not None and b is not None]
    n=len(joint)
    x,y=np.array(joint).transpose(1,0,2)
    rng=np.random.default_rng(182314)
    diffs={}
    for i in range(3):
        lost=int(((x[:,i]==1)&(y[:,i]==0)).sum())
        gained=int(((x[:,i]==0)&(y[:,i]==1)).sum())
        counts=rng.multinomial(n,[gained/n,lost/n,1-(gained+lost)/n],size=20000)
        ci=np.percentile((counts[:,0]-counts[:,1])/n,[2.5,97.5]).tolist()
        diffs[KEYS[i]]=dict(delta=(gained-lost)/n,ci=ci,lost=lost,gained=gained)
    m=lost+gained
    exact=min(1.,(2*sum(math.comb(m,j) for j in range(min(gained,lost)+1)))/(1<<m))
    bounds=[]
    for missing in (0,1):
        bounds.append(sum((b[2] if b else missing)-(a[2] if a else 1-missing)
                         for (_,a),(_,b) in zip(left["rows"],right["rows"]))/left["attempts"])
    return dict(left=left["name"],right=right["name"],pairs=n,exact=exact,bounds=bounds,**diffs,
                paired_means=dict(zip(KEYS,(y-x).mean(0).tolist())))


def main():
    while True:
        for item in sorted((JOB/"panels").glob("*/result.json")):
            name=item.parent.name
            if not (JOB/f"analysis/{name}.json.gz").exists():
                data=panel(name)
                print(name,data["wins"],data["n"],round(data["means"]["changed"],2),flush=True)
        if (JOB/"analysis.stop").exists() or left()<1300:
            break
        sleep(45)

if __name__=="__main__":
    main()
