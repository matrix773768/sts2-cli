"""Freeze the policy, validation units, code, random domains and denominators before re-test."""
from trialsro import *
from reviewro import audit
def plan(tag,config,chosen):
    check()
    a=get('calib/'+config+'.json')
    methods=a['methods']
    assert chosen in methods and set(['same','rank0','B0','order','target'])<=set(methods)
    assert not (OUT/'path/retest').exists() and not (OUT/'judge/retest').exists()
    assert not (OUT/'native/live').exists()
    rows=get('sample.json')['split']['retest']
    assert len(rows)==len(set(x['donor']for x in rows))==40
    assert len(list(points(rows)))==80
    assert all(x['group']!='held' for x in rows)
    p=OUT/'bin'/tag
    bs=read(p/'pin.json')
    copy={k:(HOME/k).read_text('utf8') for k in code()}
    stable=save('before.gz',orjson.dumps(copy))
    x=dict(at=now(),head=HEAD,tag=tag,exe=bs['exe'],pin=digest(p/'pin.json'),source=stable,code=code(),kit=KIT,agreement=digest(DOC/'LOCK.md'),
        registry=REG,start=digest(OUT/'start.json'),sample=digest(OUT/'sample.json'),methods=methods,
        inputs=HISTORY,config=config,development=digest(OUT/f'calib/{config}.json'),primary=chosen,
        compare='rank0',other=['same','B0','order','target'],native=list(methods)+['P'],
        reprice=16,root='opening plus first public decision on b7 turn >=2, 80. Equal root weights. Equal action => zero.',
        live='40 different donors. No policy inheritance. All observations replan. P rerun. Failures distinct.',
        estimand='First fragment: delta mean U under fresh common b7. Combat: paired win and settlement HP, mutual cost, drinks. Delta is new minus old. 8192 donor bootstrap.',
        uncertainty='Per-root SE, mark nonzero gaps within 1.96 SE as unresolved and distinguish identically flat. Include all in point means.',
        checks='Boss vs non-boss, act, opening/mid, prior mu flat vs separated, risk flips and outliers, P factor per entry. Single pass, no extra conclusions from selected subgroups.',
        time='Same hardware and threads, end-to-end time. Target 5%, flag beyond 10%, show cost curve separately. P line 20 per entry.',
        streams={'screen':'ea/10','local':'deterministic conditional quadrature','verify':'ea/20','A':'ea/30','test':'df/1903','native':'independent world driver','ref':'b7 fixed internal streams'},
        limits='3 lanes; job 6 GB; start >75GB, suspend heavy <=72GB; no training, frozen official P, BV9 and XL.')
    if 'G8'in methods:
        x['G8']=dict(tag='broad',pin=digest(OUT/'bin/broad/pin.json'),exe=digest(OUT/'bin/broad/tree9.exe'))
    info('freeze',save('freeze.json',x))
    export('FREEZE.json',orjson.dumps(x,option=orjson.OPT_INDENT_2))
def locked(tag):
    z=get('freeze.json')
    assert z['tag']==tag and z['pin']==digest(OUT/f'bin/{tag}/pin.json')
    if 'G8'in z:assert z['G8']['pin']==digest(OUT/'bin/broad/pin.json') and z['G8']['exe']==digest(OUT/'bin/broad/tree9.exe')
    assert z['sample']==digest(OUT/'sample.json') and z['exe']==digest(OUT/f'bin/{tag}/tree9.exe')
    assert z['methods']==get('calib/'+z['config']+'.json')['methods']
    assert z['development']==digest(OUT/f"calib/{z['config']}.json")
    for k,h in z['code'].items():assert digest(HOME/k)==h,k
    assert orjson.loads((DOC/'FREEZE.json').read_bytes())==z and z['agreement']==digest(DOC/'LOCK.md')
    return z
def submit(label):
    check()
    items={};n=Counter();proof={}
    if label=='extra':
        for r in roots('dev'):
            key=r['key']
            y=get(f'risk/G/{key}.gz')
            x=get(original(r))
            assert paths(x['s'])==paths(y['s'])
            for e in (x,y):verifyss.decision(e['s'],n)
            items[key]=dict(menu=paths(x['s']),votes=dict(same=x['s']['j'],network=y['s']['j']))
    else:
        assert label=='retest'
        z=locked(get('freeze.json')['tag'])
        for r in roots(label):
            key=r['key'];f=f'path/{label}/{key}.gz'
            x=get(f);proof[f]=digest(OUT/f)
            assert r==x['r']and z['methods']==x['methods'] and x['tag']==z['tag']
            assert sorted(x['runs'])==sorted(z['methods'])
            menu=paths(x['runs']['same']['s']);votes={}
            for m,y in x['runs'].items():
                s=y['s'];assert paths(s)==menu
                audit(s,z['methods'][m],n)
                votes[m]=s['j']
                assert menu[votes[m]][0]==y['a']
            items[key]=dict(menu=menu,votes=votes)
    info('submit',label,len(items),Counter(len(set(t['votes'].values()))for t in items.values()),
         save('choices/'+label+'.json',dict(at=now(),records=proof,items=items,counts=n)))
if __name__=='__main__':
    cmd,*a=sys.argv[1:]
    if cmd=='submit':submit(*a)
    elif cmd=='freeze':plan(*a)
    else:raise ValueError(cmd)
