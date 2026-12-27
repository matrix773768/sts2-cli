from narrow import *
PANEL=['G1','D1','W0','W15','B15','U640','C640','C160','R640','A1','A2','C130','E2']
SAMPLED=['A1','A2','C130']
NATIVE={'P':'P','r':'r','G':'G1','M':'W0','W':'W15','A':'D1','C':'C640'}
def roster():
    entries={r['rank']:r for r in pool()}
    return [entries[k] for k in get('main.json')['ids']]
def checkplan():
    old=valid()
    plan=get('main.json')
    assert plan['previous']==pin(OUT/'lock.json') and plan['design']==pin(DOC/'FULL_PLAN.md')
    assert all(pin(HOME/f)==h for f,h in plan['files'].items())
    assert all(pin(executable(k))==h for k,h in plan['exe'].items())
    assert plan['roster']==pin(DOC/'PANEL.csv') and plan['pool']==pin(OUT/'pool.gz')
    assert plan['arms']==PANEL and plan['native']==NATIVE
    return plan
def freeze():
    old=valid()
    excluded=set(old['ids'])|{r['rank'] for r in pilot()}
    allr=[r for r in pool() if r['rank'] not in excluded]
    rows=sum(([r for r in allr if r['room']==k][:n] for k,n in [('Normal',24),('Weak',4)]),[])
    assert len(rows)==len({r['donor'] for r in rows})==28
    assert not {r['donor'] for r in rows}.intersection(get('pool.gz')['excluded'])
    keys=Counter(sha(raw([r['code'],r['state']])) for r in pool()+get('old.gz'))
    assert all(keys[sha(raw([r['code'],r['state']]))]==1 for r in rows)
    table('PANEL.csv',[dict(rank=r['rank'],donor=r['donor'],key=r['key'],enemy=r['enemy'],room=r['room'],full=int(i<10)) for i,r in enumerate(rows)])
    files=['main_tree.py','physical.py','full.py','full_build.py','narrow.py','narrow_build.py','src/full.rs','src/narrow.rs']
    prior=sorted((OUT/'single').glob('*.gz'))
    assert len(prior)==17
    spec=dict(previous=pin(OUT/'lock.json'),base=BASE,ids=[r['rank'] for r in rows],tier='L+',arms=PANEL,physical=[r['rank'] for r in rows[:10]],
             native=NATIVE,files={k:pin(HOME/k) for k in files},exe={k:pin(executable(k)) for k in [FULL,NARROW,BUILD]},
             pool=pin(OUT/'pool.gz'),roster=pin(DOC/'PANEL.csv'),design=pin(DOC/'FULL_PLAN.md'),g1=verify_weight('G1'),
             previous_records={f.name:pin(f) for f in prior},when=time.time())
    print(save('main.json',spec))
@contextmanager
def hosts():
    with ExitStack() as stack:yield {k:stack.enter_context(service(k)) for k in [OLD,BUILD,FULL,NARROW]}
def runone(host,r,a,salt):
    fast=a in ['G1','E2'];sample=a in SAMPLED;thin_arm=a[0] in 'WB'
    h=host[OLD if fast else BUILD if sample else NARROW if thin_arm else FULL]
    start=cpu(h)
    if fast or sample:b=policy(host[BUILD],host[OLD],r,a,salt)
    elif thin_arm:b=thin(h,r,a,salt)
    else:b=battle_full(h,r,a,salt)
    b['job_cpu']=b['cpu'];b['cpu']=cpu(h)-start
    return b
def run(mode):
    checkplan()
    workers=1 if mode=='solo' else 8
    def worker(k):
        with hosts() as host:
            for a in PANEL:runone(host,get('old.gz')[0],a,47215)
            for i,r in list(enumerate(roster()))[k::workers]:
                for j in ([0] if mode=='solo' else range(1,8)):
                    file=f"{mode}/{r['rank']}-{j}.gz"
                    if (OUT/file).exists():continue
                    guard()
                    shift=number('complete-outer',r['key'],j)
                    start=(i+j)%len(PANEL)
                    batch={a:runone(host,r,a,shift) for a in PANEL[start:]+PANEL[:start]}
                    save(file,dict(key=r['key'],runs=batch))
                    if not j or j==7:print(mode,i,r['rank'],round(sum(b['wall'] for b in batch.values())/1e9,1),flush=True)
    with ThreadPoolExecutor(workers) as ex:list(ex.map(worker,range(workers)))
def group(r,j):
    d=get(('solo' if j==0 else 'many')+'/'+r['rank']+'-'+str(j)+'.gz')
    assert d['key']==r['key'] and set(d['runs'])==set(PANEL)
    return d['runs']
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg=='lock':freeze()
        else:run(arg)
