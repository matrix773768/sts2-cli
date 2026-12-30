"""Commit orders before revealing the paid probes. One restricted child, scoring later."""
from stream import *
def tasks(g,key,arms):
    result=[]
    for j,a in enumerate(arms):
        for sparse in (False,True):
            for mask in (range(4)if sparse else [0]):
                raw,pool=order(a,key,j,mask,sparse)
                budgets=[0,1,2,3,4,8]if sparse else KS
                for k in budgets:
                    s,t=route(a,raw,pool,k,sparse)
                    result.append([j,mask,int(sparse),k,s,t])
    return result
def register(g):
    book={}
    for key in keys(g):
        x=source(g,key)
        if len(x['data']['arms'])!=2:continue
        book[key]=tasks(g,key,x['data']['arms'])
    v=orjson.dumps(book)
    write(OUT/f'orders/{g}.gz',v)
    info('orders',g,len(book),digest(OUT/f'orders/{g}.gz'))
@contextmanager
def forecast(nets):
    d=OUT/'bin'/VIEW
    assert digest(d/'tree9.exe')==read(d/'pin.json')['exe']
    with subprocess.Popen([sys.executable,'-I','-B','-u',HOME/'blind.py'],stdin=-1,stdout=-1)as p:
        def send(x):p.stdin.write(orjson.dumps(x)+b'\n');p.stdin.flush()
        def ask(pairs,stress):
            send([pairs,stress])
            ln=p.stdout.readline();assert ln,'predictor'
            return orjson.loads(ln)
        send(dict(nets=nets,exe=str(d/'tree9.exe')))
        try:yield ask
        finally:
            p.stdin.close();assert p.wait()==0
def models():
    a=get('model/group.json')['models']
    b=[m for m in get('model/extra.json')['models']if m['name']in ['noaux','nomap']]
    return a+b
def run(g,version):
    eligible(g)
    if g=='h':
        from fixedcx import locked
        locked()
    p=OUT/'orders'/(g+'.gz')
    book=read(p)
    commit=dict(orders=digest(p),nets=sha(orjson.dumps(models())),pid=digest(HOME/'blind.py'),start=now(),rows={})
    with forecast(models())as ask:
        for key,plan in book.items():
            arms=source(g,key)['data']['arms']
            assert tasks(g,key,arms)==plan
            path=f'receipts/{version}/{key}.gz'
            if (OUT/path).exists():raise RuntimeError(path)
            pairs=[packet(arms[j],s,t)for j,u,h,k,s,t in plan]
            stress=[i for i,z in enumerate(plan)if z[3]==3]
            light=[i for i,z in enumerate(plan)if z[3]!=3]
            receipt=[None]*len(plan)
            t0=time.perf_counter()
            for ids in (light,stress):
                for i,pred in zip(ids,ask([pairs[i]for i in ids],ids==stress),strict=True):
                    assert bool(pred)==bool(pairs[i][1])
                    receipt[i]=pred
            elapsed=time.perf_counter()-t0
            pathhash=save(path,orjson.dumps(dict(key=key,order=sha(orjson.dumps(plan)),input=sha(orjson.dumps(pairs)),pred=receipt,elapsed=elapsed)))
            commit['rows'][key]=pathhash
            if len(commit['rows'])%50==0:info(g,len(commit['rows']))
    info('commit',g,len(commit['rows']),save(f'receipts/{version}/commit.json',dict(**commit,stop=now())))
if __name__=='__main__':
    if sys.argv[1]=='plan':register(sys.argv[2])
    else:run(*sys.argv[1:])
