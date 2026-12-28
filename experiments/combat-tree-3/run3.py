"""One-shot exploratory transfer. Keep all failures in place, no timing gates."""
from surface3 import *
import condition3
GROUPS=['transfer','review','weak']
def code():
    return {p.name:digest(p)for p in sorted(HOME.iterdir()) if p.suffix in ('.py','.rs')and p.name not in ['audit3.py','tables3.py','seal3.py','examples3.py','review3.py']}
def work(group,i,j):
    a=['P','E','B','M']
    if not j:a+=['r','U','A']
    if group=='review'and not j:a+=['m','H']
    shift=(i*3+j)%len(a)
    a=a[shift:]+a[:shift]
    return a[::-1] if (i+j)%2 else a
def lock():
    from roster3 import registrations
    if not (OUT/'roster.gz').exists():registrations()
    g=get('roster.gz')
    assert get('tune.gz')['rows']==g['data']['pilot']
    trial=[get(f'devbook1/{i}.gz')for i in range(24)]
    assert all(get(f'cp1/{i}-{j}.gz')['proof']=='independent paired observer'for i in [0,2,4,5,7,22]for j in range(3))
    cal=summary('fit2');assert cal['choice']==96
    ops=[dict(group=k,i=i,j=j,world=r['master'],key=ticket(r,j),entry=r['entry'],arms=work(k,i,j))for k in GROUPS for i,r in enumerate(g['data'][k])for j in range(4)]
    assert len(ops)==448 and len(set(row['key'] for row in ops))==337
    x=dict(base=BASE,at=now(),config=cal,code=code(),pins=pins(),plan=ops,groups=GROUPS,roster=digest(OUT/'roster.gz'),
        files={s:digest(OUT/s)for s in ['native/n1/host.exe','menu/m1/serve.exe','tune.gz','start.json']},
        objective='Primary B1 minus frozen E58 on 96 Normal native worlds x 4. HP settled, dead zero. Also common survivors paid saving E-B. Weak 16 separate. No replacements. Trial conditions original + 3 paired resalts at root. Each world equal. Conditional bootstrap 10000; report incomplete separately.',
        design='Before playing each world price all proposals, save frozen public slate and actions. Direct and tree E58 and M50 (51 and separate 173). B1 cap 96 native trials, same menu and POR3 inner, until -12 or terminal, max h-delta. No additional guard or potion preference. A only if no speculative interruption; otherwise full M50 (N). Same-tree U maximizes negative paid incl 128 death risk at finite NNUE5 start cut. H cap 1400 high-work review check with same-tree V. Overrun, unsupported RNG, ambiguous live outcomes, rejected C input or unprojectable branch revert whole root to M50, no partial quote. No adaptation to observed times.',
        switches='First segment on same public root frozen before new tickets. All 4 tickets B,E,U,A,M then common E58. When B/E differ, E then B1 as fourth cell. Review H/V then E on original. Equal paths with same continuation reuse proof only, not matching timing. Full autonomous play per plan. Cost includes prefix restore, driver, all expansions, communication and fallback. P first-ticket FULL plus conditional observer replay for resalts. Rotate order. Single stream per Windows job, independent jobs may overlap. Long time-of-day variability possible.',
        review='No training; no current-game ending conditions used for inclusion. Prior N5 transfer/review material is reuse. Stratum with world never selected by N5 primary math/real sets separately. Freeze once.',
        tier='L+',dev=dict(B=sum(v['B']['complete']for v in trial),H=sum(v['H']['complete']for v in trial)))
    print('LOCK',save('lock.json',x),len(ops),x['dev'])
def check():
    lock=get('lock.json');assert lock['base']==BASE
    assert digest(OUT/'roster.gz')==lock['roster']
    current=code()
    assert all(current[k]==v for k,v in lock['code'].items())
    assert all(digest(OUT/n)==h for n,h in lock['files'].items())
    return lock
def stored(gr,i):return f'fixed/{gr}/{i}.gz'
def number8(gr,i,j):return f'plays/{gr}/{i}-{j}.gz'
def once(svc,r,gr,i):
    f=stored(gr,i)
    if not (OUT/f).is_file():
        z=freeze_root(svc,r,96,gr=='review',i<5)
        save(f,z)
    z=get(f);assert z['entry']==r['entry']
    return z
def continuous(svc,anchor,reader,r,item,fixed):
    gr=item['group'];j=item['j'];i=item['i'];key=item['key'];paths=fixed['paths']
    assert key==ticket(r,j) and item['entry']==fixed['entry']
    results={};suffix={};alias={}
    for a in item['arms']:
        try:
            if a=='P':
                if j:z=condition3.conditional(anchor,r,svc[0],key)
                else:z=condition3.run(anchor,r,reader)
            else:
                z=fight(svc,r,key,a,1400 if a=='H'else 96)
                if 'error'not in z and a in paths:
                    assert z['decisions'][0]['path']==paths[a],('stale-action',a,paths[a],z['decisions'][0]['path'])
            results[a]=z
        except Exception:results[a]=dict(arm=a,error=traceback.format_exc()[-1000:])
    common={(tuple(paths[a]),a):a for a in ['E','B']}
    def pair(a,d):
        k=(tuple(paths[a]),d)
        if k not in common:
            key2=a+d
            common[k]=key2
            suffix[key2]=fight(svc,r,key,d,96,paths[a])
        alias[a+d]=common[k]
    for a in ['E','B','M','U','A']:pair(a,'E')
    pair('B','B');pair('E','B')
    if 'H'in results:
        for a in ['H','V']:pair(a,'E')
    mistakes=[(a,v['error'][-350:])for a,v in {**suffix,**results}.items()if 'error'in v]
    if mistakes:print('UNRESOLVED',gr,i,j,mistakes)
    return dict(entry=r['entry'],key=key,order=item['arms'],results=results,alias=alias,suffix=suffix,fixed=digest(OUT/stored(gr,i)),at=now())
def worker(slot,stride):
    who=int(slot);n=int(stride)
    lock=check();data=get('roster.gz')['data'];t=base()
    anchor=t.b.Price();reader=t.b.Probe('g3')
    try:
        with batch()as svc:
            warm=data['pilot'][4]
            condition3.run(anchor,warm,reader)
            assert 'error'not in fight(svc,warm,0,'E')
            assert 'error'not in fight(svc,warm,0,'B',96)
            beg=time.perf_counter();count=0
            for item in lock['plan']:
                gr=item['group'];i=item['i'];j=item['j']
                if i%n!=who:continue
                r=data[gr][i]
                dest=number8(gr,i,j)
                if (OUT/dest).is_file():
                    assert get(dest)['entry']==r['entry'];continue
                guard()
                w=once(svc,r,gr,i)
                a=continuous(svc,anchor,reader,r,item,w)
                save(dest,a)
                count+=1
                if count==1 or count%8==0:print('stream',who,gr,i,j,count,round(time.perf_counter()-beg,1),watch())
                assert svc[0].p.poll()is None and svc[1].p.poll()is None and svc[2].poll()is None and svc[3].p.poll()is None
    finally:reader.close();anchor.engine.close()
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
