
"""Register first, then pair on new physical conditions at a public decision."""
from devbudget import *
from statistics import mean,stdev
NAMES=['wide','supply','demand','delay','match1','match2','cut']
def point(y,at):
    return next((x[-1]for x in y['result'].get('log',[])if x[0]==at),{})
def U(h):return h+46*(h>0)
def case(r,y,at,methods):
    x=point(y,at);n=x.get('resource',{})
    bids={m:b for m,b in n.get('methods',{}).items()if m in methods}
    return dict(id=r['id']+'-'+str(at),at=at,r=r,head=x,tape=y['result']['tape'][:at],
        index={m:str(b['j'])for m,b in bids.items()},ok=[m for m,b in bids.items()if b['quote']['ok']])
def offers(g):
    n=g['head'].get('resource',{})
    return {j:n['pool'][int(j)]['path']for j in sorted(set(g['index'].values()))}
def keep(x):
    return {k:v for k,v in x.items()if k!='resource'}
def examine(h,g,k,label):
    key=f"{label}/{g['id']}-{k}.gz"
    if (OUT/key).exists():return
    at=g['at'];r=g['r'];x=g['head'];n=x.get('resource',{})
    env=ticket(r,k,label+':'+str(at))
    opts=offers(g)
    if not opts and label!='scored':return
    runs={};order=['A',*opts]
    random.Random(env).shuffle(order)
    for m in order:
        b=m!='A'
        opt=dict(ticket=env,at=at)
        if b:opt.update(rule=dict(mode='force',at=at,aa=n['aa'],bb=opts[m],b=True))
        z=h.run(r,opt)
        y=point(z,at)
        assert keep(y)==keep(x),(r['id'],m,k,at,'T')
        path=opts[m]if b else n.get('aa',[])
        assert z['result']['tape'][:at+len(path)]==g['tape']+path
        if b:assert y['resource']['committed']==path and y['resource']['phase']=='forced'
        runs[m]=z
    assert len({z['result']['public']for z in runs.values()})==1
    save(key,orjson.dumps(dict(id=g['id'],ticket=env,col=k,order=order,runs=runs,lock=digest(OUT/(label+'.gz')))))
    info(g['id'],k,[z['result']['settled']for z in runs.values()])
def paired(label,lane,total):
    d=get(label+'.gz')
    if 'freeze'in d:
        from lockbudget import locked
        locked();assert d['freeze']==digest(OUT/'freeze.json')
    jobs=[(g,k)for k in range(d['count'])for g in d['cases'] if g['index']or label=='scored']
    with closing(Connection(d['tag']))as h:
        for i,(g,k)in enumerate(jobs):
            if i%int(total)==int(lane):examine(h,g,k,label)
def collect(g,label,n):
    keys=list(set(g['index'].values()))
    if not keys:return {}
    cols=[get(f"{label}/{g['id']}-{k}.gz")['runs']for k in range(n)]
    def gains(j):
        t=[];p=[]
        for col in cols:
            a,b=col['A'],col[j]
            t.append(U(b['result']['settled'])-U(a['result']['settled']))
            left,right=point(b,g['at'])['resource']['offline']
            p.append(None if None in (left,right)else U(right)-U(left))
        return dict(t=t,p=p)
    return {j:gains(j)for j in keys}
if __name__=='__main__':
    if sys.argv[1]=='worker':paired(*sys.argv[2:])
    else:lanes(int(sys.argv[2]),'worker',sys.argv[1])
