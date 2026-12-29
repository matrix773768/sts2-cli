"""Exactly deployed P2 for natural and fixed intake. Development and blind worlds have distinct owners."""
from night8 import *
import orjson
def registry(group):
    assert digest(OUT/'registry.json')=='89131a950727a45fc77ef88f29ea72ad75a6f69f73fb4f06ff797a0df2ab2e78'
    return get('registry.json')['worlds'][group]
def init():
    sys.path.insert(1,str(ROOT/'engine'))
    from OuterRoute import session as ss
    work=OUT/'jobs'/('unit-'+str(os.getpid())+'-'+str(time.time_ns()))
    work.mkdir(parents=True)
    ss._start(get('start.json')['official'],work)
    return ss
def complete(ss,i,z):
    seed=z['seed'];start=time.perf_counter_ns()
    w,v=ss._actual(seed,False)
    t=time.perf_counter_ns()-start
    assert v['seed']==w['world']==seed and v['outer']=='P2'and v['combat']=='ALL96-26121911'
    assert v['verified']and v['verification']=='FULL'or v['verification']=='FULL-prefix'and v['status']=='ActionLimit'
    assert w['steps']==len(w['tape'])and len(w['ov_fights'])==len(w['settled'])+(v['status']=='ActionLimit')
    return dict(i=i,master=z['master'],verified=v['verification'],status=v['status'],clear1=v['clear1'],clear2=v['clear2'],
                ns=t,proof=sha(orjson.dumps(v['proof'])),world={k:w[k] for k in ('steps','world','status','tape','settled','ov_fights','ov_end','hash','act2_milestones')})
def base(group,a,b):
    rows=registry(group)
    if group=='natural':assert b<=get('freeze.json')['natural']
    elif group=='fixed':assert b<=get('plan.json')['fixed_worlds']
    else:assert group=='dev'
    ss=init()
    try:
        for i in range(a,b):
            guard();dest=f'p2/{group}/{i:04}.gz'
            if (OUT/dest).exists():continue
            try:
                rec=complete(ss,i,rows[i])
                save(dest,orjson.dumps(rec))
                if group=='dev':info('P2 FULL',i+1,len(rec['world']['settled']),round(rec['ns']/1e9,2))
                elif (i-a)%32==31:info('recorded',group,a,i+1)
            except Exception:
                save(f'incidents/{time.time_ns()}.json',dict(i=i,group=group,at=now(),error=traceback.format_exc()))
                raise
    finally:ss.lab.close()
if __name__=='__main__':base(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))
