"""ODP1 engine. The only policy replacement is at card reward callbacks."""
from od_build import *
sys.path.insert(0,str(D.with_name('combat-order-1')))
import live_co as co,service1,rp_collect,review1
from live_co import nv,paired,arena,W
from od_models import policy,readj,orjson,nets,rule
import gzip,traceback,gc
from collections import Counter
from multiprocessing.util import Finalize
TAG=26121911
def slot():
    p=WORK/'work'/f'{os.getpid()}-{time.time_ns()}'
    p.mkdir(parents=True)
    return p
def key(x):return hashlib.sha256(orjson.dumps(x,option=orjson.OPT_SORT_KEYS)).hexdigest()
def runtime(y,original=False):
    global WORK
    WORK=y
    check(y)
    service1.work=slot
    ref=readj(CO/'train/frozen.json')['models'][0]
    assert co.pin(CO/'train/frozen.json')==readj(CO/'final.json')['training']
    assert ref['sha256']=='dd8ee9137336bb14b4cae4146dbc1d02ccd57732e07fc9c8dd99fb06c4162214'
    if not original:co.binary=lambda:co.open_pin(readj(y/'build.json')['binary'])
    co.natural({TAG:ref})
    lab=nv.LAB
    assert lab.ids[W]==co.WEIGHT['hash']
    return lab
def outside(seed,w,scope,*,act2):
    lab=nv.LAB
    native,=lab.outer_proof.check([nv.p.full(seed,ov_transcript=w['tape'])])
    trace=native['ov_transcript']
    assert trace['steps']==w['steps'] and trace['end']==w['ov_end'] and trace['natural']==w['ov_fights']
    assert (w['status']=='Death')==(trace['status']=='Death')
    for x,y in zip(w['rows'],trace['outside'],strict=True):
        assert all(x[k]==y[k] for k in ('step','menu','mask'))
        assert x['ov_pre']==y['pre'] and x['ov_post']==y['post']
        n=x['action']
        assert n==w['tape'][x['step']] and n!=x['mask'] and 0<=n<len(x['menu'])
    return trace
def verify(seed,w,scope,*,act2):
    lab=nv.LAB
    outside(seed,w,scope,act2=act2)
    req={m['step']:m for m in lab.bridge.requests}
    seen=set()
    for x in w['rows']:
        d=x['ov']
        step=x['step']
        n=x['action']
        if d['kind']=='card' and lab.arm!='L':
            assert n==req[step]['choice'] and d['base']==req[step]['base']
            seen.add(step)
        else:assert n==d['base']
        if d['kind']=='fixed':continue
        opts=d['candidates']
        assert len(opts)==len({o['id'] for o in opts})
        assert all(o['id']!=x['mask'] and o['action']==x['menu'][o['id']] for o in opts)
        o,=[o for o in opts if o['id']==n]
        if o['projection']:
            for k,v in o['projection'].items():assert v==x['ov_post'][k],(seed,step,k)
        if d['kind']=='route':
            assert all(v['node'] in x['ov_pre']['moves'] for v in opts)
            assert w['maps'][x['pre']['map']][o['node']][0]==x['ov_post']['pos']
    assert seen==set(req)
    return req
def setup(original=False,full=True):
    lab=runtime(Y,original)
    if original:return
    old=lab.bridge.run
    def control(m):
        start=time.perf_counter_ns()
        n,receipt=policy(lab.arm,m)
        lab.od_cost+=time.perf_counter_ns()-start
        lab.od_inputs.append(m)
        return n,receipt
    def bridge(job,*a,**kw):
        lab.bridge.controller=control
        return old(dict(job,od=True,od_cards=lab.arm!='L'),*a,**kw)
    lab.bridge.run=bridge
    lab.verify_outside=verify
    if full:
        nets()
        rule()
def restore(w,entry):
    step=entry['step']
    path=w['tape'][:step+1]
    assert path[-1]==entry['edge']
    replay,=nv.LAB.boundary_proof.check([nv.p.full(w['world'],od_restore=path)])
    assert replay['entry']=={k:v for k,v in entry.items() if k not in ('edge','step','target','outcome')}
def play(seed,arm):
    lab=nv.LAB
    paired.select(W)
    lab.co=('ALL',96,TAG)
    lab.extract={}
    lab.arm=arm
    lab.od_inputs=[]
    lab.od_cost=0
    t=arena.cpu()
    a=lab.evaluation_world(seed,'Adapt')
    if not a['verified']:raise RuntimeError((seed,arm,a['status'],a.get('error')))
    a.update(lanes=dict(lab.calls),network=lab.ids[W],policy_ns=lab.policy_ns,od_ns=lab.od_cost)
    assert service1.valid(a,W)
    w=a['world']
    rp_collect.same(w,paired.TRACE.run(seed,w['tape']))
    for z in w['search_log']:
        if 'co' in z:
            assert z['co']['actor']==TAG and z['co']['limit']==96 and z['stats']['steps']<=96
    a.update(inputs=lab.od_inputs,cpu=arena.cpu()-t)
    return a
def probe():
    role=sys.argv[1]
    orig=role=='original'
    setup(orig,False)
    seed=readj(Y/'reservation.json')['roles']['parity'][int(sys.argv[2]) if len(sys.argv)>2 else 0]
    for arm in ('L' if orig else role):
        a=play(seed,arm)
        w=a['world']
        print(seed,arm,a['status'],len(w['rows']),Counter(x['reason'] for x in a['model_requests']),len(w.get('od_entries',[])),
              a['service_s'],a['cpu']/1e9,len(orjson.dumps(a)),flush=True)
        for entry in w.get('od_entries',[]):restore(w,entry)
        if a['inputs']:
            q=a['inputs'][0]
            print(q['legal'],q['boss'],q['enchant'],flush=True)
if __name__=='__main__':probe()
