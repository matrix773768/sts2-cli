"""Frozen readers. Policy inputs contain public menu fields only."""
from od_build import *
import gzip,csv,orjson
sys.path.insert(0,str(D.with_name('outer-replay-12')))
sys.path.insert(0,str(D.with_name('outer-search-1')))
import risk12 as r,rp_learn12 as train
from risk12 import torch,np
from rp_query7 import ALL,region
from os1_policy import act as search
from functools import lru_cache
from deploy_check import choose
ROOT=Y.parents[1]
RP14=ROOT/'outer-replay-14/main'
SEEDS=r.RUNS
def readj(p):
    return orjson.loads(gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes())
def result(n,p):return D.with_name('outer-replay-'+str(n))/'results'/p
def rows(n,p):
    with result(n,p).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
@lru_cache(1)
def rule():
    s=readj(D.with_name('outer-search-1')/'results/branch/policy.json.gz')['rule']
    assert s==readj(ROOT/'outer-search-1/night01/models/dev-learn-hold.json')
    return s
@lru_cache(1)
def nets():
    torch.set_num_threads(1)
    out={a:[] for a in 'VMND'}
    ref=readj(R.parent/'storage-2/deployment-weights.gz')['nets']
    for j,s in enumerate(SEEDS):
        net=r.load(s)
        assert r.fingerprint9(net)==ref['v7-'+str(s)]==next(z['hash'] for z in rows(9,'training.csv') if int(z['run'])==s and z['arm']=='V7')
        out['V'].append(net)
        for arm,k,expected in [('M','Mix-Card',[2250,3374,4499]),('N','Natural-Card',[4499,4499,3937])]:
            d=ROOT/'outer-replay-12/night-v3/model'/str(s)/k
            m=train.read_best(d)
            v=next(z for z in rows(12,'models.csv') if z['arm']==k and int(z['seed'])==s)
            assert int(v['chosen_step'])==expected[j] and v['file_sha']==readj(d/'selection.json.gz')['selected']['sha256']
            assert r.fingerprint9(m)==ref[f'{k}-{s}']==v['selected']
            out[arm].append(m)
        p=RP14/f'fits/full/{s}-B/4499.pt'
        c=readj(p.with_name('complete.json'))['checks'][-1]
        assert c['step']==4499 and c['file']==digest(p)
        data=torch.load(p,map_location='cpu',weights_only=True)
        assert data['decay'] and data['t']==4499
        m=r.load(s)
        m.load_state_dict(data['ema'],strict=True)
        assert r.fingerprint9(m)==c['observations'][1]['weight']==ref['D-'+str(s)]
        out['D'].append(m.eval())
    return out
LABELS=[f'PickCardReward {{ idx: Some({i}) }}' for i in range(3)]+['PickCardReward { idx: None }']
def qualify(q):
    p=q['public']
    if q['after']:return 'post_boss'
    if not q['boss'] or p['act'] not in [1,2] or q['boss'] not in ALL[region(p)][3:]:return 'no_risk'
    if q['bundle']:return 'bundle'
    if q['legal']!=LABELS or len(q['offers'])!=3 or q['mask'] is not None:return 'menu'
    if {'BingBong','BookOfFiveRings','LuckyFysh','PaelsWing'}.intersection(k for k,*_ in p['relics']):return 'listener'
    opts=q['decision']['candidates']
    if len(opts)!=4 or any(not o['projection'] for o in opts):return 'projection'
    for j,o in enumerate(opts):
        assert j==o['id'] and o['action']==q['legal'][j]
        deck=o['projection']['deck']
        if deck[:len(p['deck'])]!=p['deck'] or len(deck)!=len(p['deck'])+(j<3):return 'nonadditive'
        if j<3:
            c=deck[-1]
            if c['kind']!=q['offers'][j][0] or c['level']<int(q['offers'][j][1]) or c['enchantments']!=q['enchant'][j]:return 'binding'
    return 'candidate'
def decide(raw,base):
    a=np.asarray(raw,dtype=np.float64)
    assert a.shape==(3,4,4) and np.isfinite(a).all()
    z=((a[:,0]+a[:,1]+a[:,2])/3+a[:,3]).mean(0)/2
    best=int(z.argmin())
    return (base if z[base]==z[best] else best),z
def policy(arm,q):
    base=q['decision']['base']
    meta=dict(step=q['step'],base=base,choice=base,reason='legacy',boss=q['boss'],after=q['after'])
    if arm=='S':
        i,c=search(q,rule())
        meta.update(reason=c['reason'],choice=i)
    elif arm in 'VMND':
        meta['reason']=qualify(q)
        if meta['reason']=='candidate':
            p=q['public']
            enemies=ALL[region(p)][:3]+[q['boss']]
            states=[r.public8(dict(p,**o['projection']),'N') for o in q['decision']['candidates']]
            pack=r.batch([(s,e) for e in enemies for s in states],'cpu')
            a=np.stack([r.pred(n,pack).reshape(4,4) for n in nets()[arm]])
            i,z=decide(a,base)
            assert choose(a,base)[0]==i
            meta.update(choice=i,raw=a.tolist(),score=z.tolist(),enemies=enemies)
    return meta['choice'],meta
