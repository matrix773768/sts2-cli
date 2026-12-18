"""Run both versions from floor one; all side effects follow each version's own tape."""
from natural import *
import arena
from arena import nv,paired,Trace,Finalize,ProcessPoolExecutor
from rp_trace import same
def runtime_n():
    p=ROOT/'work'/f'{os.getpid()}-{time.time_ns()}'
    p.mkdir(parents=True);return p
def setup(ck,hash_expected):
    arena.runtime=runtime_n
    arena.setup({NAME:ck})
    assert nv.LAB.ids[NAME]==hash_expected and nv.LAB.ids[NAME]!=nv.LAB.ids['P0']
def first(w):
    return next((o for o in w['ov_fights'] if o['entry']['act']==2 and o['room'] in TIERS),None)
def single(s,name):
    paired.select(name)
    x=nv.LAB.evaluation_world(s,'Old' if name=='P0' else 'Adapt')
    x.update(lanes=dict(nv.LAB.calls),network=nv.LAB.ids[name])
    assert x['verified'] and x['verification']=='FULL',x.get('error')
    p=x['proof'];w=x['world'];r=x['result']
    assert p['actual'] and p['outside'] and x['seed']==w['world']==s
    assert r['arm']=='B2-NBC' and r['tape']==w['tape'] and not r['invalid']
    for k in ('b','c'):
        assert p['counts'].get(k+'_submitted',0)==p['counts'].get(k+'_passed',0)
        assert p['counts'].get(k+'_quotes',0)==len(r[k+'_receipts'])
    if x['status'] in ('Death','Boss2Clear'):same(w,paired.TRACE.run(s,w['tape']))
    for k,v in x['lanes'].items():
        lane,act,g,typ=k.split('/')
        assert (lane==NAME)==(name==NAME and act=='2' and g in TIERS)
    return x
def one(args):
    phase,s=args
    check_now()
    path=ROOT/phase/f'{s}.json.gz'
    if path.exists():
        z=obj(path);assert z['seed']==s and z['paired']
        return pin(path)
    order=sorted(['P0',NAME],key=lambda name:sig(['CT1N-order-v1',s,name]))
    data={};t=time.perf_counter()
    try:
        for n in order:data[n]=single(s,n)
        x,y=data['P0'],data[NAME];a=x['world'];b=y['world']
        for milestone in ('boss1','act2_open','act2_ready'):
            assert a['act2_milestones'][milestone]==b['act2_milestones'][milestone]
        h=first(a);assert h==first(b)
        stop=h['step'] if h else len(a['tape'])
        assert a['tape'][:stop]==b['tape'][:stop]
        assert nv.settled_contents(a,stop)==nv.settled_contents(b,stop)
        if not h:assert a['tape']==b['tape'] and a['ov_end']==b['ov_end'] and x['status']==y['status']
        if phase=='pilot':nv.compare_first(x,y)
        return put(path,dict(seed=s,paired=True,order=order,arms=data,through=stop,wall=time.perf_counter()-t))
    except BaseException:
        put(ROOT/'exceptions'/f'{s}-{time.time_ns()}.json.gz',dict(seed=s,order=order,error=traceback.format_exc(),partial=data))
        raise
def main(phase):
    q=obj(PLAN);assert phase in ('pilot','confirmation')
    # The pilot compared the final Boss2 event too. That event is the treatment outcome.
    assert q['code']==dict(version(),**{'rp_pairs.py':sha(ROOT/'pilot-version.py.txt')})
    revision=stable(ROOT/'execution.json',dict(plan=pin(PLAN),code=version(),pilot=pin(ROOT/'pilot-version.py.txt'),
                     correction='Compare only pre-treatment milestones. Boss2 is an outcome. Same weights, seeds and analysis.'))
    if phase=='confirmation':
        pilot=read(ROOT/'pilot.json')
        assert len(pilot['raw'])==8 and pilot['plan']==pin(PLAN)
        assert free()>105000000000+max(t['bytes'] for t in pilot['raw'])*2048+1000000000
    ck=q['weight'];seq=q['roles'][phase];t=time.perf_counter();refs=[]
    with ProcessPoolExecutor(q['workers'],initializer=setup,initargs=(ck['ckpt'],ck['hash'])) as pool:
        for i,ref in enumerate(pool.map(one,[(phase,s) for s in seq]),1):
            refs.append(ref)
            if i in (1,8,len(seq)) or i%64==0:print(phase,i,round(time.perf_counter()-t,2),free(),flush=True)
    print(put(ROOT/f'{phase}.json',dict(plan=pin(PLAN),revision=revision,raw=refs,wall=time.perf_counter()-t,at=now().isoformat())),flush=True)
if __name__=='__main__':main(sys.argv[1])
