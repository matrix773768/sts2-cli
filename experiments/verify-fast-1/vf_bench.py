"""Matched, queue-drained reversal. Per-ancestor work units hold all fights together."""
from common import *
import host,records as rec,gate,job
import multiprocessing as mp,traceback,math
from concurrent.futures import ProcessPoolExecutor,wait,FIRST_COMPLETED
def ready():
    time.sleep(.15)
    return os.getpid()
def initialize(folder,slots,warm):
    s=clock()
    host.boot(folder,slots)
    if not warm:return
    meta=read(folder/'warm.json')
    task=meta['task']
    d=host.donor(task)
    b=host.poentry.encounter(d,2) if d else None
    cold=clock()-s
    rows={}
    for m in (host.OLD,'FULL','TRAIN'):
        host.tick()
        t=clock()
        a=host.generate(task['seed'],b,m)
        rec.checks.online(a,task['seed'],b)
        if m=='TRAIN':
            tr,=host.proof('train',[host.request(a,b)])
            rec.checks.actual(a,tr)
        assert rec.checks.signatures(a)==meta['signature']
        rows[m]=[clock()-t,dict(host.cost)]
    put(folder/'warm'/f'{os.getpid()}.json',dict(cold=cold,worker=clock()-s,rows=rows))
def pool_at(folder,workers,warm=False):
    slots=mp.Value('i',0)
    return ProcessPoolExecutor(workers,initializer=initialize,initargs=(folder,slots,warm))
def preheat(folder,pool,workers):
    start=clock()
    pending=[pool.submit(ready) for _ in range(workers)]
    while len(list((folder/'warm').glob('*.json')))<workers:
        for f in pending:
            if f.done():f.result()
        if clock()-start>240:raise RuntimeError('worker warming stalled')
        time.sleep(.3)
    for f in pending:f.result()
    put(folder/'preheat.json',dict(seconds=clock()-start,cpu=job.accounting(),at=now()))
    print('cold startup through warm verification',round(clock()-start,2),flush=True)
def describe(rows):
    c=Counter()
    for r in rows:c.update(r['cost'])
    t=sorted(r['cost']['worker'] for r in rows)
    return dict(n=len(rows),units=sum(r['units'] for r in rows),size=sum(r['size'] for r in rows),
        quotes=sum(r['quotes'] for r in rows),p95=t[math.ceil(.95*len(t))-1] if t else 0,cost=dict(c))
def block(pool,d,version,mode,workers,purpose='benchmark',diag=False,reverse=False):
    gate.clear(version)
    t=clock();cpu=job.accounting()
    tasks,plan=gate.schedule(d.parent)
    tasks=tasks[::-1] if reverse else tasks
    assert not d.exists()
    req=put(d/'request.json',dict(at=now(),mode=mode,version=version,purpose=purpose,reverse=reverse,
        issue=fh(d.parent/'issued.json'),sample=fh(d.parent/'audit.json')))
    rows=[];audits=[]
    # Audit tasks use the original policy from the seed; only the coordinator sees the salt.
    queue=[(False,x) for x in tasks]
    if mode in rec.FAST:
        for x in tasks:
            if gate.token(x) in plan['random_only']:queue.insert(0,(True,x))
    pending={};first=None
    try:
        while queue or pending:
            while queue and len(pending)<workers:
                gate.clear(version)
                audit,x=queue.pop(0)
                f=pool.submit(rec.produce,(d/('audit' if audit else 'main'),x,host.OLD if audit else mode,version,diag and not audit))
                pending[f]=audit
            done,_=wait(pending,return_when=FIRST_COMPLETED)
            for f in done:
                audit=pending.pop(f)
                r=f.result()
                if first is None:first=clock()-t
                (audits if audit else rows).append(r)
                if not audit and mode in rec.FAST and r['risks'] and gate.token(r['task']) not in plan['random_only']:
                    queue.insert(0,(True,r['task']))
        u=clock()
        coverage=gate.inspect(d,version,mode,tasks,plan,rows,audits)
        main=describe(rows);audit=describe(audits)
        status=guard(300e6)
        doc=dict(at=now(),request=req,evidence=fh(d.parent/'audit.json'),purpose=purpose,version=version,mode=mode,
            coverage=coverage,main=main,audit=audit,rows=rows,audits=audits,first=first,workers=workers,
            reverse=reverse,drain=u-t,host=status,diag=diag)
        h=put(d/'block.json',doc)
        gate.clear(version)
        put(d/'release.json',dict(at=now(),request=mode,version=version,pending=[],purpose=purpose,block=h))
        gate.admit(d,version,mode,purpose)
        wall=clock()-t;used=job.accounting()-cpu
        v=main['units'];total=main['cost']['worker']-main['cost']['play']+audit['cost'].get('worker',0)+wall-doc['drain']
        stats=dict(wall=wall,cpu=used,publish=wall-doc['drain'],finish_ms=total*1000/v,rate=v/wall,
            speed_all=(v+audit['units'])/wall,net=main['size']+audit['size'],hash=fh(d/'release.json'))
        put(d/'elapsed.json',stats)
        print(now(),d.parent.name,mode,v,'rate',round(v/wall,3),'finish',round(stats['finish_ms'],1),'audit',audit['n'],'sec',round(wall,2),flush=True)
        return stats
    except BaseException:
        gate.isolate(d,version,traceback.format_exc())
        for f in pending:f.cancel()
        raise
def first_block(folder,d):
    info=read(folder/'identity.json')
    b=read(d/'block.json');stats=read(d/'elapsed.json')
    c=Counter(b['main']['cost']);audit=b['audit']
    return dict(actual=b['mode'],binary=info['producer']['sha256'],proof=info['old']['sha256'] if b['mode']==host.OLD else info['verifier']['hash'],
        requests=sum(v for k,v in c.items() if k.endswith('_jobs'))+c['train.requests'],
        actual_replays=c['train.requests']+c['act_jobs'],quotes=b['main']['quotes'],checked=c['quotes_jobs']+audit['quotes'],
        creations=sum(v for k,v in c.items() if k.endswith('.create')) if b['mode']!=host.OLD else 'see frozen meter',
        prefix=sum(v for k,v in c.items() if k.endswith('.prefix')),coverage=b['coverage'],
        audit_fraction=audit['n']/b['main']['n'],audit_full=audit['units'],cpu_per_unit=stats['cpu']/b['main']['units'])
def qualify(d,version):
    t=clock()
    tasks,plan=gate.schedule(d)
    docs={k:gate.admit(d/k,version,k,'benchmark') for k in host.MODES}
    refs={k:{gate.token(r['task']):r['ref'] for r in v['rows']} for k,v in docs.items()}
    n=0;q=0
    for x in tasks:
        def load(m):return rec.open_record(d/m/'main',refs[m][gate.token(x)],x,m,version)
        a=load(host.OLD)
        for k in host.MODES[1:]:rec.compare(a,load(k))
        n+=len(a['items']);q+=sum(z['passed'] for z in a['items'])
    result=dict(at=now(),version=version,ancestors=len(tasks),units=n,validated=q,seconds=clock()-t,
                blocks={k:fh(d/k/'release.json') for k in docs},match=True)
    put(d/'match.json',result)
    return result
def plan(folder,lane,groups,workers,desc):
    assert not folder.exists()
    identity=gate.identity(lane);version=sig(identity)
    gate.clear(version)
    host.prepare(folder,lane)
    put(folder/'identity.json',identity)
    for i,ids in enumerate(groups):
        gate.lock(folder/f'b{i}',folder.name+'-'+str(i),ids)
    put(folder/'plan.json',dict(at=now(),version=version,workers=workers,desc=desc,blocks=len(groups)))
    print(now(),folder.name,version[:10],identity['producer']['sha256'][:12],identity['verifier']['hash'][:12],flush=True)
    return version
def validate(folder):
    h=gate.identity(read(folder/'start.json')['lane'])
    assert h==read(folder/'identity.json')
    version=sig(h)
    assert version==read(folder/'plan.json')['version']
    gate.clear(version)
    return version
def run(tag,lane,kind='pilot',workers='8'):
    t=clock();workers=int(workers);folder=T/tag
    if kind=='pilot':
        n=8 if lane==host.FIX else 16
        ids=host.order(lane,True,n)
        v=plan(folder,lane,[ids],workers,kind)
    else:
        assert kind=='accept'
        v=validate(folder)
        assert read(folder/'start.json')['lane']==lane
        assert read(folder/'plan.json')['desc']==kind
        assert read(folder/'plan.json')['workers']==workers
    p=read(folder/'plan.json')
    with pool_at(folder,workers,kind=='accept') as pool:
        if kind=='accept':preheat(folder,pool,workers)
        for i in range(p['blocks']):
            d=folder/f'b{i}'
            modes=host.MODES if i%2==0 else host.MODES[::-1]
            for m in modes:
                block(pool,d/m,v,m,workers,diag=(kind=='pilot'),reverse=bool(i%2))
                if (d/m/'elapsed.json').exists() and i==0:print(first_block(folder,d/m),flush=True)
            try:print(qualify(d,v),flush=True)
            except BaseException:
                gate.isolate(d,v,traceback.format_exc());raise
    put(folder/'drained.json',dict(seconds=clock()-t,host=guard(),version=v,at=now()))
