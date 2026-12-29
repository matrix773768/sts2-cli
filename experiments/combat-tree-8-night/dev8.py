"""Single-process development fixtures. Raw physical results are retained even on gaps."""
from run8 import *
from plan8 import *
from time import perf_counter_ns as ns
sys.path.insert(1,str(HERE.parent/'combat-solve-8'))
from clocks8 import stamp,duration
SCOUT=dict(tree=True,width=7,beam=5,samples=5,turns=2,reopen=1,effort=85,inner=12,combo=True)
def assigned(group,run,tag,cfg,positions):
    lock=dict(tag=tag,exe=digest(binary(tag)),cfg=cfg,positions=positions,source=pins(),at=now())
    p=OUT/f'{group}/{run}/index.json'
    assert p.resolve()==p and OUT in p.parents
    if not p.exists():save(p,lock)
    prev=read(p)
    assert all(prev[k]==lock[k]for k in ('tag','exe','cfg','positions'))
def run_natural(tag,label_name,n,cfg,skip=0):
    indices=list(range(skip,n+skip))
    assigned('naturalDev',label_name,tag,cfg,indices)
    ss=attach();z=registry('dev');c=Counter();battles=0;seconds=0
    try:
        with closing(Host(tag))as host:
            for i in indices:
                p=f'naturalDev/{label_name}/{i:04}.gz'
                if (OUT/p).exists():continue
                start=stamp()
                try:trial=fresh(ss,host,z[i],cfg)
                except Exception:
                    save(f'incidents/{time.time_ns()}.json',dict(phase='dev',i=i,error=traceback.format_exc(),tag=tag,run=label_name));raise
                trial['clock']=duration(start,stamp())
                save(p,orjson.dumps(trial))
                w=trial['world'];c[trial['status']]+=1;c['act2']+=int(w['ov_fights'][-1]['entry']['act']==2)
                battles+=len(trial['fights']);seconds+=trial['wall']/1e9
                if i%8==7 or not trial['valid']:info('natural',i+1,battles,round(seconds,2),c)
    finally:ss.lab.close()
def single(tag,label_name,n,cfg,first=0,rooms=CELLS):
    pool=cohort('dev',192)
    seq=[[k,j,*pool[k][j]]for j in range(first,first+n)for k in rooms if j<len(pool[k])]
    assigned('devfix',label_name,tag,cfg,seq)
    stat=Counter();clock=Counter()
    with closing(Host(tag))as host:
        for index,(k,j,i,u)in enumerate(seq):
            path=f'devfix/{label_name}/{k}/{j:03}.gz'
            if (OUT/path).exists():continue
            req,e=sample('dev',i,u);start=stamp()
            try:
                a=host.ask(**req,cfg=cfg)
                a['clock']=duration(start,stamp())
            except Exception:
                save(f'incidents/{time.time_ns()}.json',dict(run=label_name,phase='single',i=i,j=j,k=k,error=traceback.format_exc()));raise
            save(path,orjson.dumps(a))
            clock[k]+=a['clock']['wall']
            stat[k]+=a.get('won',0)
            if 'gap'in a:info('gap',k,j,a['gap'])
            if (index+1)%64==0 or index+1==len(seq):
                info(index+1,stat,round(sum(clock.values())/1e9,1))
    info('s',[(k,round(v/1e9,1))for k,v in clock.items()])
if __name__=='__main__':
    fn,tag,label_name,n,*rest=sys.argv[1:]
    cfg=SCOUT|json.loads(rest[0]if rest else '{}')
    globals()[fn](tag,label_name,int(n),cfg,*map(int,rest[1:]))
