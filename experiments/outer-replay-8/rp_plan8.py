"""Allocate whole worlds. Only the old blind test is relabelled for outcome-selected regression."""
from domain8 import *
from rp_origins7 import identity,once_seed,collect,PLAN,put5,ProcessPoolExecutor,Counter
from rp_register7 import register,fast
from rp_query7 import ALL
OLDOUT=SEVEN/'results'

def plan():
    gate(1000000000)
    pp=fast(OLDOUT/'partition.json.gz')
    p=pp['partition']
    q=read(open_pin(p['prior']))
    seen=q['prior']+sum(q['domains'].values(),[])+p['canon']+pp['extra']['canon']+pp['more']['order']
    domains=fast(OLDOUT/'training.json.gz')['meta']['mapping']['domains']
    oldencoder=[identity(i) for a,n in domains for i in range(a,a+n)]
    roles={r:p['order'][r]+p['old'].get(r,[]) for r in ['engineering','train','dev']}
    roles['train'] += [d['seed'] for d in pp['more']['order']]
    roles['target']=p['order']['held']
    eng=fast(SEVENTH/'engineering/sources.json.gz')
    assert {v[1]['seed'] for v in eng.values()}<=set(roles['engineering'])
    old=sum(roles.values(),[])
    assert len(set(old))==len(old) and set(old)<={x['seed'] for x in seen}
    order={a:[1820000000+int(sig(['vital8',HEAD,a,i]),16)%20000000 for i in range(n)]
           for a,n in [('pilot',24),('held',48),('late',128)]}
    new=[identity(s) for s in sum(order.values(),[])]
    for k in ('seed','canon','master','low32'):
        assert len({x[k] for x in new})==len(new)
        assert not {x[k] for x in new}&{x[k] for x in seen+oldencoder}
    print(put5(PLAN,dict(at=now().isoformat(),head=HEAD,policy=sha(POLICY),source=pin(SEVENTH/'closed.json'),
        old=roles,order=order,canon=new,prior=dict(n=len(seen),digest=sig(seen),encoder=domains,digest_encoder=sig(oldencoder)),
        pilot='all common complete RP7 held N groups H4+4, new pilot N/H4+4 per local elite and boss. No replacement.',
        gate='24/24 valid, all-dead H top-vs-average >0 even deleting best world. Stop expansion if natural N savings vs uniform < -1 HP in both directions or a replicated mechanism inversion.',
        eligibility='RP7 menu_windows+register, menu7 hash per act, one each tier by risk7-allocation tag r8-<role>. Supplement act3 only.',
        confirm='held then separate late, N8 per action minimum, same size independent repeat as funded. H calibration by fixed world prefix. First argmin ties.',
        train='full HP RP7 training menus only, all moves, all exact keys, strata by world. Exclude real snapshots without menus. Matched complete blocks only.',
        fallback='scale by world prefixes or drop repeat/combos, never replace individual failures.')))
    print('prior',len(seen),len(oldencoder),'allocated',len(new),flush=True)

def start(n,groups):
    if not PLAN.exists():
        plan()
    collect(n,groups)
    jobs=[(r,s,False) for r in groups for s in read(PLAN)['order'][r]]
    with ProcessPoolExecutor(n) as ex:
        a=list(ex.map(register,jobs))
    for g in groups:
        print(g,Counter(k.split('-')[1] for v in a if v['role']==g for k in v['eligible'] if k.endswith('-one')))
    print('rejected',Counter(msg for v in a for _,msg in v['rejected']))
if __name__=='__main__':
    start(int(sys.argv[1]),sys.argv[2:])
