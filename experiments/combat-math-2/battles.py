"""No seeded data inside the planner. FULL native re-execution is separate from strategy timing."""
from machine2 import *
from pair import Candidate
from trial import fight,recipe
from live5 import opening
class Start:
    def __init__(self,p,inp):
        self.p=p;self.inp=inp
    def start(self,n):
        assert n==self.inp['seed']
        return self.p(**self.inp)[0]
    def __call__(self,**kw):return self.p(**kw)
def verify_physical(lab,inp,record):
    seq=lab(**inp,actions=record['tape'])
    assert [x['index']for x in seq[1:]]==record['tape']
    assert len(seq)<=181 and 'board'not in seq[-1]
    paid=[x['paid']for x in seq[1:]]
    loss=sum(max(0,a-b)for z in paid for a,b in z)
    if 'states'in record:
        check.history(seq[0],inp)
        assert [x['public']for x in record['states']]==[sha(raw(y))for y in seq[:-1]]
        assert [x['paid']for x in record['states']]==paid and record['loss']==loss
        assert sha(raw(seq[-1]))==record['terminal'] and record['dead']==int(seq[-1]['settled']==0)
    return dict(loss=loss,dead=int(seq[-1]['settled']==0),settled=seq[-1]['settled'],fingerprint=sha(raw(seq)),
        init=sha(raw(seq[0]['board'])),paid=paid,steps=len(paid),potions=sum('Potion'in f['detail'][y['index']] for f,y in zip(seq,seq[1:])))
def choose_policy(arm,conf,trace):
    used=set()
    def decide(g,s,u,options,j):
        if len(options)==1:return options[0],[]
        b=g.count[10]>0;trials=[]
        hp=sum(s[3:6])+s[60]
        if arm=='plus':
            for idx,(low,high,e,r,q)in enumerate(conf):
                if low<=hp<=high and s[21]<=e and idx not in used:
                    used.add(idx);cap=q if b else r
                    if cap:trials.append((3,cap))
                    break
        trials.extend([(2,120000),(1,300000),(1,1800000)])
        log=[]
        for t,limit in trials:
            a=time.perf_counter_ns();q=u.solve(g,s,t,mode=3,limit=limit,cap=65000);elapsed=time.perf_counter_ns()-a
            v=dict(t=t,limit=limit,answer=q,wall=elapsed)
            if arm!='w'and q.get('stop')!='width':
                info=u.last();v['account']=[info[k]for k in (0,1,2,4,15,18,19,20,21,22)]
            log.append(v);trace.append(v)
            if 'act'in q:return q['act'],log
        raise ValueError('unresolved quote')
    return decide
def play2(p,u,inp,arm,conf):
    trace=[]
    start=clock2(u,p)
    try:
        if arm=='g6':
            i=inp['seed']%32
            seq,tape,rec=fight(Start(p,inp),u,inp['seed'],i,4,recipe('G6',i,4))
            assert not rec['fallback']
            row=dict(tape=tape,log=rec)
        else:
            row=walk(p,u,inp,choose_policy(arm,conf,trace),Game)
        end=clock2(u,p)
        result=verify_physical(p,inp,row)
        return dict(row=row,arm=arm,peak=max(meter(u.p)[1],meter(u.large.p)[1]if getattr(u,'large',None)else 0),
              **result,**cost2(start,end))
    except Exception:
        return dict(arm=arm,error=traceback.format_exc()[-1900:],trace=trace,**cost2(start,clock2(u,p)))
def report(items):
    for arm in ['w','c','plus','g6','P']:
        rr=[r['runs'][arm]for r in items if arm in r['runs']]
        if not rr:continue
        ok=[x for x in rr if 'error'not in x]
        quotes=[y['quote'] for x in ok for y in x['row'].get('states',[])if y['quote']]
        print(arm,len(ok),'of',len(rr),'cpu',sum(x['cpu']for x in rr)*1e-9,'wall',sum(x['wall']for x in rr)*1e-9,
            'loss',sum(x['loss']for x in ok),'complete',Counter(x[-1]['t']for x in quotes),'stop',Counter((v['t'],v['answer']['stop'])for x in quotes for v in x if 'stop'in v['answer']),flush=True)
def services(tags):
    pool={'w':Solver('w','wl'),'c':Solver(*tags)}
    pool['plus']=pool['c'];pool['g6']=Candidate('q1')
    return pool
def play_batch(plan,base,conf,tags,j,n,arms):
    p=Probe('g3');pool=services(tags);t=time.monotonic()
    try:
        for idx in range(j,len(plan),n):
            safe()
            pt=plan[idx];i=pt['enc'];s=pt['master']
            path=base/f'{idx:04}.gz'
            if path.exists():
                assert read(path)['pt']==pt;continue
            rows=[]
            for cell in [1,3]:
                inp=req(s,i,cell);f,=p(**inp)
                if 'hp'in pt:assert Game(f).hp==pt['hp'] or list(Game(f).hp)==pt['hp']
                seq=[k for k in arms if k!='g6'or cell==1]
                offset=(idx+int(cell==3))%len(seq)
                seq=seq[offset:]+seq[:offset]
                item=dict(s=s,i=i,cell=cell,inp=inp,order=seq,runs={})
                for k in seq:
                    x=play2(p,pool[k],inp,k,conf)
                    if 'error'in x:print('error',idx,k,x['error'][-250:],flush=True)
                    else:assert x['init']==sha(raw(f['board']))
                    item['runs'][k]=x
                rows.append(item)
            save(path,dict(pt=pt,worker=j,items=rows))
            if idx//n%12==11:print('batch',j,idx,round(time.monotonic()-t,1),now(),flush=True)
    finally:
        for v in set(pool.values()):v.close()
        p.close()
def batch(name,j,n):
    base=Z2/'war'/name
    cfg=read(base/'start.json')
    if cfg['official']:assert unlock()['battle_plan_sha256']==hashfile(Z2/'battle.json') and cfg['plan']==read(Z2/'battle.json')
    play_batch(cfg['plan'],base,cfg['schedule'],cfg['tags'],j,n,cfg['arms'])
def collect(name):
    base=Z2/'war'/name;meta=verified('war/'+name);cfg=read(base/'start.json')
    rows=[]
    for j,pt in enumerate(cfg['plan']):
        q=read(base/f'{j:04}.gz');assert q['pt']==pt;rows.extend(q['items'])
    return rows
def execute(name,n,count,offset,conf,arms,official=False):
    base=Z2/'war'/name
    if official:
        f=unlock();plan=read(Z2/'battle.json')
        assert f['cpu_calibration_and_depth_schedule']==conf and count==len(plan)
        tags=f['winner_from_dev']['tags']
    else:
        plan=[dict(master=s,enc=ORDER[j%4])for j,s in enumerate(domain('dev')[offset:offset+count])];tags=['c','cl']
    data=dict(plan=plan,schedule=conf,tags=tags,workers=n,arms=arms,official=official,builds=programs(['w','wl']+tags),script=hashfile(Path(__file__)))
    save(base/'start.json',data)
    sec=multi('battles.py',[('job',name,j,n)for j in range(n)])
    manifest('war/'+name,[base/'start.json']+[base/f'{j:04}.gz'for j in range(count)],elapsed=sec)
    rows=collect(name);print(name,sec,flush=True);report(rows)
if __name__=='__main__':
    cmd,name,*a=sys.argv[1:]
    if cmd=='job':batch(name,*map(int,a))
    elif cmd=='pilot':execute(name,*map(int,a[:3]),json.loads(a[3]),a[4].split(','))
    elif cmd=='official':
        f=unlock();execute(name,f['resources']['workers']['battle'],len(read(Z2/'battle.json')),0,f['cpu_calibration_and_depth_schedule'],['w','c','plus','g6'],True)
