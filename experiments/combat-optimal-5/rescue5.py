"""Additional proof attempts on development starts with a lower bound but
no full upper. Leave every attempted or ineligible row in the denominator."""
from attainreal5 import *
from resource5 import ram
FOLDER=J/'rescue'
def plan():
    jobs=[]
    for x in csv.DictReader((DOC/'REAL-BOUNDS.csv').open()):
        if x['proof']!='lower'or x['domain']!='dev'or x['contract']!='fixed':continue
        k=int(x['rank']);f=real(k);g=Game(f)
        z=evidence5.norm(J/x['lo_source'])
        assert z['root']==sha(raw(f))and not z['open']and z['lo']==x['lower']
        h=z['depth']
        choices=[t for t in range(max(h+1,5),min(9,max(7,h+4)))if width5(g,t,0)in (8,16)]
        jobs.append(dict(k=k,h=h,depth=max(choices,default=0),lower=z['lo'],source=z['source'],version=z['version'],prior_ms=z['floor_ms'],frame=z['root']))
    jobs.sort(key=lambda e:e['prior_ms'])
    assert len(jobs)==22
    store(FOLDER/'plan.json',dict(at=now(),jobs=jobs,src=hashfile(HOME/'rescue5.py')))
    print(len(jobs),sum(int(r['depth']>0)for r in jobs),now())
def trial(v,ver):
    k,h,t=v['k'],v['h'],v['depth']
    d=FOLDER/str(k)/ver
    if (d/'result.json').exists():return read(d/'result.json')
    d.mkdir(parents=True,exist_ok=False)
    f=real(k);g=Game(f)
    assert sha(raw(f))==v['frame']
    m=Machine(ver,d);call=m.call;m.call=lambda *args:call(*args,t-h)
    a=stamp(m)
    try:q=m.solve(g,g.init,t,0,18800000,870000,0,'policy.txt');b=stamp(m)
    finally:m.close()
    r=dict(case=v,at=now(),wall=b[0]-a[0],cpu=b[1]-a[1],peak=b[2],solver=ver,boolean=q,status=q.get('stop','no'))
    if q.get('up')=='0':
        # Reconstruct the exact unbounded price, ignoring the Boolean score.
        m=Machine('m40b',d)
        try:high=proof5.audit(m,g,g.init,t,0,1480000,'policy.txt')
        finally:m.close()
        r.update(audit=high,policy=hashfile(d/'policy.txt'))
        if 'value'in high:
            assert q['proof']==high['states']and F(high['value'])>=F(v['lower'])
            assert ver!='att16'or high['value']==v['lower']
            r['status']='equal' if high['value']==v['lower']else 'interval'
        else:r['status']='reader-cap'
    print(k,h,t,ver,r['status'],round(r['wall']/1e9,1),q.get('proof'),now(),flush=True)
    store(d/'result.json',r)
    return r
def work(j,n):
    p=read(FOLDER/'plan.json')
    assert p['src']==hashfile(HOME/'rescue5.py')
    tasks=[x for x in p['jobs']if x['depth']]
    for v in tasks[j::n]:
        for name in ('att16','us16'):
            while ram()[1]<8000000000 and left()>3100:time.sleep(8)
            if left()<=3100:return
            safe(13e9)
            r=trial(v,name)
            if r['status']in ('equal','floor-nodes'):break
def report():
    out=[];log=[]
    for v in read(FOLDER/'plan.json')['jobs']:
        d=FOLDER/str(v['k'])
        obj=dict(v,status='width'if not v['depth']else 'not-run',upper='',policy='',cpu_ms=0)
        for ver in ('att16','us16'):
            p=d/ver/'result.json'
            if not p.exists():continue
            r=read(p);assert r['case']==v
            obj['status']=r['status']
            obj['cpu_ms']+=(r['cpu']+r.get('audit',{}).get('cpu',0))/1e6
            if r.get('policy'):assert hashfile(p.parent/'policy.txt')==r['policy']
            if r['status']in ('interval','equal'):obj.update(upper=r['audit']['value'],policy=p.relative_to(J).as_posix())
            log.append(dict(k=v['k'],ver=ver,status=r['status'],ms=r['cpu']/1e6,peak=r['peak'],proof=r['boolean'].get('proof','')))
        out.append(obj)
    sheet('RESCUE',out);sheet('RESCUE-WORK',log);print(Counter(r['status']for r in out))
if __name__=='__main__':
    if sys.argv[1]=='plan':plan()
    if sys.argv[1]=='go':work(*map(int,sys.argv[2:]))
    if sys.argv[1]=='report':report()
