"""Post-primary cost diagnostic only. Allocate measured excess time to more Plan continuation columns."""
from play13 import *
def prepare():
    check_source()
    cost=read(W/'outcome/whole.gz')['timing']
    sec=0;trials=0
    for i in range(154):
        v=read(path('whole',i))['Plan']
        for row in v['result']['world']['search_log']:
            m=row['f6'].get('network7',[])
            if len(m)<2:continue
            assert m[1][0][0]==6
            trials+=1;sec+=m[1][0][-1]*1e-9
    delta=cost['H16']['seconds']-cost['Plan']['seconds']
    roll=6+round(delta*6/sec)
    assert 6<roll<24
    freeze('time_rule',basis=digest(W/'outcome/whole.gz'),roster=digest(W/'rosters.json'),stages=trials,seconds=sec,roll=roll,
        excess=delta,rule='Single additional control at original roll + round(excess / measured cost of one more second-stage column). No HP in calculation. Interleave with H16 again using 6 workers, alternating first side. Report actual time ratio. No further tuning.',
        code=code('cost13.py'))
    print(sec,roll,delta)
def run_plus(host,b,k):
    import adaptive7
    ev=[];end=adaptive7.Exchange.end
    def watch(self,*args,**options):
        reply=end(self,*args,**options)
        ev.append([self.q['step'],reply['done']]);return reply
    adaptive7.Exchange.end=watch
    try:
        ar.a.start('Plan')
        start=now()
        x=host.run(b,dict(ar.src.j.cfg('Plan'),roll=k))
        dt=now()-start
    finally:adaptive7.Exchange.end=end
    assert not host.fence.denied and host.opts==dict(ar.contract['cfg'],roll=k)
    x.update(trace11=[],f11=dict(ar.a.stats),models11={})
    return compact(dict(b=b,mode='Plus',offline=None,cfg=host.opts,result=x,dt=dt,outbound=ev))
def part(j):
    src,a=boot();load_net(['H16'])
    choices=check_source()[1]
    k=stage('time_rule')['roll'];todo=[]
    for i in range(j,154,6):
        if path('cost',i).exists():continue
        r,b=choices[i]
        record=read(path('whole',i))['H16']
        todo.append((i,r,b,fingerprint(record)))
    if not todo:return
    with closing(connect())as host:
        for index,(i,r,b,ref) in enumerate(todo):
            if (index+j)%2:plus=run_plus(host,b,k)
            z=one(host,b,'H16')
            assert fingerprint(z)==ref
            if (index+j)%2==0:plus=run_plus(host,b,k)
            plus['case']=r
            save(path('cost',i),dict(control=plus,again=z['dt'],issued=ref,first='Plus'if (index+j)%2 else 'H16'))
            if index%8==0:guard();print(j,index,flush=True)
        identity(host)
def run():
    s=stage('time_rule');check(s['code']);guard(115000000)
    t=now()
    with ProcessPoolExecutor(6)as pool:list(pool.map(part,range(6)))
    freeze('done_cost',files=[digest(path('cost',i))for i in range(154)],seconds=now()-t)
def review():
    from cold13 import source,attach,verify_game
    from verify2 import check_transport
    from native2 import PR,Pipe
    from effects13 import effect,band
    src=attach();h=src.h;h.setup();proof=[];rows=[];elapsed=[];again=[];roll=stage('time_rule')['roll']
    with closing(h.pv.Verify())as v,closing(Pipe(PR))as pr:
        for i,(r,b)in enumerate(check_source()[1]):
            d=source('cost',i);x=d['control'];s=x['result']['world']['settled'][0]
            e=h.entry(r,v.probe)
            assert x['case']==r and x['b']==e['prefix']==b and x['cfg']['roll']==roll
            g=src.truth7.cold(v,e,b,x);tx=check_transport(x);facts=src.truth7.validate_native(x,g)
            tape=x['result']['world']['tape']
            obs=verify_game(pr,b,tape,s['hp'])
            proof.append([sig(g['native']),sig(g['frames']),obs,tx,facts])
            rows.append(dict(i=i,donor=r['donor'],c=r['cell'],hp={'H16':[d['issued']['hp']],'Plus':[s['hp']]},
                seq={'H16':d['issued']['tape'],'Plus':tape}))
            elapsed.append(x['dt']);again.append(d['again'])
            if i%30==0:print(i,flush=True)
    delta=effect(rows,['H16','Plus'],True)
    result=dict(k=roll,control=band(elapsed),again=band(again),ratio=sum(elapsed)/sum(again),
        wins=sum(u['hp']['Plus'][0]>0 for u in rows),mean=sum(u['hp']['Plus'][0]for u in rows)/len(rows),paired=delta)
    print(result)
    save(W/'checked/cost.gz',dict(stats=result,rows=rows,proof=proof))
