"""Small, isolated natural DEV cohort. Only the pre-decision prefix leaves acquisition."""
from tnenv import *
from contextlib import contextmanager
from time import perf_counter
J=LOG/'combat-optimal-5/run01'
def identity_gate():
    t=base()
    import gates8 as v
    a=t.access
    assert len(a.load_dev())==8192
    registry=LOG/a.NIGHT/'roles.gz'
    roles=get(registry)
    assert len(roles['do_not_open'])==4864 and pin(registry)==get(registry.parent/'protocol.json')['sha_roles']
    deny={str(i) for group in roles.values() for row in group for i in row[2:]}
    x=J/'exclude.gz'
    assert digest(x)==get(J/'initial.json')['initial']['seed_domain_registry']['excluded']
    ban=set(get(x))
    for i in ban:
        deny.add(str(i))
        if 0<=i<2**32:deny.add(str(v.identity(i)['low32']))
    # All seed/master/folded aliases in the supervised source namespace, including unused worlds.
    for i in range(4294920000,4294920000+16000):
        z=v.identity(i);deny.update(map(str,[i,z['master'],z['low32']]))
    for f in [ROOT/'experiments/outer-route-p2/results/exclude.csv']:
        if f.is_file():
            for x in csv.DictReader(f.read_text('utf-8-sig').splitlines()):
                deny.update(str(y) for y in x.values() if str(y).isdigit())
    seen=set(deny);plan=[]
    for j in range(300):
        n=3870000000+number('TREE-2/NATURAL/DEV',j)%8000000
        v0=v.identity(n)
        names=set(map(str,(n,v0['master'],v0['low32'])))
        if len(names)<3 or seen&names:continue
        seen.update(names)
        plan.append(dict(index=len(plan),lane='pilot' if len(plan)<2 else 'dev' if len(plan)<32 else 'extra',**v0))
        if len(plan)==64:break
    assert len(plan)==64 and len(seen)-len(deny)==192
    return dict(devOnly=True,parents=digest(registry),deny=sha(raw(sorted(deny))),count=len(deny),plan=plan)
@contextmanager
def human():
    t=base()
    c,bb,cfg,binary=t.b.packages()
    v=t.read(t.Z/'contracts.json')
    assert v['configs']==cfg and binary==v['bin'] and digest(c.U/'build.json')==v['build']
    assert all(digest(ROOT/n)==h for n,h in v['host'].items())
    assert t.b.check_sources()==t.read(t.Z/'verified-base.json')
    c.K=c.DL=bb.K=OUT
    d=OUT/f'hosts/early-{time.time_ns()}'
    c.prep(d,binary,dict(adapter='natural-tree2',process=os.getpid()))
    c.boot(d,mask=0)
    try:yield c,cfg[0],d
    finally:c.lab.live.nv.LAB.close()
def sample(start,end):
    plan=get('registry.json')
    assert plan==identity_gate()
    t=base()
    import gates8 as g
    obs=g.Probe('g3')
    with human() as (c,cfg,d):
        for v in plan['plan'][start:end]:
            guard()
            i=v['index']
            target=f'acquired/{i}.gz'
            if (OUT/target).exists():continue
            begin=perf_counter()
            a=c.lab.full(v['seed'],cfg)
            assert a['verified'] and a['verification']=='FULL'
            assert a['world']['world']==v['seed']
            entries=[]
            for k,e in enumerate(a['world']['ov_fights']):
                if e['entry']['act']!=1 or e['room'] not in ('Elite','Boss'):continue
                if k>=len(a['world']['settled']):continue
                b=c.poentry.encounter(a,k)
                b['expected']={name:b['expected'][name] for name in ('floor','enc','room','boss','before')}
                b=g.orjson.loads(c.lab.encode(b))
                f,=obs(seed=v['seed'],prefix=b['prefix'],init=True)
                assert f['enc'][:2]==[b['enc'],b['room']] and f['board']['hp']==b['entry'] and f['deck']==b['public']['deck']
                entries.append(dict(index=i,key=f'{i}_{k}',donor=sha(v['master'].encode())[:16],prefix=b,frame=f,public=g.sha(g.raw(f))))
            rec=dict(rows=entries,host=d.relative_to(OUT).as_posix(),cfg=cfg,at=i,seconds=perf_counter()-begin,
                     registry=pin(OUT/'registry.json'),proof=sha(c.lab.encode(a['proof'])))
            save(target,rec)
            print(i,round(rec['seconds'],3),[q['prefix']['enc'] for q in entries],flush=True)
    obs.close()
if __name__=='__main__':
    if sys.argv[1]=='register':
        v=identity_gate()
        print(save('registry.json',v),v['count'])
    else:sample(*map(int,sys.argv[1:]))
