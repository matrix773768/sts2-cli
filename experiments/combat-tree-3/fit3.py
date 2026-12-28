"""Fixed deterministic work limits, tune worlds only. Never time a prefix twice."""
from games3 import *
def run(label,grid,lo,hi):
    limits=list(map(int,grid.split(',')))
    rows=get('tune.gz')['rows']
    with batch()as svc:
        h,u,p,c=svc
        for i in range(int(lo),int(hi)):
            r=rows[i]
            guard()
            order=[0,*limits]
            j=i%len(order);order=order[j:]+order[:j]
            if i//len(order)%2:order.reverse()
            tt={}
            for m in order:
                a='B'if m else'E'
                res=fight(svc,r,0,a,m)
                tt[str(m)]=res
                if 'error'in res:print(i,a,res['error'][-450:])
            save(f'{label}/{i}.gz',dict(results=tt,order=order,entry=r['entry']))
            print(i,preview(tt))
def summary(name):
    out=defaultdict(list)
    for i in range(24):
        v=get(f'{name}/{i}.gz')
        for m,x in v['results'].items():out[m].append(x)
    assert all(len(t)==24 for t in out.values())
    z={}
    for m,v in out.items():
        a=[q for e in v for q in e['decisions']]
        t=lambda k:sum(e['clock'][k]for e in v)/len(v)/1e6
        z[m]=dict(wall=t('wall'),cpu=t('cpu'),n=len(a),complete=sum(q.get('complete',0)for q in a),
            whole=sum(all(q.get('complete',False)for q in e['decisions'])for e in v),
            hp=sum(e['settled']for e in v),paid=sum(e['loss']for e in v),
            reasons=Counter(q['reason']for q in a if 'reason'in q))
    for v in z.values():v['ratio']=v['wall']/z['0']['wall']
    chosen=min([k for k in z if k!='0'],key=lambda m:abs(z[m]['ratio']-1))
    return dict(stats=z,choice=int(chosen))
if __name__=='__main__':
    if sys.argv[1]=='read':print(summary(sys.argv[2]))
    else:run(*sys.argv[1:])
