"""Optional first-act five-offer experiment. The chance model uses training histories only."""
from rp_export7 import *
from rp_audit7 import phase
from chance7 import oracle,rollout,digest,advance,from_archive
from metrics7 import paired
from collections import defaultdict
from statistics import fmean
from rp_query7 import source,menu_windows,qualify,FIX
FUT=JOB/'future'
PANEL=FUT/'panel'
SNAP=FUT/'locked.json.gz'
RULE=FUT/'protocol.json'
POOL=FUT/'pool.json.gz'

def eligible(role,seed):
    v=fast(LIB/f'{seed}.json.gz')['summary']
    assert v['role']==role and v['origin']=='natural'
    if not v['root'] or v['root'][0][1]<5:
        return None,'too_short'
    ref=v['ref']
    d=fast(open_pin(ref))
    d=d.get('record',d)
    assert d['verified'] and d['seed']==seed and d['identity']==FIX
    w=d['world']
    window=menu_windows(w,1)[:5]
    u=source(seed,role,ref,w,window[0][0],[m for r,m in window])
    u.update(id=f'{seed}-1-chance',kind='chance',eligible_count=v['root'][0][1])
    reason=qualify(u)
    if reason:
        return None,reason
    for menu in u['menus']:
        if any(o['display']!=o['stored'] for o in menu['options'][:3]):
            return None,'modified_add'
    if any(k in ('MoltenEgg','ToxicEgg','FrozenEgg','BookOfFiveRings') for k,n,a in u['start']['native_counters'] if a):
        return None,'listener'
    return u,'admit'

def offers(u):
    return [[o['stored'] for o in menu['options']] for menu in u['menus']]

def panel():
    gate(500000000)
    assert (JOB/'audit/confirm.json.gz').is_file() and not RULE.exists()
    roster=[(role,s) for role,s,h in assignments() if not h and role in ('train','held')]
    assert Counter(r for r,s in roster)=={'train':80,'held':40}
    spec=dict(at=now().isoformat(),design=pin(FROZEN),primary=pin(PH/'confirm/closed.json.gz'),
      model=pin(CHOICES),roster=roster,domain='chance',n=16,all_roots='first five ordinary A1 combat offers. Exclude nonidentity hooks.',
      enemy='first elite in registered regional order, full HP',actor='progress at locked checkpoint, fixed prefix greedy',
      donors='natural train, same region and position, unweighted whole suffix, hash sample without replacement',
      comparisons='D1 vs D3 vs D5, D3 16 samples and D5 8 samples. Root 512 queries each for D3,D5. No intermediate costs.',
      response='lock all root decisions before first reveal. Greedy on each revealed menu for all four roots. Replan rolling separately.',
      limitations='post-P0 exploratory same held parents, hidden suffix at decision boundary, new combat domain only')
    print(put5(RULE,spec),flush=True)
    bank=defaultdict(list)
    held=[]
    disposition=[]
    for role,s in roster:
        u,why=eligible(role,s)
        disposition.append(dict(role=role,seed=s,outcome=why))
        if not u:continue
        if role=='train':
            bank[u['region']].append(dict(id=s,offers=offers(u)))
        else:
            held.append(put5(PANEL/(u['id']+'.json.gz'),u))
    assert len(held)>0 and len(bank)==2 and min(len(x) for x in bank.values())>=16
    print(len(held),{k:len(v) for k,v in bank.items()},put5(POOL,dict(bank=dict(bank),held=held,disposition=disposition)),flush=True)

def lock_chance():
    gate(500000000)
    assert not SNAP.exists() and not (DATA/'chance').exists()
    torch.set_num_threads(1)
    roll=fast(POOL)
    atlas=fast(WEIGHTS)['meta']['atlas']
    decide=oracle(roll['bank'],atlas,from_archive())
    rows=[]
    for ref in roll['held']:
        u=fast(open_pin(ref))
        e=ALL[u['region']][0]
        item=rollout(decide,u['start'],offers(u),e)
        t=dict(id=u['id'],group='chance',enemy=e,hp='full',n=16,prob=1,moves=item['moves'],role='held',seed=u['seed'])
        rows.append(dict(t=t,record=item,root=ref))
        print('closed plan',len(rows),len(roll['held']),e,len(t['moves']),now(),flush=True)
    plan=make_plan('chance',[v['t'] for v in rows])
    print(put5(SNAP,dict(rule=pin(RULE),pool=pin(POOL),at=now().isoformat(),rows=rows,n=plan['n'])),flush=True)

def run_chance(n):
    lock=fast(SNAP)
    assert [v['t'] for v in lock['rows']]==items('chance')
    with ProcessPoolExecutor(n) as pool:
        assert run_tasks('chance',pool,n,CUTOFF)['complete']
def read_chance():
    gate(300000000)
    phase('chance',None)
    lock=fast(SNAP)
    data,bill=data_for('chance')
    assert datetime.fromisoformat(lock['at']).timestamp()<fast(open_pin(bill['lock']))['start']
    complete={d['t']['id']:d for d in data}
    summary=[]
    examples={}
    for r in lock['rows']:
        k=r['t']['id']
        u=fast(open_pin(r['root']))
        examples[k]=compact(u)
        if k not in complete:continue
        b=complete[k]
        assert b['t']==r['t']
        t=b['t']
        records=r['record']
        l=np.array([z['net'] for z in b['rows']]).reshape(-1,t['n']).mean(1)
        mm=np.array([1-z['won'] for z in b['rows']]).reshape(-1,t['n']).mean(1)
        for tag in ['common','rolling']:
            for key in ('1','3','5'):
                trial=records['first'][key]
                action=trial['chosen']
                greedy=records['first']['1']['chosen']
                pos=action if tag=='common' else t['moves'].index(records['rolling'][key]['actions'])
                path=[trial]+(records['rolling'][key]['steps'] if tag=='rolling' else [])
                summary.append(dict(seed=u['seed'],act=1,id=k,enemy=t['enemy'],mode=tag,depth=int(key),root=action,
                    sequence=t['moves'][pos],changed=int(action!=greedy),different=int(pos!=greedy),
                    net=float(l[pos]),death=float(mm[pos]),gain=float(l[greedy]-l[pos]),
                    death_pp=float((mm[pos]-mm[greedy])*100),regret=float(l[pos]-l[:4].min()) if tag=='common' else None,
                    seconds=sum(v['seconds'] for v in path),calls=sum(v['calls'] for v in path),leaves=sum(v['leaves'] for v in path)))
    results=[]
    for mode in ('common','rolling'):
        for d in [1,3,5]:
            v=[x for x in summary if x['mode']==mode and x['depth']==d]
            a=paired(v,'gain')
            p=paired(v,'death_pp')
            results.append(dict(mode=mode,depth=d,**a,death_delta=p['delta'],death_lo=p['lo'],death_hi=p['hi'],
                net=fmean(t['net'] for t in v),death=fmean(t['death'] for t in v),
                changed=sum(x['changed'] for x in v),different=sum(x['different'] for x in v),
                regret=fmean(x['regret'] for x in v) if mode=='common' else None,
                seconds=fmean(t['seconds'] for t in v),calls=fmean(t['calls'] for t in v),leaves=fmean(t['leaves'] for t in v)))
    put(OUT/'chance.json.gz',dict(data=data,bill=bill,lock=lock,protocol=fast(RULE),pool=fast(POOL),
        examples=examples,audit=fast(JOB/'audit/chance.json.gz'),phase=fast(PH/'chance/closed.json.gz')))
    write_csv(OUT/'search.csv',results)
    write_csv(OUT/'search_pairs.csv',summary)
    for a in results:print(a['mode'],a['depth'],a['delta'],a['lo'],a['hi'],a['different'])

if __name__=='__main__':
    for mode in sys.argv[1:]:
        if mode=='panel':panel()
        elif mode=='lock':lock_chance()
        elif mode=='report':read_chance()
        elif mode.startswith('run'):run_chance(int(mode[3:]))
        else:raise ValueError(mode)
