"""Freeze native assignments, original paths, CPU score tables and single draws."""
from rp_roots11 import *
from rp_locks10 import cpu,keylist,isolated
from rp11_reference import lottery

def roster(db,subjects):
    items=[]
    for t in subjects:
        if t['status']!='accepted':continue
        u=db[f"{t['seed']}-{t['act']}-d3"]
        sq,kp=lottery(str(u['seed']))
        for j,e in enumerate(enemies(u,'eleven-regional')):
            assert e in ALL[u['region']][j*3:j*3+3]
            items.append(dict(id=u['id'],seed=u['seed'],act=u['act'],region=u['region'],enemy=e,
                history=terms(u),n=len(u['start']['deck']),floor=u['menus'][0]['floor'],
                tier=e.split('_')[-1],horizon=3,H=False,square=sq,pair=kp))
    return items

def tasks(items,settings):
    subset=sorted({t['seed'] for t in items},key=lambda s:sig(['prefix11',s]))[:settings.get('prefix',0)]
    plans={}
    for g,n in settings['phases'].items():
        plans[g]=[dict(g=g,id=v['id'][:-1]+str(d),seed=v['seed'],enemy=v['enemy'],depth=d,root=v['id'],n=n,
            tag='eleven/'+g+'/'+v['id'],arms='N',moves=[list(p) for p in seq(d)[i:i+4]])
            for d in (3,1,2) for v in items if d==3 or v['seed'] in subset for i in range(0,4**d,4)]
    return plans

def isolate(keys):
    saved=isolated(keys)
    old=[t for role in ['five','pilot','held'] for t in fast(TEN/'results'/f'{role}.json.gz')['lock']['keys']]
    for tag in ('key','actor'):
        s={str(x[tag]) for x in keys}
        assert len(s)==len(keys) and not s&{str(x[tag]) for x in old}
    return dict(**saved,rp10=len(old))
def compute(panel,role,settings):
    group=roster(panel['db'],panel['subjects'])
    assert group
    plans=tasks(group,settings)
    keys=keylist(panel['db'],plans)
    p,t=cpu(panel['db'],group,fast(PR/'lock.json.gz'))
    if role=='held':
        from rules11 import fixed
        p['methods']=fixed(p)
        if settings['fit']:
            from rp_fit11 import predict
            p['extra']=predict(panel,p)
    return dict(prediction=p,keys=keys,tasks=plans),t

PILOT=dict(phases={'PN':4})
def lock(role):
    gate(600000000)
    assert role in ('pilot','held') and (JOB/'previous.json').exists()
    assert not (JOB/'samples'/('PN' if role=='pilot' else 'A')).exists()
    gc.disable()
    settings=PILOT if role=='pilot' else read(PLAN)['rules']
    if role=='held':
        for f,h in read(PLAN)['scripts'].items():assert sha(HERE/f)==h
    result,t=compute(fast(paper(role)),role,settings)
    proof=isolate(result['keys'])
    print(role,t,len(result['keys']),len(result['prediction']['results']),flush=True)
    value=dict(**result,clocks=t,time=now().isoformat(),isolation=proof,settings=settings,
          inputs=pin(paper(role)),prior=pin(JOB/'previous.json'),allocation=pin(PLAN) if role=='held' else None)
    print(put5(lockfile(role),value),flush=True)

if __name__=='__main__':lock(sys.argv[1])
