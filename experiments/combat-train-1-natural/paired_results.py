"""Standalone statistical reproduction from the paired start ledger, using NumPy."""
import csv,math
from pathlib import Path
from collections import Counter
import numpy as np
def exact(b,c):
    k=b+c
    return min(1.,2*sum(math.comb(k,j) for j in range(min(b,c)+1))/(1<<k)) if k else 1.
def panel():
    with (Path(__file__).parent/'results/pairs.csv').open(encoding='utf8',newline='') as f:
        rows=list(csv.DictReader(f))
    n=len(rows);assert n==len(set(x['seed'] for x in rows))==512
    def col(label):return np.array([int(t[label]) for t in rows],dtype=np.int64)
    def effect(old,new,mask):
        a=old[mask];b=new[mask];d=b-a
        rng=np.random.default_rng(26121807)
        rep=np.concatenate([d[rng.integers(len(d),size=(200,len(d)))].mean(1) for _ in range(100)])
        ci=np.quantile(rep,[.025,.975])
        saved=int((d==1).sum());lost=int((d==-1).sum())
        return dict(n=len(a),old=int(a.sum()),new=int(b.sum()),old_rate=float(a.mean()),new_rate=float(b.mean()),
                  delta=float(d.mean()),low=float(ci[0]),high=float(ci[1]),both=int((a*b).sum()),
                  neither=int(((1-a)*(1-b)).sum()),saved=saved,lost=lost,p=exact(saved,lost))
    allrows=np.ones(n,bool)
    u,v=col('P_unknown'),col('T_unknown')
    a,b=col('P_clear'),col('T_clear')
    assert not ((a*u+b*v)>0).any()
    complete=u+v==0
    assert np.array_equal(col('P_act1'),col('T_act1')) and np.array_equal(col('P_hard'),col('T_hard'))
    groups={}
    for k in ('P','T'):
        totals={x:int(col(k+'_'+x).sum()) for x in ('act1','ready','hard','elite','routed','boss','clear','drinks','unknown','det','inner','B','C')}
        totals['boss_kill_rate']=totals['clear']/totals['boss']
        totals['entry_hp']=float(np.mean([int(row[k+'_boss_hp']) for row in rows if row[k+'_boss_hp']]))
        totals['death_or_terminal']=dict(Counter(t[k+'_cause'] for t in rows))
        groups[k]=totals
    r,s=col('P_boss'),col('T_boss')
    parts={}
    for key,which in [('both',(r==1)&(s==1)),('P_only',r>s),('T_only',s>r),('neither',(r+s)==0)]:
        parts[key]=dict(n=int(which.sum()),old=int(a[which].sum()),new=int(b[which].sum()),net=int((b-a)[which].sum()))
    return dict(primary=effect(a,b,allrows),complete=effect(a,b,complete),
            lower_bound=float((b-a-u).mean()),upper_bound=float((b+v-a).mean()),
            after_act1=effect(a,b,col('P_act1')==1),after_hard=effect(a,b,col('P_hard')==1),
            boss_reached=effect(r,s,allrows),attribution=parts,different=int(col('different').sum()),
            missing=[t['seed'] for t,m in zip(rows,complete) if not m],groups=groups)
if __name__=='__main__':
    import json
    print(json.dumps(panel(),indent=2))
