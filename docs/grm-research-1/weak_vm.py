"""Post-fit adapter for anonymous solver. No mechanism truth, reference action or control map used."""
from lab import *
from api import *
from cpu import run
HOME=D/'weak'
def layout():
    info=js('weak-input.json')
    f=HOME/'evidence-map.json'
    assert fh(f)==info['map_digest']
    # Public column reorder for the VM only. No property or control identity crosses into prediction.
    order=js(f)['column']
    assert sorted(order)==list(range(21))
    return order
def weights(stage):
    lock=js(HOME/'weak-lock.json')
    assert all(fh(k)==h for k,h in lock['source'].items())
    assert all(fh(HOME/k)==h for k,h in lock['content'].items())
    return js(HOME/f'values{stage}.json')
def generate(m,q,observe,order):
    a,b,c,r,g,d,f=q
    if str(r)not in m['bodies']or str(g)not in m['mask']:return [STOP]
    if d!=m['first']and len(m['bodies'])<6:return [STOP]
    def field(k):return [OP[2+order[k]]]
    def value(t):
        if isinstance(t,int):return field(t)
        return value(t[1])+value(t[2])+[['+'],['*'],['-','Z']][t[0]]
    def attach(k):return value(m['slots'][str(k)]) if k>=0 else []
    body=m['bodies'][str(r)]
    prefix=[]
    if body[0]!=body[1]:
        prefix.append('LOOK')
        after,t=body[observe(LOOK)]
    else:after,t=body[0]
    v=attach(a);w=attach(b)
    rel=m['roles'];cost,cover=m['mask'][str(g)]
    lift=[] if d==m['first']else ['SET'];constraint=[]
    sign=['','le','ge']
    if cost:constraint+=field(rel['cost'])+lift+field(rel['energy'])+[sign[cost]]
    if cover:constraint+=attach(c)+lift+field(rel['threshold'])+[sign[cover]]
    if cost and cover:constraint.append('*')
    if constraint:constraint.append('KEEP')
    def project(z):
        return z+lift+constraint+[['MAX'],['MIN'],['SUM'],['COPY','MAX','TURN','MIN','-']][m['reduction'][f]]
    if after:v=project(v);w=project(w)
    if t==0:z=v
    elif t==1:z=w
    elif t==2:z=v+w+['+']
    elif t in (3,4,5,6):z=(v+w if t in (3,5)else w+v)+['-']+(['Z']if t>=5 else [])
    else:z=v+w+['*']
    return [CODE[u]for u in prefix+(z if after else project(z))+['STOP']]
def restore(w,order):
    idx=[order.index(k)for k in range(21)]
    b,r=w
    state=[[u[j]for j in idx]for u in r]
    assert all(t[18:]==state[0][18:] for t in state)
    return [*state[0][18:],b,[t[:18]for t in state]]
def replay(m,data,order):
    out=[]
    for label,q,w,y in data:
        observed=[]
        def answer(op):
            assert op==LOOK and not observed
            observed.append(LOOK)
            return int(w[0])
        code=generate(m,q,answer,order)
        assert not observed or code[:1]==observed
        v=run(code,restore(w,order))
        out.append([label,code,list(v),int(v.status==0 and v.answer==y)])
    return out
def reporting(tag,rows):
    by=defaultdict(list);items=[]
    for k,c,v,ok in rows:
        by[str(k)].append((v,ok))
        if type(k)==str and k.split('|')[0]in ('early','late'):by['core'].append((v,ok))
    for k,s in sorted(by.items()):
        items.append(dict(name=tag,cell=k,n=len(s),correct=sum(ok for v,ok in s),invalid=sum(v[1]!=0 for v,_ in s),steps=sum(v[2]for v,_ in s),reads=sum(v[3]for v,_ in s),cells=sum(v[4]for v,_ in s),work=sum(v[5]for v,_ in s)))
    return items
def score():
    pool=js(HOME/'refine.json');m=weights(2);order=layout()
    inputs=js('weak-input.json')
    assert all(fh(HOME/(k+'.gz'))==v for k,v in inputs['data'].items())
    dev=unpack(HOME/'development.gz');train=unpack(HOME/'training.gz')
    data=[];timings=[]
    def assess(name,m,d):
        t=time.perf_counter()
        results=replay(m,d,order)
        timings.append(dict(arm=name,n=len(d),seconds=time.perf_counter()-t))
        data.extend(reporting(name,results));put(HOME/f'replay/{name}.gz',results)
        print(name,len(results),sum(z[-1]for z in results),sum(z[2][1]!=0 for z in results),flush=True)
        safety()
    assess('all-train',m,train)
    assess('all',m,dev)
    assess('early',weights(0),[z for z in dev if z[0].split('|')[0]in ('early','familiar')])
    for where0 in ('before','after'):
        for seed in [0,543007,543013,543029,543031,543041]:
            if seed==0 and where0=='after':continue
            r=np.random.default_rng(seed)
            v={j:pool0[int(r.integers(len(pool0)))if seed else 0]for j,pool0 in pool[where0].items()}
            assess(where0+str(seed),dict(m,slots=v),dev)
    table('weak-score',data);put(HOME/'timing.json',timings)
if __name__=='__main__':
    with job('weak-vm'):score()
