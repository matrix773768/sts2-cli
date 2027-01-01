"""Confirm before any historical panel redecisions and before independent labels."""
from play121 import *
from fixed11 import same
def select():
    public=read(old.H/'fixed.gz')
    groups=defaultdict(list)
    for i,r,t in public:
        groups[r['cell'],int(t['step']>0)].append((i,r,t))
    seen=set();picks=[]
    for key,group in sorted(groups.items(),key=lambda d:(len(d[1]),d[0])):
        group.sort(key=lambda a:sig([121,'phase',key,a[2]['root']]))
        for _ in range(4):
            choose=next((j for j,x in enumerate(group)if x[1]['donor']not in seen),0)
            i,r,t=group.pop(choose)
            picks.append(i);seen.add(r['donor'])
    assert len(set(picks))==32 and len(seen)>=12
    return sorted(picks),public
def confirm():
    guard();picks,public=select()
    weights={};costs=[]
    for i in [120,121,122]:
        for a in 'CNM':
            key=f'{a}{i}';p=BASE/f'models/{key}';v=read(p/'train.gz')
            weights[key]=digest(p/'240.pt')
            assert weights[key]==v['snapshots']['240']['hash'] and len(v['steps'])==240
        weights[f'F{i}']=digest(F/f'models/KB_{i}_full/value.pt')
    weights['H']=digest(F/'evidence/beta.json')
    for row in (W/'wire/pilot').glob('*.gz'):
        for a,v in read(row).items():costs.append([a,v['y']['seconds']])
    for p in (W/'wire/chain').glob('*/audit.gz'):
        r=read(p);assert len(read(p.parent/'bounded.gz'))==len(PUBLIC)
        assert set(r['ordinary'])=={'Q5','Q6','R1','R2','R3','R4'}and r['gap']<=.0002
    assert len(list((W/'wire/chain').glob('*/audit.gz')))==2
    assert all((W/f'exports2/{phase}_{j}.npz').exists()for phase in ('joint','pre')for j in (1,2))
    print('confirmation',picks,len({r['donor']for i,r,t in public if i in picks}),flush=True)
    lock('confirm',weights=weights,arms=ARMS,anchor=120,step=240,train=digest(W/'training.json'),costs=costs,
        code={p.name:digest(p)for p in E.iterdir()if p.suffix in ('.py','.rs')},records=digest(old.H/'fixed.gz'),
        lineup=[[i,r['id'],r['donor'],r['cell'],t['root'],t['step']]for i,r,t in public],subset=picks,
        independent='First four per public cell x initial/later, deterministic hash 121, prefer uncovered donors, rare strata first. No score. 16 per unique commitment. Prefix then pre-reveal word then ordinary Plan after reveal, pending and fallback inclusive.',
        primary='M-N per paired donor R family, H-B MAE common post historical. Fresh HP M-Plan then M-N M-C H-F. Positive HP better. Delta cost and MAE negative better. 10000 donor bootstrap paired PCG64(121), leave-one donor.',
        cost='seconds to first Plan final incl prefix and network, whole continuation wall, only first action block scored. Base Plan policy same cap and menus. H additional F12 planning and simulations. concurrent shards, no GPU.',
        hard=[r['id']for r,b in hard()],policy='Original proposal, tie breaks, fallback. Research repricing only, no W. No adoption.',
        salt=1320000000000000,controls='Whole development through native terminal, all 4 hard rooms twice. Historical outcomes never new conditions.')
def correction():
    cfg=read(W/'confirm.json')
    assert not list((W/'offline').glob('*.gz'))and not (W/'choices.json').exists()
    assert digest(W/'versions/confirm121.initial')==cfg['code']['confirm121.py']
    import ast
    def online(p):
        return {n.name:ast.dump(n)for n in ast.parse(p.read_text()).body if isinstance(n,ast.FunctionDef)
                and n.name not in ('common','require','correction')}
    assert online(W/'versions/confirm121.initial')==online(Path(__file__))
    cfg['code']['confirm121.py']=digest(Path(__file__))
    lock('confirm2',previous=digest(W/'confirm.json'),code=cfg['code'],
        reason='Before offline comparison, prevent importing later simulation from old aligned. Use only address(t) in aligned2. Same live code, weights, root set and prices. No labels or offline comparisons yet.')
def require():
    cfg=read(W/'confirm.json')
    if (W/'confirm2.json').exists():
        patch=read(W/'confirm2.json')
        assert patch['previous']==digest(W/'confirm.json')
        cfg['code']=patch['code']
    for k,h in cfg['code'].items():assert digest(E/k)==h,k
    assert digest(old.H/'fixed.gz')==cfg['records']
    for a in 'CNM':assert digest(BASE/f'models/{a}120/240.pt')==cfg['weights'][a+'120']
    assert digest(F/f'models/{KB}/value.pt')==cfg['weights']['F120']
    assert digest(F/'evidence/beta.json')==cfg['weights']['H']
    return cfg
def fixed(part='0',stride='1'):
    cfg=require();guard();eng=install(ARMS)
    items=[]
    for i,r,t in read(old.H/'fixed.gz'):
        if i%int(stride)!=int(part):continue
        p=W/f"decisions/{t['root']}.gz"
        if not p.exists():
            controls=read(F/f"capture/fixed/{t['root']}.gz")['records']
            items.append((i,r,t,rt.a.entry(r),p,controls))
    if not items:return
    raw=rt.Extra.final
    def end(self,*args):
        result=raw(self,*args)
        if not ticks:ticks.append(time.perf_counter())
        return result
    rt.Extra.final=end
    start=time.perf_counter()
    with closing(rt.connect())as host:
        for order,(i,r,t,b,p,controls)in enumerate(items):
            guard(False)
            records={};arms=ARMS[i%6:]+ARMS[:i%6]
            for a in arms:
                ticks=[];begin=time.perf_counter()
                y=live(host,eng,a,b,dict(audit_force=t['prefix']))
                d=first(y,t)
                assert d['steps'][0]['job']==controls['Plan']['stage']['steps'][0]['job']
                if a in ('Plan','F'):
                    hist=controls['Plan' if a=='Plan'else 'B12']
                    assert hist['pick']==d['pick']and hist['stage']['focus']==d['focus']
                leaf=y['trace'][0]['f6']
                records[a]=dict(first=ticks[0]-begin,seconds=y['seconds'],wall=y['wall'],trace=y['trace'][0],
                    tape=y['tape'],hp=y['hp'],stats=y['stats'],model=y['models'],commit=leaf['commit'],pick=d['pick'],
                    evidence=y['evidence']if a=='H'else [])
            save(p,dict(i=i,r=r,t=t,arms=records))
            if order%3==0:print(part,order,i,round(time.perf_counter()-start,3),[records[a]['pick']for a in ARMS],flush=True)
        assert not host.identity()['denied']
def battles(label):
    cfg=require();guard();arms=['Plan','F','M'];eng=install(arms)
    jobs=hard()
    assert [r['id']for r,b in jobs]==cfg['hard']and len(jobs)==8
    with closing(rt.connect())as host:
        for i,(r,b)in enumerate(jobs):
            p=W/f"fights/{label}/{r['id']}.gz"
            if p.exists():continue
            guard(False)
            result={a:live(host,eng,a,b)for a in arms[i%3:]+arms[:i%3]}
            print(label,r['id'],[(a,result[a]['hp'],round(result[a]['seconds'],3))for a in arms],flush=True)
            save(p,dict(r=r,arms=result))
        assert not host.identity()['denied']
def common():
    guard();require();eng=install(ARMS)
    for i,r,t in read(old.H/'fixed.gz'):
        k=t['root'];dest=W/f'offline/{k}.gz'
        if dest.exists():continue
        x=read(old.W/f'fixed/{k}.gz');trials=read(F/f'aligned2/{k}.gz')['trials']
        address=rt.a.config('Adapter')['key']+int(t['step'])*100003+12031*10000000019
        assert all(v['key']==address for v in trials.values())
        results={'Plan':same(x,None)}
        for a,m in eng.items():
            m.reset()
            if a=='H':m.trials=trials
            results[a]=same(x,m)
        prev=read(W/f'common/{k}.gz')['scores']
        for a,oldname in [('F','B'),('H','H')]:
            for f in ('values','c'):
                for v,z in zip(results[a][f],prev[oldname][f],strict=True):
                    assert v==z or abs(v-z)<=.0002
        save(dest,results)
        if i%16==0:print('common',i,flush=True);guard(False)
def decisions():
    cfg=require();todo=[];proof={}
    for i,r,t in read(old.H/'fixed.gz'):
        k=t['root'];p=W/f'decisions/{k}.gz';rec=read(p);assert t==rec['t']and r==rec['r']
        actions=[];mapping={}
        for a in ARMS:
            row=rec['arms'][a];word=t['words'][row['pick']]
            assert word==row['commit']and row['tape'][:len(t['prefix'])+len(word)]==t['prefix']+word
            if word not in actions:actions.append(word)
            mapping[a]=actions.index(word)
        proof[k]=digest(p)
        if i in cfg['subset']:
            todo.append(dict(root=k,donor=r['donor'],id=r['id'],prefix=t['prefix'],split='fixed',plan=True,
                seeds=[cfg['salt']+i*10000+j for j in range(16)],actions=actions,arms=mapping,
                stop='First full committed legal word ends before new choice. Reveal, pending or exhausted word returns to frozen Plan.'))
    assert len(todo)==32 and len(proof)==96
    out=W/'rosters/accept.gz';save(out,todo)
    lock('choices',confirm=digest(W/'confirm.json'),proof=proof,tickets=digest(out))
    print('tickets',sum(len(x['actions'])*16 for x in todo),Counter(len(x['actions'])for x in todo),flush=True)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
