"""After-lock descriptive checks. Pairwise concordance uses fresh continuation utility, not training labels."""
from quality_d2 import *
import itertools
def pref(v):return int(v>1.e-8)-int(v< -1.e-8)
def compare(group):
    rows=[]
    for r in indices(group):
        if r['arm']!='H':continue
        base,life,_,book=prepare(r,96 if group=='pilot'else 128)
        assert life
        if len(book)!=(96 if group=='pilot'else 128):continue
        v=[avg(value(h,True)for h in col)for col in zip(*book)]
        labels=[('b','shift'),('even','even_shift')]if group=='pilot'else[('b','shift'),('test','changed')]
        for a,t in labels:
            z=trial_at(r,a)['trace'];y=trial_at(r,t)['trace'];m=z['menu'];shift=y['menu']
            score=lambda i,j,k:pref(m[j][k]-m[i][k])
            n=0;changed=0;loss=0.;static=0.;shadow=0.;total=0.;weak=0;flips=0;orig=0;after=0
            for i,j in itertools.combinations(range(len(m)),2):
                delta=v[i]-v[j];n+=1
                x=score(i,j,2);s=score(i,j,3);b=score(i,j,1)
                pert=pref(shift[j][2]-shift[i][2])
                changed+=int(x!=pert)
                flips+=int(x!=s)
                orig+=int(x!=b);after+=int(pert!=b)
                total+=abs(delta)
                loss+=max(0.,-delta*x) if x else .5*abs(delta)
                static+=max(0.,-delta*b)if b else .5*abs(delta)
                shadow+=max(0.,-delta*s)if s else .5*abs(delta)
                weak+=int(abs(delta)<.5)
            post=z['post'];pre=z['pre'];j=argmin(m,3)
            # Materialized probability rows under the root's initial preference.
            active=m[pre][-1]
            rows.append(dict(**r,panel=group,method=a,pairs=n,minor=weak,moved=changed,flip=flips,fromStatic=orig,
                 transfer=flips/n if n else'',perturb=changed/n if n else'',cost=loss,base=static,shadow=shadow,total=total,
                 preShift=int(pre!=j),dF=v[j]-v[pre],postShift=int(pre!=post),gain=v[post]-v[pre],
                 rootRows=active,rootGap=m[pre][7][6],primaryShift=(v[post]-v[base['post']])))
    return rows
if __name__=='__main__':
    a=compare('pilot')+compare('confirm')
    export('ORDER.csv',a)
    for k,v in groupby(a,'panel','method').items():
        print(k,len(v),*[sum(r[c]for r in v)for c in ('pairs','minor','moved','flip','preShift')],
              *[round(sum(r[c]for r in v)/sum(r['total']for r in v),4)for c in ['base','cost','shadow']],
              *[round(avg(r[c]for r in v),4)for c in ('dF','gain','primaryShift')])
