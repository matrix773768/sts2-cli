"""Read-only eligibility for training and separate evaluation streams."""
from lab11 import *
from bridge_f10 import h,j,n,public7,truth7,play7,matches7,ring7,f7
assert h.H==H and h.W==W
def entry(r):
    return h.bdata(r)
def subset(g):
    return [(r,entry(r)) for r in records(g)]
def jobs(g):
    assert g in ('train','dev','fixed')
    a=OLDW/f'jobs/{g}.gz'
    assert digest(a)==get(OLDD/(g.upper()+'JOB.json'))['plan']['sha']
    p={r['id']:r for r in records(g)}
    for i,job in enumerate(get(a)):
        assert job['case'] in p
        yield i,p[job['case']],job
class Probe:
    def __init__(self):
        self.old=None
        exe=H/'build/lab/label.exe'
        assert digest(exe)==get(exe.parent/'manifest.json')['sha']
        self.proc=subprocess.Popen([exe],stdin=-1,stdout=-1,env=dict(os.environ,RUST_MIN_STACK='16777216'))
    def __call__(self,b,tape,at=None,key=None,solve=True,cap=256):
        cmd=dict(tape=tape,at=at,key=key,solve=solve,cap=cap)
        if self.old!=b:
            cmd.update(seed=b['seed'],prefix=b['prefix'])
            self.old=b
        self.proc.stdin.write(orjson.dumps(cmd)+b'\n');self.proc.stdin.flush()
        return orjson.loads(self.proc.stdout.readline())
    def close(self):
        self.proc.stdin.close();assert self.proc.wait()==0
def tickets(g,limit='0',start='0',stride='1'):
    guard()
    seq=list(jobs(g));assert g in ('train','dev')
    cases={r['id']:b for r,b in subset(g)}
    todo=sorted(seq[:int(limit) or None][int(start)::int(stride)],key=lambda x:x[1]['id'])
    count=Counter();ts=time.monotonic()
    with closing(Probe())as pr:
        for i,r,jb in todo:
            dest=W/f"rep/{g}/{jb['root']}.gz"
            if dest.exists():continue
            lab=get(OLDW/f"labels/{g}/{jb['root']}.gz")
            assert lab['request']==sig(jb)
            b=cases[r['id']];out=[]
            for x in lab['records']:
                step=jb['step']
                seq=jb['prefix']+x['tape']
                assert seq[step:step+len(jb['words'][x['a']])]==jb['words'][x['a']]
                z=pr(b,seq,step,x['key'])
                assert z['end']==x['hp'],(z['end'],x['hp'])
                z['cuts']=[t for t in z['cuts'] if t['i']>=step]
                count.update(trajectories=1,c=len(z['cuts']),nodes=sum(t['n'][0] for t in z['cuts']),fail=sum(t['n'][2]for t in z['cuts']))
                out.append(dict(a=x['a'],u=x['u'],key=x['key'],tape=seq,**z))
            store(dest,dict(id=r['id'],i=i,donor=r['donor'],root=jb['root'],rows=out))
            count['jobs']+=1
            if count['jobs']%25==1:guard(False);print(i,g,count,time.monotonic()-ts,flush=True)
    log(H/f'rep{g}{time.time_ns()}.json',dict(count=count,seconds=time.monotonic()-ts,resources=guard(False)))
    print(count,time.monotonic()-ts)
def inspect():
    import inspect
    print(guard(),h.host5.HOST)
    r,b=next((r,b)for r,b in subset('dev')if r['cell']=='1Elite')
    with closing(n.start())as eng:
        print(eng.engine.lanes.keys())
        lane=eng.engine.lanes['B40']
        print(type(lane),inspect.getsource(lane.score)[:2200])
        print(inspect.getsource(eng.engine.run)[:1600])
        x=eng.run(b,j.cfg('Plan'))
        w=x['world'];print(w['settled'][0]['hp'],x['wall'],w['por']['cHead'],x['lanes'])
        print(w['search_log'][0]['f6'].keys())
        store(W/'trace/plan.gz',dict(r=r,b=b,x=x))
if __name__=='__main__':
    if sys.argv[1]=='inspect':inspect()
    else:tickets(*sys.argv[1:])
