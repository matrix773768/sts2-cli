"""Hold the menu fixed. Select on one independent block and price the
committed index on the other. Cross-fit symmetrically by training world."""
from quality4 import *
from stats4 import ci
from fractions import Fraction
def study():
    ms,_,(fit,dev),src=data()
    refs=references(ms,dev)
    daily=[];both=defaultdict(list)
    for mid,z in refs.items():
        m=ms[mid];r=src[m['i']]
        assert m['split']==r['split']==1
        for i,j in ((1,2),(2,1)):
            y=z['r'+str(j)];o=z['o'+str(j)]
            assert np.isfinite(y).all() and np.isfinite(o).all()
            g=int(z['g'].argmin());a=int(z['r'+str(i)].argmin());b=int(z['o'+str(i)].argmin())
            rec=dict(menu=mid,block=i,enc=r['enc'],phase=m['j'],size=len(y),first=g,ordinary=b,search=a,
                    change=int(a!=b),feeG=m['f'][g][3],feeO=m['f'][b][3],feeS=m['f'][a][3],
                    improvement_g=o[g]-y[g],improvement_o=o[b]-y[b],improvement_s=o[a]-y[a],
                    selection=y[b]-y[a],selection_g=y[g]-y[a],combined=o[b]-y[a],selection_base=o[b]-o[a],
                    range_delta=np.ptp(o-y),top_delta=z['r'+str(i)][b]-z['r'+str(i)][a],
                    g_to_o=o[g]-o[b],win=int(y[a]<y[b]),tie=int(y[a]==y[b]),lose=int(y[a]>y[b]))
            assert rec['combined']==rec['improvement_o']+rec['selection']
            daily.append(rec);both[r['master']].append(rec)
    table('CROSS.csv',daily)
    result=[]
    for field in ['improvement_g','improvement_o','improvement_s','selection','selection_g','combined','selection_base',
                  'range_delta','top_delta','g_to_o','change','win','tie','lose']:
        d=[np.mean([r[field] for r in v]) for k,v in sorted(both.items())]
        lo,hi=ci(d)
        result.append(dict(metric=field,menus=len(refs),worlds=len(d),menu_mean=np.mean([v[field] for v in daily]),world_mean=np.mean(d),lo=lo,hi=hi))
    table('DECOMPOSE.csv',result)
    print([(v['metric'],round(v['menu_mean'],5),round(v['lo'],4),round(v['hi'],4)) for v in result],flush=True)
    counts=[];z=results('ref1')
    for n in [1,2,4,8,16,32]:
        for col in [0,1]:
            obs=[]
            for mid,r in refs.items():
                pred=[target(ms,mid,i,z,col,n) for i in range(len(r['g']))]
                obs.append(measure(ms,mid,pred,r['r2']))
            counts.append(dict(teacher='ordinary' if col else 'search',outer=n,**aggregate(obs)))
    table('VOTES.csv',counts)
    # Recover the exact ranking with rational comparisons (ties included).
    a=results('x0');b=results('x1');checks=[]
    for mid in refs:
        q=ms[mid]
        def row(e):
            return [Fraction(n,d)+q['f'][j][3] if d else None for j,(_,n,d,_) in e[mid].items()]
        old,new=row(a),row(b)
        if None in old+new:continue
        first=old.index(min(old));second=new.index(min(new))
        checks.append(dict(menu=mid,width=len(new),old=first,new=second,regret=str(new[first]-min(new)),
             same=int(first==second),nonconstant=int(len(set(new))>1),improved=int(any(u<v for u,v in zip(new,old)))))
    assert len(checks)==69
    table('RATIONAL.csv',checks)
    print('strict',sum(r['regret']!='0' for r in checks),'nonconstant',sum(r['nonconstant'] for r in checks))
if __name__=='__main__':study()
