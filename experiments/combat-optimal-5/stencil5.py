"""Pre-deal paired mechanism costs on the same two HP strata as grid.
Native paths and search hints are not supplied to the expectation solver."""
from morelast5 import *
import evidence5,whitestudy5 as w
from resource5 import ram
T=J/'stencil'
def setup(x):
    if x=='LS':enable();return Last,'ls2',LAST
    assert x=='WX'
    adapt();line5.Game=Model
    return Model,'wxp16',EXTRA
def plan(x):
    model,ver,cards=setup(x)
    qa='lst2'if x=='LS'else 'xw1b'
    for folder in ['diff','generated/tests']:assert not read(J/f'{folder}/{qa}.json')['bad']
    cases=[]
    for group in ('alone','duo'):
        [base]=[e for e in read(J/'grid/plan.json')['rows']if e['group']==group and e['mechanism']=='Base']
        for nm,u in [('Base',0),*itertools.product(cards,[0,1])]:
            name=x+'-'+group+'-'+nm+'+'*u
            control=dict(base['control'],add=[]if nm=='Base'else [[nm,u]])
            cases.append(dict(k=name,group=group,card=nm,level=u,
                inp=dict(seed=seed(base['s'],0,0),init=True,control=control),master=base['s']))
    store(T/f'{x}.json',dict(at=now(),ver=ver,snap=hashfile(HOME/'stencil5.py'),rows=cases,qa=qa))
def live(x):
    model,ver,cards=setup(x)
    p=Probe('g3');m=Machine(ver)
    try:
        for v in read(T/f'{x}.json')['rows']:
            inp=v['inp'];k=v['k']
            if (T/f'paths/{k}.gz').exists():continue
            root=p(**inp)[0];g=model(root)
            def agent(g,s,m,actions,i):
                if len(actions)==1:return actions[0],None
                for t,cap in [(2,130000),(1,290000)]:
                    y=m.solve(g,s,t,mode=3,limit=cap,cap=39000)
                    if 'act'in y:return y['act'],y
                raise ValueError((k,y))
            start=stamp(m)
            r=compare5.play(p,m,inp,agent)
            end=stamp(m)
            line5.cold(p,m,inp,r)
            store(T/f'paths/{k}.gz',dict(case=v,frame=root,loss=r['loss'],hp=g.hp,path=r,cpu=end[1]-start[1],wall=end[0]-start[0],at=now()))
    finally:p.close();m.close()
    print(x,'native complete',now(),flush=True)
def levels(k,f,ver,op,group):
    stop=J/f'reach/stencil/{k}/end.json'
    if stop.exists():return
    steps=[]
    for t in ([2,3,5,7,9,11]if group!='duo'else [2,4,6,8,10]):
        while ram()[1]<8000000000 and left()>3250:time.sleep(10)
        if left()<=3250:return
        budget=11000000 if op else 28000000
        item=reach5.layer(k,f,op,t,'stencil',budget,'stencil',ver,1750000)
        steps.append([t,item['status']])
        if item['status']not in ('interval','lower','feasible')or item['solve']['nodes']>.74*budget:break
    store(stop,dict(at=now(),levels=steps))
def go(x,j,n):
    model,ver,cards=setup(x)
    cfg=read(T/f'{x}.json')
    assert cfg['snap']==hashfile(HOME/'stencil5.py')
    # Study the actual opening as well as the pre-deal mechanisms.
    if x=='LS'and j==0:
        for nm in LAST:levels(w.name(w.SKIP,nm),w.context(w.SKIP,nm),ver,0,'actual')
    for v in cfg['rows'][j::n]:
        if left()<=3250:return
        k=v['k']
        z=read(T/f'paths/{k}.gz')
        assert z['case']==v
        levels(k,z['frame'],ver,1,v['group'])
def report(pub):
    rows=[];history=[];controls={}
    for x in ('WX','LS'):
        for v in read(T/f'{x}.json')['rows']:
            k=v['k'];p=read(T/f'paths/{k}.gz');arr=[]
            assert v==p['case']
            for file in sorted((J/f'reach/stencil/{k}').glob('*/result.json')):
                r=evidence5.norm(file);assert r['open']==1 and r['root']==sha(raw(p['frame']))
                if r['signature']:assert hashfile(file.parent/read(file)['file'])==r['signature']
                arr.append(r)
            z=evidence5.combine(arr)
            if v['card']=='Base':controls[x,v['group']]=p,arr
            b,c=controls[x,v['group']]
            assert p['hp']==b['hp']
            ratio={};t=2
            if arr and arr[0]['lo']!='':
                assert c[0]['depth']==t==arr[0]['depth']
                assert c[0]['version']==arr[0]['version']
                ratio['nodes']=arr[0]['nodes']/c[0]['nodes']
                ratio['memo']=arr[0]['memo']/max(1,c[0]['memo'])
                ratio['wall']=arr[0]['wall_ms']/max(0.0001,c[0]['wall_ms'])
            rows.append(dict(key=k,master=v['master'],group=v['group'],card=v['card'],upgrade=v['level'],
                hp='/'.join(map(str,p['hp'])),actual=p['loss'],dead=p['path']['dead'],steps=len(p['path']['tape']),wall=p['wall']/1e6,
                nodes2=ratio.get('nodes',''),memo2=ratio.get('memo',''),time2=ratio.get('wall',''),**z))
            history+=arr
    for key in ('alone','duo'):
        part=[r for r in rows if r['group']==key]
        print(key,len(part),Counter(v['proof']for v in part),now())
    if pub:sheet('STENCIL',rows);sheet('STENCIL-LAYERS',history)
if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd=='plan':plan(sys.argv[2])
    if cmd=='live':live(sys.argv[2])
    if cmd=='go':go(sys.argv[2],*map(int,sys.argv[3:]))
    if cmd=='report':report(True)
