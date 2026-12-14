"""Fit paired return differences on policy-action counts at common public states.

We replay action *recommendations* on the frozen reference menu sequence. After
the first difference these are covariates about the rule, not the actual choices
in a counterfactual world. Only real paired terminal outcomes supply labels.
"""
from os1_bank import *
from os1_feedback import vectors
from os1_policy import cards,prefer


def design():
    policies=library(["early","long","pair"])
    vectors_list=[]
    names={}
    counts=Counter()
    for seed in range(3250100000,3250100768):
        if seed%128==0:
            active()
        r,_,_=load("dev-raw",seed)
        row={k:Counter() for k in policies}
        for m in r["menus"]:
            cs=cards(m)
            if not cs:
                continue
            ids,_=cs
            base=ids.index(m["decision"]["base"])
            x=vectors(m,cs)
            for key,p in policies.items():
                j=ids.index(prefer(m,p,cs))
                if j!=base:
                    row[key].update(x[j])
                    row[key].subtract(x[base])
                    counts[key]+=1
        for key,delta in row.items():
            for k in delta:
                names.setdefault(k,len(names))
        vectors_list.append((seed,row))
    fixed(JOB/"bank"/"reference.json.gz",dict(names=names,arms=list(policies),rows=vectors_list,changes=counts))
    print("reference design",len(names),counts)


def feedback():
    path=JOB/"bank/reference.json.gz"
    data=read(path)
    names=data["names"]
    keys=data["arms"]+["dev-raw"]
    ds={k:rows(k) for k in keys}
    X=[]
    Y=[]
    ids=[]
    for seed,items in data['rows']:
        if not all(ds[k][seed]['ok'] for k in keys):
            continue
        y=np.array([[ds[k][seed][m] for m in ("win","reach","act1")] for k in keys])
        x=np.zeros((len(keys),len(names)))
        for i,k in enumerate(keys[:-1]):
            for feature,v in items[k].items():
                x[i,names[feature]]=v
        X.append(x-x.mean(axis=0))
        Y.append(y-y.mean(axis=0))
        ids.append(seed)
    folds=np.asarray([int(sig(["OS1/fold",i])[:8],16)%5 for i in ids])
    X,Y=np.stack(X),np.stack(Y)
    records=[]
    for penalty in (200,900):
        holdout=np.zeros_like(Y)
        for f in range(6):
            train=folds!=f
            x=X[train].reshape(-1,len(names))
            y=Y[train].reshape(-1,3)
            coef=np.linalg.solve(x.T@x+penalty*np.eye(len(names)),x.T@y)
            if f<5:
                holdout[~train]=X[~train]@coef
        ww=np.argmax(holdout[:,:,0],axis=1)
        observed=Y[np.arange(len(Y)),ww,0]-Y[:,-1,0]
        records.append(dict(penalty=penalty,n=len(Y),pseudo_net=float(observed.sum()),
            fitted={k:coef[j].tolist() for k,j in names.items()}))
    fixed(JOB/"fits"/"feedback.json",dict(arms=keys,results=records,source=pin(path),seeds=ids,
        inputs=[pin(JOB/"audits"/(k+".json.gz")) for k in keys]))
    print("diagnostic only",[(r['penalty'],r['n'],r['pseudo_net']) for r in records])


if __name__=="__main__":
    design() if sys.argv[1]=="design" else feedback()
