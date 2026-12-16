"""RP9 trial allocation. All held roots, control and sampling choices are fixed before collection."""
from domain9 import *
from rp_panel8 import block,library,enemies,fast,ALL,DES,PLAN,put5
from rp_origins7 import identity,collect,ProcessPoolExecutor
from rp_register7 import register
from collections import Counter
from functools import lru_cache

PR=EIGHT/'results'
TEST=DES/'blind.json.gz'
LOCK=DES/'choices.json.gz'
GROUPS=DES/'groups.json.gz'
R=HERE/'results'
MODELS9=('V7','V999','M999','M999-N','M999-P','Hybrid','resource')
PHASES9={'primary':'N','replica':'N','direct':'H','hcheck':'H'}
RULES=dict(arms=list(MODELS9),primary='M999-P',against='V7',seeds=[91061,92317,93871],
    draws=[91643,92731,93427],steps=2048,check=128,groups=32,batch=128,lr=.00035,wd=.01,clip=2.,ratio=.01,
    pair_weight=1.,scale_floor=20,engine='BV64 / RP8 stage8b / O96-SF8',arms_per_group=4,
    worlds=48,keys=8,panels=PHASES9,domain='menu9',probability_per_tier=1/3,
    map='one eligible RP7 menu7 hash per reached act; per local tier first risk7-allocation hash with menu9-held',
    tie='lowest original action index, even on permutation. Measurement ties share credit.',
    cadence='Complete group permutation then world uniform, group uniform within world. Coupled arms.',
    criterion='Earliest minimum mean dev full N cost, by world on singles; no other checkpoint selection.',
    primary_test='primary N8. V7 minus M999-P net damage. Average choices across seeds, enemy, menu, act, world. 10000 whole-world draws. Lower bound > 0 and replica same sign.',
    cost='mean N loss in HP, death difference = evaluated minus control',
    secondary='independent replica N8. All eligible roots get direct H8; H8 held repeat separately. Never merge into primary.',
    near_range_hp=0.1,after='No promotion. Past two-menu matrices and dev sequences are diagnostics only.',
    shrink='No replacement of failed panels. If short on time omit hcheck then direct then complete fewer seeds before locking.')
def old_domains():
    p7=fast(SEVEN/'results/partition.json.gz')
    p=p7['partition']
    q=read(open_pin(p['prior']))
    earlier=q['prior']+sum(q['domains'].values(),[])+p['canon']+p7['extra']['canon']+p7['more']['order']
    p8=fast(PR/'partition.json.gz')['plan']
    enc=[identity(i) for start,n in p8['prior']['encoder'] for i in range(start,start+n)]
    assert sig(earlier)==p8['prior']['digest'] and sig(enc)==p8['prior']['digest_encoder']
    known=earlier+p8['canon']
    assert len(known)==732
    assert all(identity(z['seed'])==z for z in known)
    return known,enc

def allocation():
    known,enc=old_domains()
    worlds=[1740000000+int(sig(['menu9',HEAD,'held',j]),16)%19000000 for j in range(RULES['worlds'])]
    new=list(map(identity,worlds))
    for name in ('seed','canon','low32','master'):
        keys={v[name] for v in new}
        assert len(keys)==len(new) and not keys & {v[name] for v in known+enc}
    p8=fast(PR/'partition.json.gz')['plan']
    return dict(head=HEAD,policy=sha(POLICY),frozen=sha(CONTRACT),order={'held':worlds},old=p8['old'],
         historical=dict(count=len(known),hash=sig(known),encoder=len(enc),enc_hash=sig(enc)),
         canon=new,rules=RULES,base=pin(EIGHTH/'closed.json'),prior=pin(JOB/'previous.json'),
         backend=pin(JOB/'stage8b/backend.json'))

def make_plan():
    gate(1200000000)
    assert not LOCK.exists()
    alloc=allocation()
    if not PLAN.exists():
        print(put5(PLAN,dict(alloc,when=now().isoformat())))
    assert dict(read(PLAN),when=None)==dict(alloc,when=None)
    print('allocation',len(alloc['canon']),alloc['historical'],sig(RULES),flush=True)

def make_tasks(db,order):
    groups={g:[] for g in PHASES9}
    # Persisted JSON dictionaries are key-sorted. Replay the original assignment order.
    rank={s:i for i,s in enumerate(order)}
    for u in sorted(db.values(),key=lambda r:(rank[r['seed']],r['act'])):
        assert u['kind']=='one' and u['role']=='held' and len(u['menus'])==1
        pair=enemies(u,'menu9-held')
        roster=ALL[u['region']]
        assert pair[0] in roster[:3] and pair[1] in roster[3:]
        for e in pair:
            for g,h in PHASES9.items():
                t=block(u,e,g,RULES['keys'],h,tag=f"menu9/{g}/"+u['id'])
                assert t['moves']==[[0],[1],[2],[3]]
                groups[g].append(t)
    return groups

def recover(workers):
    gate(2000000000)
    plan=read(PLAN)
    assert plan['rules']==RULES and not LOCK.exists()
    held=plan['order']['held']
    if TEST.exists():
        assert fast(TEST)['plan']==pin(PLAN)
        return
    collect(workers,['held'])
    with ProcessPoolExecutor(workers) as pool:
        subjects=list(pool.map(register,[('held',s,False) for s in held]))
    db={}
    for s,sub in zip(held,subjects,strict=True):
        assert sub['seed']==s
        for u in library(s).values():
            if u['kind']=='one':
                assert u['id'] in sub['eligible'] and u['seed']==s
                db[u['id']]={k:v for k,v in u.items() if k!='public'}
    tasks=make_tasks(db,held)
    print('allocated, eligible worlds, menus',len(held),len({u['seed'] for u in db.values()}),len(db),
          Counter(u['region'] for u in db.values()),flush=True)
    print('rejections',Counter(r for x in subjects for _,r in x['rejected']),flush=True)
    print(put5(TEST,dict(units=tasks,subjects=subjects,db=db,plan=pin(PLAN),at=now().isoformat())))
if __name__=='__main__':
    make_plan()
    if len(sys.argv)>1:recover(int(sys.argv[1]))
