"""Read-only helpers for COMBAT-OPTIMAL-5 NIGHT. Python 3.10+."""
import argparse, csv, itertools, json, math, sys
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

DECK = (0, 1, 2, 4, 7, 10, 22)
NAMES = {7:"NIBBITS_NORMAL",0:"CUBEX_CONSTRUCT_NORMAL",4:"MAWLER_NORMAL",19:"SEAPUNK_NORMAL"}
HP = {7:list(itertools.permutations(range(44,49),2)),0:[(70,0)],4:[(76,0)],
      19:list(itertools.product(range(39,43),range(47,50)))}
TIERS = {"S":60,"M":120,"L":240,"L+":480}
def require(test, message):
    if not test:
        raise ValueError(str(message))

def read(path):
    with open(path,encoding="utf-8-sig",newline="") as f:
        r=csv.DictReader(f)
        require(r.fieldnames and len(set(r.fieldnames))==len(r.fieldnames),path)
        for line in r:
            require(None not in line and None not in line.values(),(path,r.line_num))
            yield {k:v.strip() for k,v in line.items()}

def parent(repo):
    d=Path(repo)/"docs"/"combat-optimal-4"
    rows=list(read(d/"MATRIX.csv"))
    cells={(int(r["i"]),int(r["a"])):r for r in rows}
    require(len(cells)==len(rows)==80,"matrix cells")
    require(sum(int(r["n"]) for r in rows)==689,"HP count")
    for (i,a),r in cells.items():
        require(r["enc"]==NAMES[i] and int(r["n"])==len(HP[i]),(i,a))
        require(r["status"]=="EXACT" and Fraction(r["L"])==Fraction(r["U"])>=0,(i,a))
    require({k for k,r in cells.items() if r["paired"]=="1"}==set(itertools.product(HP,DECK)),"G2")
    survey={}
    for r in read(d/"SURVEY.csv"):
        i=int(r["i"])
        v=(r["encounter_id"],int(r["panel"]))
        require(survey.setdefault(i,v)==v,("survey",i))
    require(len(survey)==22 and sum(x[1] for x in survey.values())==3968,"survey count")
    require(all(survey[i][0]==NAMES[i] for i in NAMES),"survey names")
    n=sum(survey[i][1] for i in NAMES)
    require(n==695,"panel")
    return dict(cells=len(rows),hp=689,core=28,normal=3968,enemy_match=n)

def coverage(rows):
    seen=set()
    sets=Counter()
    domains=Counter()
    for r in rows:
        key=r["entry"]
        require(key and key not in seen,("entry",key))
        seen.add(key)
        require(r["status"] in ("known","unknown","excluded"),key)
        domains[r["status"]]+=1
        if r["status"]!="known":
            continue
        require(r["donor"] and r["missing"],key)
        tags=() if r["missing"]=="-" else tuple(sorted(t.strip() for t in r["missing"].split("|")))
        require(len(set(tags))==len(tags) and not {"","-","?"}.intersection(tags),key)
        sets[tags]+=1
    require(seen,"empty input")
    # Reopenable list is supplied by the caller. Joint gains count each donor once.
    donors=defaultdict(set)
    for r in rows:
        if r["status"]=="known" and r["missing"]!="-":
            t=tuple(sorted(t.strip() for t in r["missing"].split("|")))
            if len(t)<=3:
                donors[t].add(r["donor"])
    def rank(t):
        keys=[k for n in range(1,len(t)+1) for k in itertools.combinations(t,n)]
        return dict(bundle=list(t),entries=sum(sets[k] for k in keys),
                    donors=len(set().union(*(donors.get(k,set()) for k in keys))))
    out=[rank(t) for t in sets if 0<len(t)<=3]
    out.sort(key=lambda x:(-x["entries"],len(x["bundle"]),x["bundle"]))
    bins=Counter()
    for k,v in sets.items():
        bins[str(len(k)) if len(k)<=3 else "4+"]+=v
    return dict(indexed=len(seen),status=dict(domains),missing=dict(bins),observed_bundles=out)

def key(r):
    i,h,j,s,a=(int(r[f]) for f in ["i","hp0","hp1","master","a"])
    require(s>=0 and (h,j) in HP[i] and a in DECK,(i,h,j,s,a))
    return i,h,j,s,a

def paired(plan,results,n,reps=10000):
    import numpy as np
    keys=set()
    groups=defaultdict(set)
    where={}
    for r in plan:
        k=key(r)
        i,h,j,s,a=k
        require(k not in keys,("duplicate",k))
        keys.add(k)
        require(where.setdefault(s,(i,h,j))==(i,h,j),("master reused",s))
        groups[i,h,j].add(s)
    require(len(keys)==4*n*7,"missing or excess keys")
    for i,pairs in HP.items():
        for h,j in pairs:
            require(len(groups[i,h,j])*len(pairs)==n,("unbalanced",i,h,j))
    data={}
    for r in results:
        k=key(r)
        require(k in keys and k not in data and r["status"]=="ok",("unresolved or key",k))
        cpu=[float(r[t+"_cpu_ms"]) for t in "pwx"]
        loss=[int(r[t+"_loss"]) for t in "pwx"]
        dead=[int(r[t+"_dead"]) for t in "pwx"]
        require(all(math.isfinite(x) and x>=0 for x in cpu),("cpu",k))
        require(all(x in (0,1) for x in dead) and all(0<=x<=64 for x in loss)
                and all(int(x==64)==d for x,d in zip(loss,dead)),("terminal",k))
        require(r["fallback"] in ("0","1"),("fallback",k))
        data[k]=loss+cpu+dead+[int(r["fallback"])]
    require(set(data)==keys,"results incomplete")
    array=np.asarray([data[k] for k in sorted(keys)],dtype=float)
    sums=array.sum(axis=0)
    require(np.isfinite(sums).all() and all(x>0 for x in sums[3:6]),"total cpu")
    rng=np.random.Generator(np.random.PCG64(251205))
    boots=np.zeros((reps,2))
    mean=np.zeros(2)
    by={}
    for (i,h,j),ss in sorted(groups.items()):
        z=np.array([[data[i,h,j,s,a][:3] for a in DECK] for s in sorted(ss)],dtype=float)
        diff=(z[:,:,:2]-z[:,:,2:3]).mean(axis=1)
        effect=diff.mean(axis=0)/len(HP[i])
        mean+=effect/4
        by.setdefault(i,np.zeros(2))
        by[i]+=effect
        for b in range(0,reps,256):
            size=min(reps-b,256)
            idx=rng.integers(0,len(ss),size=(size,len(ss)))
            boots[b:b+size]+=diff[idx].mean(axis=1)/(4*len(HP[i]))
    require(np.allclose(mean,(sums[:2]-sums[2])/len(data)),"weight mismatch")
    ci=np.quantile(boots,[.025,.975],axis=0,method="linear")
    return dict(triples=len(data),masters=len(where),order=["P-X","W-X"],savings=mean.tolist(),
                ci95=ci.T.tolist(),by_i={k:v.tolist() for k,v in by.items()},
                cpu_x_over_p=float(sums[5]/sums[3]),cpu_x_over_w=float(sums[5]/sums[4]),
                deaths_PWX=sums[6:9].astype(int).tolist(),fallback_count=int(sums[9]),
                hp_threshold_only=bool((mean>=1.5-1e-12).all() and (ci[0]>=1.-1e-12).all()),
                seed=251205,reps=reps)

def selftest():
    checks=[]
    def reject(fn):
        try:
            fn()
        except ValueError:
            return
        raise AssertionError("bad input accepted")
    rows=[dict(entry=str(i),donor=str(i//2),status="known",missing=m)
          for i,m in enumerate(("A","A|B","B","-","A|B|C","D|E|F|G"))]
    rows.append(dict(entry="6",donor="",status="unknown",missing=""))
    c=coverage(rows)
    require(c["observed_bundles"][0]==dict(bundle=["A","B","C"],entries=4,donors=3),"joint gain")
    require(c["missing"]=={"0":1,"1":2,"2":1,"3":1,"4+":1},"bins")
    checks+=["joint coverage","missing bins"]
    reject(lambda:coverage(rows+rows[:1]))
    checks.append("duplicate entry")
    p=[]
    s=0
    for i,pairs in HP.items():
        for h,j in pairs:
            for _ in range(60//len(pairs)):
                s+=1
                p.extend(dict(i=i,hp0=h,hp1=j,master=s,a=a) for a in DECK)
    r=[dict(k,status="ok",p_loss=12,w_loss=11,x_loss=9,p_cpu_ms=1,w_cpu_ms=4,x_cpu_ms=5,
            p_dead=0,w_dead=0,x_dead=0,fallback="0") for k in p]
    x=paired(p,r,60,128)
    import numpy as np
    require(np.allclose(x["ci95"],[[3,3],[2,2]]) and x["hp_threshold_only"] and x["cpu_x_over_p"]==5,"paired")
    checks.append("constant effects")
    variable=[dict(v,x_loss=8+v["master"]%4) for v in r]
    y=paired(p,variable,60,128)
    require(y==paired(p,reversed(variable),60,128) and y["ci95"][0][0]<y["ci95"][0][1],"order")
    checks.append("variable cluster and row reversal")
    for field,value in [("status","missing"),("x_cpu_ms","nan"),("p_dead",1),("hp0",1)]:
        reject(lambda:paired(p,[dict(r[0],**{field:value})]+r[1:],60,8))
        checks.append("reject "+field)
    reject(lambda:paired(p,r[:-1],60,8))
    reject(lambda:paired(p,r+[r[0]],60,8))
    reject(lambda:paired(p[:-1],r,60,8))
    return checks+["missing result","duplicate result","missing plan"]

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    sub=a.add_subparsers(dest="mode",required=True)
    sub.add_parser("selftest")
    sub.add_parser("parent").add_argument("repo")
    sub.add_parser("coverage").add_argument("csv")
    p=sub.add_parser("paired")
    p.add_argument("tier",choices=TIERS)
    p.add_argument("plan")
    p.add_argument("results")
    arg=a.parse_args()
    if arg.mode=="parent":
        out=parent(arg.repo)
    elif arg.mode=="coverage":
        out=coverage(list(read(arg.csv)))
    elif arg.mode=="selftest":
        out=selftest()
    else:
        out=paired(read(arg.plan),read(arg.results),TIERS[arg.tier])
    print(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False))
