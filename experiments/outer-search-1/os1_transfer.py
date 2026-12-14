"""Descriptive rank transport and pooled estimate for the unmodified 11 versus 00."""
from os1_effects import *
from os1_audit import load
from os1_branch import features
from os1_factor import gate_for


def profile(data):
    trials=np.array([t[2:] for t in data])
    score=trials[:,0]
    d=trials[:,1]
    interval=bootstrap(d[:,None])[0]
    return dict(n=len(data),predict=float(score.mean()),measured=interval,
               gain=int((d>0).sum()),loss=int((d<0).sum()),net=int(d.sum()))


def transport():
    active()
    spec=read(JOB/"transfer.json")
    assert spec["note"]==sha256((HERE/"transfer.md").read_bytes()).hexdigest()
    policy=read(open_pin(read(JOB/"locksheets/end.json")["model"]))
    records=read(JOB/"comparisons/end-pairs.json.gz")
    weights=policy['weights']
    data=[]
    for i,(seed,arm,y) in enumerate(zip(records["seeds"],records["choices"],records["clear2"],strict=True)):
        if i%256==0:
            active()
        if arm in ("?","-") or -1 in y[:2]:
            continue
        w,_,_=load("end-raw",seed)
        g=gate_for(w,policy["rule"])
        m=next(m for m in w['menus'] if m['step']==g["first"])
        x=features(m,g['alt'],policy["level"])
        z=sum(v*(weights[k][3]-weights[k][0]) for k,v in x.items() if k in weights)
        data.append((seed,sig(["OS1/rank",seed]),z,y[1]-y[0]))
    data.sort(key=lambda r:(r[2],r[1]))
    cut=len(data)//2
    halves=[profile(data[:cut]),profile(data[cut:])]
    quartiles=[profile(data[len(data)*j//4:len(data)*(j+1)//4]) for j in range(4)]
    z,d=np.array([r[2:] for r in data]).T
    gen=np.random.default_rng(301090)
    vals=[]
    for _ in range(80):
        vals.extend(gen.choice(d[cut:],(250,len(d)-cut)).mean(1)-gen.choice(d[:cut],(250,cut)).mean(1))
    interval=[float(d[cut:].mean()-d[:cut].mean()),*np.percentile(vals,[2.5,97.5]).tolist()]
    original=read(JOB/"comparisons/main.json")
    totals=original["exposed"]["totals"]
    mean=(totals[3]-totals[0])/original["exposed"]["n"]
    check=original["exposed"]["outcomes"]
    profile2=dict(n=original["exposed"]["n"],
        discordant=sum(n for k,n in check.items() if k[0]!=k[3]),
        variable=sum(n for k,n in check.items() if len(set(k))>1),
        interaction=sum(n for k,n in check.items() if int(k[0])+int(k[3])!=int(k[1])+int(k[2])))
    def combined(k):
        return [r for phase in ("main","end") for r in rows(phase+"-"+k).values()]
    a,b=combined("raw"),combined("all")
    assert [r['seed'] for r in a]==[r['seed'] for r in b] and len(set(r['seed'] for r in b))==len(a)
    pooled=paired(b,a)
    out=JOB/"comparisons"
    fixed(out/"rank.json.gz",[[s,float(v),y] for s,h,v,y in data])
    summary=dict(protocol=pin(JOB/"transfer.json"),first=profile2,halves=halves,quartiles=quartiles,
        difference=interval,overall=profile(data),correlation=float(np.corrcoef(z,d)[0,1]) if z.std() and d.std() else None,
        n_scores=len(set(z)),training_mean=mean,mse_mean=float(np.mean((d-mean)**2)),mse=float(np.mean((d-z)**2)),
        correct=int((z*d>0).sum()),incorrect=int((z*d<0).sum()),tie=int(((d!=0)&(z==0)).sum()),
        combined=pooled,data=pin(out/"rank.json.gz"))
    fixed(out/"transfer.json",summary)
    print(interval,pooled,flush=True)


if __name__=="__main__":
    transport()
