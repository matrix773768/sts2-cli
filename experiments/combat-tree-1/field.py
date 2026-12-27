from trees import *
import ctypes as ct, random
from ctypes import wintypes as wt
ARMS=['G1','A1','A2','C55','C130','R130','E2','T']
NAMES={'P':'P','r':'r','G':'G1','A':'A2','C':'C130','E':'E2'}
def selected():
    by={r['rank']:r for r in pool()}
    return [by[k] for k in get('lock.json')['ids']]
def valid():
    cfg=get('lock.json')
    assert cfg['design']==pin(DOC/'DESIGN.md') and cfg['base']==BASE
    assert cfg['old']==pin(executable(OLD)) and cfg['tree']==pin(executable(BUILD)) and cfg['G1']==verify_weight('G1')
    for k,h in cfg['files'].items():assert pin(HOME/k)==h,k
    assert cfg['roster']==pin(DOC/'ROSTER.csv')
    return cfg
def lock():
    seen={r['rank'] for r in pilot()}
    v=[r for r in pool() if r['rank'] not in seen]
    rows=sum(([r for r in v if r['room']==kind][:n] for kind,n in [('Normal',32),('Weak',6)]),[])
    assert len(rows)==len(set(r['donor'] for r in rows))==len({sha(raw([r['code'],r['state']])) for r in rows})==38
    assert not {r['donor'] for r in rows}.intersection(get('pool.gz')['excluded'])
    assert subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()==BASE
    table('ROSTER.csv',[dict(rank=r['rank'],donor=r['donor'],key=r['key'],enemy=r['enemy'],room=r['room'],full=int(i<12)) for i,r in enumerate(rows)])
    cfg=dict(base=BASE,design=pin(DOC/'DESIGN.md'),roster=pin(DOC/'ROSTER.csv'),ids=[r['rank'] for r in rows],physical=[r['rank'] for r in rows[:12]],
             arms=ARMS,native='PrGACE',group=8,old=pin(executable(OLD)),tree=pin(executable(BUILD)),G1=verify_weight('G1'),
             pool=pin(OUT/'pool.gz'),tier='L+',when=time.time(),files={k:pin(HOME/k) for k in ['src/tree.rs','trees.py','source.py','compile_tree.py','bridge.py','field.py','native.py','pilot_tree.py','envtree.py','job.py']})
    print(save('lock.json',cfg))
times=ct.windll.kernel32.GetProcessTimes
times.argtypes=[wt.HANDLE]+[ct.POINTER(ct.c_uint64)]*4
def cpu(h):
    a=[ct.c_uint64() for _ in range(4)]
    assert times(int(h._handle),*[ct.byref(x) for x in a])
    return 100*(a[2].value+a[3].value)+time.thread_time_ns()
def run(width,ctx):
    cfg=valid()
    arms=ARMS
    def worker(k):
        with service(BUILD) as h,service(OLD) as u:
            warm=get('old.gz')[0]
            for a in arms:policy(h,u,warm,a,235)
            for idx,r in list(enumerate(selected()))[k::width]:
                q=OUT/ctx/(r['rank']+'.gz')
                if q.exists():continue
                guard()
                group={}
                for j in ([0] if width==1 else range(1,8)):
                    salt=number('tree-field',r['key'],j)
                    block={}
                    off=(idx+j)%len(arms)
                    for a in arms[off:]+arms[:off]:
                        target=u if a in ('G1','T','E2') else h
                        before=cpu(target)
                        b=policy(h,u,r,a,salt)
                        b['job_cpu']=b['cpu'];b['cpu']=cpu(target)-before
                        block[a]=b
                    group[j]=block
                save(q,dict(key=r['key'],runs=group))
                print(ctx,idx,r['rank'],flush=True)
    with ThreadPoolExecutor(width) as pool0:list(pool0.map(worker,range(width)))
def load(r):
    v={}
    for name in ['single','multi']:
        obj=get(f"{name}/{r['rank']}.gz")
        assert obj['key']==r['key']
        v.update(obj['runs'])
    return [v[str(k)] for k in range(8)]
if __name__=='__main__':
    for a in sys.argv[1:]:
        if a=='lock':lock()
        else:run(1 if a=='single' else 8,a)
