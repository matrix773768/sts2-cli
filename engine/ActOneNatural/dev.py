"""Development predictions on historical counterfactual menus and independently held-out new worlds."""
import collections,os,pickle,random,time
from settings import *
from train import path_for,model_from,learning,np,read_rows
from diagnose import aggregate,stratify,metrics
from native_panels import milestones
PREP=LOG/"development-panels"
PREP.mkdir(exist_ok=True)
def prepare():
    target=read(OUT/"scale-point.json")["increment"]
    for first in range(START,START+target,256):
        p=PREP/f"{first}.pkl"
        if p.exists():continue
        while not all((CACHE/f"{w}.json.pkl").exists() for w in range(first,first+256,16)):
            if time.time()>END-900:raise TimeoutError("canonical development block unavailable")
            time.sleep(2)
        samples=[];labels=[]
        for w in range(first,first+256,16):
            with (CACHE/f"{w}.json.pkl").open("rb") as stream:
                for r in pickle.load(stream):
                    if r[1]!="dev" or r[4] is None:continue
                    # A local deterministic stream makes shard-by-shard preparation restartable.
                    rng=random.Random(r[0]+1199)
                    for _ in range(2):
                        s=learning.natural(r,rng);samples.append((r[3],s))
                        labels.append([r[0],r[2],float(s[2][4]*16),float(s[2][2]),r[4]])
        tmp=p.with_suffix(".tmp")
        with tmp.open("wb") as stream:pickle.dump((samples,labels),stream,protocol=5)
        os.replace(tmp,p)
def natstats(samples,labels,preds):
    strata=collections.defaultdict(list)
    for (f,s),(w,b,floor,hp,y),p in zip(samples,labels,preds,strict=True):
        count=int((f.bank[2][s[0]]==0).sum())
        keys=[*stratify(b,floor,hp),"deck/"+("<=12" if count<=12 else "13-17" if count<=17 else "18+")]
        for k in keys:strata[k].append((y,p))
    return {k:metrics(*zip(*rows)) for k,rows in strata.items()}
def main():
    count=read(OUT/"scale-point.json")["increment"]
    old=read_rows(OLD_CACHE,True)["dev"]+read_rows(B_CACHE,True)["dev"]
    op=learning.dev_panel(old);oset={r[0] for r in old};del old
    assert len(oset)==8192 and len(op[3])==1081
    samples=[];labels=[]
    for first in range(START,START+count,256):
        with (PREP/f"{first}.pkl").open("rb") as f:a,b=pickle.load(f)
        samples.extend(a);labels.extend(b)
    assert all(l[0]>=START and (l[0]-START)%8==7 for l in labels)
    entries=milestones()
    entries.update({a+"@best":v for a,v in read(OUT/"sealed.json")["confirm"].items() if a!="B-large"})
    result={}
    for key,e in entries.items():
        m=model_from(assets.verify(e),"cuda")
        pn=learning.probability(m,op[0],"cuda");pc=learning.probability(m,op[2],"cuda")
        newpred=learning.probability(m,samples,"cuda")
        hist=aggregate(op,pn,pc,oset)
        hist["natural"]=natstats(op[0],op[1],pn)
        path=DATA/f"dev-predictions-{key}.json.gz"
        save(path,dict(new=[[*r,float(p)] for r,p in zip(labels,newpred)],old=[[ *r,float(p)] for r,p in zip(op[1],pn)],
             cf=[dict(world=w,boss=b,step=s,base=base,observed=ys,predicted=pc[i:i+len(ys)].tolist()) for w,b,i,ys,base,s in op[3]]))
        result[key]=dict(historical=hist,independent=natstats(samples,labels,newpred),predictions=assets.entry(path))
        save(OUT/"development.json",result)
        print(key,flush=True)
if __name__=="__main__":
    if len(sys.argv)>1:prepare()
    else:main()
