"""Environment-paired recount. Input is a CSV of frozen scores at a single budget.
No test labels are used to choose queues. This module is only for the scoring side.
"""
import csv, random, math, json, sys
from pathlib import Path
from collections import defaultdict,Counter
from statistics import mean

def read_rows(path, budget=None):
    with open(path,encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):
            if budget is None:
                status=r['status']
            else:
                rank=int(r['rank_or_0'])
                if r['all128'] not in ('0','1') or rank<0 or (rank==0 and r['all128']=='1'):raise ValueError('pilot')
                status='1' if 0<rank<=budget and r['all128']=='1' else '0'
            yield (r['env'],int(r['known']),r['case'],r['method'],status)

def quantile(seq,p):
    x=(len(seq)-1)*p;j=math.floor(x)
    return seq[j]+(x-j)*(seq[math.ceil(x)]-seq[j])

def paired(rows,a,b,nenv,ncase,B=10000,seed=637721):
    """b minus a. 'U' is a technical unknown. All model failures MUST be '0'."""
    if a==b or min(nenv,ncase,B)<1:raise ValueError('configuration')
    tab=defaultdict(dict)
    for e,k,i,m,s in rows:
        if m not in (a,b):continue
        if k not in (0,1,2) or s not in ('0','1','U'):raise ValueError('schema')
        if (e,k,i) in tab[m]:raise ValueError('duplicate')
        tab[m][e,k,i]=s
    if tab[a].keys()!=tab[b].keys():raise ValueError('unpaired')
    envs=sorted(set(e for e,k,i in tab[a]))
    cell=Counter((e,k) for e,k,i in tab[a])
    if len(envs)!=nenv or any(cell[e,k]!=ncase for e in envs for k in range(3)):
        raise ValueError('incomplete panel')
    # The caller also checks identity hashes against a separate prespecified manifest.
    def interval(s):return (0,1) if s=='U' else (int(s),)*2
    pairs=Counter(); cells=defaultdict(int); lower=upper=0
    for key,u in tab[a].items():
        v=tab[b][key]; pairs[u+v]+=1
        l,h=interval(u);L,H=interval(v)
        lower+=L-h;upper+=H-l
        cells[key[:2]]+=L-h
    n=len(tab[a]); out={'A':a,'B':b,'n':n,'cells':dict(pairs),
        'delta_bounds_pp':[100*lower/n,100*upper/n]}
    if any('U' in pair for pair in pairs):return out
    out['A_correct']=pairs['11']+pairs['10'];out['B_correct']=pairs['11']+pairs['01']
    rng=random.Random(seed)
    ds=[100*sum(cells[e,k] for k in range(3))/(3*ncase) for e in envs]
    sims=sorted(sum(rng.choices(ds,k=nenv))/nenv for _ in range(B))
    out.update(delta_pp=mean(ds),ci95_pp=[quantile(sims,u) for u in (.025,.975)],
        per_layer_delta_pp={k:100*sum(cells[e,k] for e in envs)/(nenv*ncase) for k in (2,1,0)},
        positive=sum(v>0 for v in ds),negative=sum(v<0 for v in ds))
    return out
if __name__=='__main__':
    if len(sys.argv)==1:
        p=Path(__file__).resolve().parents[1]/'reference'/'GRM-REUSE-PILOT'/'second'/'runs.csv'
        d=paired(read_rows(p,32),'net','rotate_net',16,32)
    else:
        p,a,b,n,k=sys.argv[1:]
        d=paired(read_rows(p),a,b,int(n),int(k))
    print(json.dumps(d,indent=2))
