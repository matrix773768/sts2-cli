"""Progressive proof search. Keep the last completed level on either type of cap."""
from floor5 import *
def width5(g,t,op):
    r,b,c=g.units(t)
    if max(b,c)>=1<<128:return 0
    bits=((b*c**r)**t*b**op*10**6).bit_length()
    return next((n for n in (8,16,32)if bits<n*64),0)
def layer(k,f,op,t,tag,limit,task='grid',force=None,ramcap=None):
    p=J/f'reach/{tag}/{k}/{t:02}'
    if (p/'result.json').exists():return read(p/'result.json')
    p.mkdir(parents=True,exist_ok=True)
    g=Game(f);s=g.start if op else g.init
    n=width5(g,t,op)
    if not n:return dict(status='width')
    name=force or 'floor'+str(n)
    n=read(J/f'build/{name}/meta.json')['limbs']
    cap=ramcap or {8:2650000,16:1940000,24:1650000,32:1490000}[n]
    witness='path.txt'
    if not (p/'primary.json').exists():
        if (p/witness).exists():witness='retry'+str(time.time_ns())+'.txt'
        m=Machine(name,p);a=stamp(m)
        x=m.solve(g,s,t,0,limit,cap,op,witness)
        b=stamp(m);m.close()
        row=dict(t=t,opening=op,source=task,key=k,public=sha(raw(f)),ver=name,meta=m.meta['src'],wall=b[0]-a[0],cpu=b[1]-a[1],peak=b[2],memory=cap,at=now(),
            budget=limit,solve=x,file=witness,volume=safe(),ram=ram())
        store(p/'primary.json',row)
    v=read(p/'primary.json');x=v['solve']
    assert sha(raw(f))==v['public']and v['ver']==name
    ans=dict(v,status=x.get('stop','unproved'))
    if 'lo'in x:
        if x['up']!='inf':
            m=Machine(name,p)
            w=audit(m,g,s,t,op,2100000,v['file'])
            m.close()
            ans.update(high=w,signature=hashfile(p/v['file']))
            if 'value'in w:
                assert w['value']==x['up'] and w['states']==x['proof']
                ans.update(status='feasible')
        # Lower recurrence may finish with a different state count. Require the same fraction.
        q=evaluate(f,t,op,cap+400000,limit*3,name)
        ans.update(low=q)
        if 'value'in q:
            assert q['value']==x['lo']
            if ans['status']=='feasible':ans['status']='equal'if q['value']==x['up']else 'interval'
            else:ans['status']='lower'
    ans['at2']=now()
    store(p/'result.json',ans)
    print(k,t,ans['status'],round(v['wall']/1e9,2),v['peak']//1000000,now(),flush=True)
    return ans
def series5(k,f,op,t,tag,limit,task='grid',force=None,ramcap=None,until=0):
    results=[]
    while t<=24 and left()>3100 and (not until or time.monotonic()<until):
        if ram()[1]<5e9:break
        safe(10e9)
        v=layer(k,f,op,t,tag,limit,task,force,ramcap)
        results.append(v)
        if v['status'] in ('equal','memo','width','nodes','draw-credit','reader-cap','floor-cache'):break
        if 'solve'not in v or 'stop'in v['solve']:break
        # Keep extra depth small when even the short layer approaches the cap.
        if v['solve']['memo']>0.92*v['memory']or v['solve']['nodes']>0.9*limit:break
        t+=2 if v['solve']['nodes']<limit//4 and v['solve']['memo']<v['memory']//2 else 1
    return results
def series_duo(worker,n,seconds):
    until=time.monotonic()+seconds
    rows=[r for r in read(J/'grid/plan.json')['rows']if r['group']=='duo']
    for ix,v in enumerate(rows):
        if ix%n!=worker:continue
        k=v['name'];dst=J/f'reach/duo/{k}/ended.json'
        if dst.exists():continue
        if time.monotonic()>until or left()<3300:break
        init=J/f'grid/records/batch1/{k}.json'
        if not init.exists():continue
        q=read(init);p=J/f"cert/batch1/{k}-1-{q['t']}/checked.json"
        r=read(p)
        if r['primary'].get('lo')==r['primary'].get('up'):continue
        row=read(J/f'grid/native/{k}.gz')
        assert row['case']==v
        while ram()[1]<7e9 and left()>3300 and time.monotonic()<until:time.sleep(20)
        if left()<3300 or time.monotonic()>until:break
        results=series5(k,row['frame'],1,q['t']+1,'duo',240000000,until=until)
        if results:
            markers=[v['status']for v in results]
            if markers[-1]not in ['lower','feasible','interval']or time.monotonic()<until:
                store(dst,dict(prior=hashfile(p),at=now(),statuses=markers))
def go(n,seconds):
    assert n<=6
    ps=[subprocess.Popen([sys.executable,'-B',__file__,'worker',str(k),str(n),str(seconds)])for k in range(n)]
    code=[p.wait()for p in ps]
    print(code,now());assert not any(code)
if __name__=='__main__':
    if sys.argv[1]=='worker':series_duo(*map(int,sys.argv[2:]))
    elif sys.argv[1]=='run':go(*map(int,sys.argv[2:]))
