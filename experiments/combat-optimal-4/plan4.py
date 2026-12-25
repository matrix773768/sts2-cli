from delta import *
from screen4 import panel
order=[7,0,4,19]
g1=[0,1,2,4]
g2=g1+[7,10,22]
g3=g2+[3,5,6,8,12,15,19,26]
g4=g3+[a for a in range(28)if a not in g3]
sets=[[],g1,g2,g3,g4]
targets={k:[(i,a)for i,l in zip(order,v)for a in sets[l]]for k,v in zip(('S','M','L','L+'),[(1,1,0,0),(2,2,1,0),(3,3,2,1),(4,4,3,2)])}
assert [len(v)for v in targets.values()]==[8,18,41,78]
def cases():return targets['L+']
def design():
    used=set()
    for prev in (ONE,L/'combat-optimal-2/run01',L/'combat-optimal-1/run01'):
        if (prev/'design.json').exists():
            for v in read(prev/'design.json').values():
                if type(v)==list:used.update(x[0]for x in v if type(x)==list and type(x[0])==int)
    lab=Lab();data={}
    for tag in ['paired','witness','online','random']:
        items=[]
        for i in order:
            seen=Counter();n=len(roots(i))
            def want(g):
                return {'paired':math.ceil(32/n),'witness':1,'online':2 if n==1 else int(g==roots(i)[0]),'random':3 if n==1 else 1}[tag]
            need={rid(g):want(g)for g in roots(i)}
            for j in range(100000):
                s=100000+int(sha(f'OPT4/{tag}/{i}/{j}'.encode())[:13],16)%(2**21-100000)
                if s in used:continue
                used.add(s)
                f=lab.start(seed(s,i,0));k=rid(origin(i,0,f))
                if need[k]:
                    need[k]-=1;items.append([s,i,k,sha(raw(f))])
                    if not any(need.values()):break
            assert not any(need.values())
        data[tag]=items
    lab.close();put(K/'design.json',data);return data
def freeze():
    m=read(K/'survey-lock.json');d=design()
    assert git('rev-parse','HEAD')==m['parent']
    x=read(K/'open.json');cfg=read(ONE/'lock.json')['cfg']
    for a,t in zip(g1,[14,14,17,17]):
        r=read(K/f'pilot/7-{a:02}-{t}-1.json')
        old={z['root']:z['lower']for z in csv.DictReader((PAR/'ROOTS.csv').open())if z['i']=='7'and z['a']==str(a)}
        assert len(old)==20 and all(r['v'][k][:2]==[v,v]for k,v in old.items())
    c=m['confirmation_lock']
    c.update(survey_hash=sha(raw(source(K/'screen'))),**{f'O{j}':IDS[i]for j,i in enumerate(order)},fallback_order=['PUNCH_CONSTRUCT_NORMAL','OVERGROWTH_CRAWLERS','CULTISTS_NORMAL'],reasons=['prior 20 ordered roots','fixed HP and growing Strength, Artifact, native check','high D0 pressure with stochastic intents, history and vulnerability','highest observed D0 group, distinct ritual and block, two targets. Three slugs require additional slots and cascading triggers'],pilot_costs=source(K/'pilot'),tier='target L+, complete gate per certified cell; optional Cubex triples only after L+',matrix=targets,code_and_weights=dict(code=source(X),weights=x['weights'],cfg=cfg,native=hashfile(native())),root_distribution='uniform per distinct ordered HP pair or singleton. No selection on future or uplift.',sample_lists=dict(sha=hashfile(K/'design.json'),sizes={k:len(v)for k,v in d.items()},policy=g2,seed='2048*s+32*a+i',mid='first 4 per singleton in design order, P turn 2, H and HR. Only existing trajectories. No donor generation.'),time_trials=dict(representatives={7:[1,4,7],0:[0,1,4,7,10],4:[1,4,7],19:[1,4,7]},stops=['E3','action','state'],other='Cubex all E1 E2 E4; per-master budget checkpoint t=3,5 replay P if unavailable. rotate arms; empty combat cache, warm process. Forced actions excluded.'),checkpoints='global 3,5,7, then 8+ by 1 or 2; sparse pilot separate. Online from 1, step 1 through 12 then 1 or 2. Preserve every attempted depth including failure.',resource_caps='free >=70GB plus reserve. 16 logical, 32 GiB. max 6.5GB single search process peak target, stop before next layer forecast > 8GB or 4M states per worker. 24 limbs 1536 bits per proof. up to 32 turns, width dependent. Pilot human wall 28s R vs projected RR several minutes per high layer. If stalled, implement lossless compression or cycle diagnosis before bounding. Up to 12x prior layer time unless progress or different method. No task wall limit. Online live adverse memory cap 3GB. Use smaller worker count before stopping. Updates versioned.',policy_witness='finite-horizon min upper realized by deterministic continuation with stored depth, no later solution, segment cut at reveal, ordered full root. Save exact policy recipe and source identity.',fallback='P starts from scratch when no certified upper attained at requested stop. Never erase failures.',check_readers='independent unpruned bitmask reader, complete upper strategy, independent Python rules and native battles, full audit of new fixture',cluster_resampling='stratified common indices PCG64 44000+i, 5000. Full denominator, death censored',stop_rules='all required roots and reviews per tier; preserve unsupported, bounds, optional HHH/HHR only on L+')
    m.update(at=now(),space=guard(18e9),run='run01',status='locked',panel=panel())
    put(K/'lock.json',m);(D/'LOCK.json').open('xb').write(raw(m));print(c['sample_lists'],hashfile(K/'lock.json'),now())
if __name__=='__main__':freeze()
