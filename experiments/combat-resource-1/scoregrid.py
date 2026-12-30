"""Locked real T continuation. One call from each of the four cells, plus T-extra."""
from regresource import *
from summres import U
CELLS4=['00','10','01','11']
def zero(x):
    return {k:v for k,v in x.items()if k!='resource'}
def choice(y):
    z=note(y)
    if z.get('replay'):
        t=z['replay']['rows']
        if len(t)==10:
            y10=sum(U(row[1][1])for row in t)
            y01=sum(U(row[1][2])for row in t)
            return '10'if y10>=y01 else'01'
    return '10'
def loadcase(r):
    return get(f"registered/{r['id']}.gz")
def register(h,r,f):
    x=h.run(r,dict(ticket=ticket(r,0,'masked-register'),rule=dict(f['rule'],mode='scan',detail=True)))
    # Registration discards all post-root information, including this environment.
    d=front(x);p=package(x)
    z=dict(r=r,head=d,single=choice(x),actual='11'if note(x).get('state')=='buy'else'00',
           f=digest(OUT/'freeze.json'),package=p)
    info(r['id'],d.get('skip'),note(x).get('state'),z['single'])
    save(f"registered/{r['id']}.gz",orjson.dumps(z))
def lockcases():
    f=locked();names=[];keys=[]
    for r in f['rows']:
        g=loadcase(r);assert g['r']==r and g['f']==digest(OUT/'freeze.json')
        names.append(dict(id=r['id'],decision=g['actual'],single=g['single'],proposal=bool(g['package']),
            receipt=digest(OUT/f"registered/{r['id']}.gz")))
        keys.extend([ticket(r,j,'paired')for j in range(f['columns'])]+[ticket(r,0,'masked-register')])
    assert len(set(keys))==len(keys)
    info(Counter((x['decision'],x['proposal'])for x in names),
         save('registered.json',dict(at=now(),rows=names,streams=sha(orjson.dumps(keys)),freeze=digest(OUT/'freeze.json'))))
def conditions(d,f):
    options={}
    for k in CELLS4:
        if k==d['actual']:options[k]=f['arms']['one']
        elif d['package']:options[k]=dict(rule=dict(f['rule'],mode='force',early=k[0]=='1',advice=k[1]=='1',package=d['package']))
        else:options[k]={}
    options['X']=f['arms']['X']
    options['x24']=f['arms']['x24']
    return options
def protect(g,actual,y,arm):
    a=front(y)
    ref=zero(g['head'])
    if arm in ('X','x24'):
        for key in ['grid','stats','challenger','options','salt']:
            assert a.get(key)==ref.get(key)
    else:
        assert zero(a)==ref
        if arm==actual:
            core=lambda n:{k:v for k,v in n.items()if k not in ['replay','committed']}
            assert core(note(y))==core(g['head'].get('resource',{}))
        if g['package']:
            assert note(y)['committed']==g['package']['aa'if arm[0]=='0'else'bb']
def paired(h,r,f,idx,k):
    key=f"score/{r['id']}-{k}.gz"
    if (OUT/key).exists():return
    d=loadcase(r);lock=get('registered.json')['rows'][idx]
    assert lock['id']==r['id'] and lock['receipt']==digest(OUT/f"registered/{r['id']}.gz")
    env=ticket(r,k,'paired');cfg=conditions(d,f)
    names=order(idx*100+k,cfg)
    runs={}
    for m in names:
        y=h.run(r,dict(cfg[m],ticket=env))
        protect(d,d['actual'],y,m)
        runs[m]=y
    assert len({z['result']['public']for z in runs.values()})==1
    save(key,orjson.dumps(dict(r=r,col=k,order=names,ticket=env,actual=d['actual'],single=d['single'],
        lock=digest(OUT/'registered.json'),runs=runs)))
    info(r['id'],k,[runs[x]['result']['settled']for x in cfg])
def stage(mode,lane,total):
    f=locked()
    if mode=='score':
        assert get('registered.json')['freeze']==digest(OUT/'freeze.json')
    with closing(Connection('r3'))as h:
        for k in range(f['columns']if mode=='score'else 1):
            for i,r in enumerate(f['rows']):
                if (i+k)%int(total)!=int(lane):continue
                guard()
                if mode=='score':paired(h,r,f,i,k)
                elif not (OUT/f"registered/{r['id']}.gz").exists():register(h,r,f)
if __name__=='__main__':
    op,*args=sys.argv[1:]
    if op=='lane':stage(*args)
    elif op=='lock':lockcases()
    else:lanes(3,'lane',op)
