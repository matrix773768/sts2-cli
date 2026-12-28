"""The main study is a census over complete traces. Solve once for identical public tasks."""
from heavy import *
from measure import point
FILES=['lab.py','job.py','bounds.rs','compare.rs','recheck.rs','focus.rs','forge.py','panel.py','heavy.py','measure.py','study.py']
def codepins():return {n:digest(HOME/n)for n in FILES}
def get_states():
    index={};tasks={};usage={};pop=rows('panel')
    for ix in range(512):
        x,qs=read('panel',ix);i=ix%128;r=pop[i]
        assert x['i']==i and x['k']==ix//128 and x['entry']==r['entry']
        for h,q in enumerate(qs):
            key=(r['entry'],tuple(q['s']))
            sig=sha(raw(key))
            assert index.setdefault(sig,key)==key
            v=dict(ix=ix,h=h,i=i)
            if sig not in tasks:tasks[sig]=v
            else:
                u=tasks[sig];f=read('panel',u['ix'])[1][u['h']]
                assert {k:a for k,a in f.items()if k!='id'}=={k:a for k,a in q.items()if k!='id'}
            usage.setdefault(sig,[]).append([ix,h])
    return tasks,usage
def freeze():
    pins();guard();start=get('start.json')
    assert sh('rev-parse','HEAD')==BASE and sh('branch','--show-current')==BRANCH
    assert not (OUT/'lock.json').exists()
    assert get('inputs/dev-0-2.json')['decisions']==236
    tasks,usage=get_states()
    data=[digest(OUT/f'inputs/panel/{i}.gz')for i in range(512)]
    plan=dict(at=now(),base=BASE,launch=digest(OUT/'start.json'),engine=digest(OUT/'build/b/serve.exe'),code=codepins(),inputs=data,
          source='Prospective keys from frozen start. 128 historical DEV masters, keys 0-3 inclusive. Input counts and overall baseline mean visible before analysis. No training, split2, or policy integration.',
          pilot='b over a for entry lower endpoints, probe all actions at distinct public states. No early stopping on outcome.',
          edition='b',tasks=tasks,usage=usage,tiers=BASIC,extended=MILLION,width=1200,
          target='Unbounded paid combat HP before healing under the existing mathematical public-state MDP. All decisions including forced. Lower endpoint=sum of certified local residuals per observed path. Upper via expected paid minus certified entry lower, or via disjoint prefix and tail cuts, never subtract entry upper from a realized loss as a pathwise claim.',
          strata='turn1,turn2,turn3,turn4+,one or multiple candidates,static disagreement. First static minimum on the final E58 menu. Menu and selection measured against unrestricted optimal continuations.',
          costs='All unique states through 160k. Additionally 1M for all first-key states, covering every entry. Identical states share the same solution. 10M targeted engineering only, bounded by memory. Further costs or ablations separated.',
          controls=[0,24,116],control='same 512 initial public states and tapes. Full play from entry and same-state counterfactual roots, same menu checked before direct price attribution. E116 minus E58 as a separate policy contrast.',
          stats='All exposure counts. Positive part of rounding-out differences. Master bootstrap 10000 Random(62025) individual endpoints and paired costs. No simultaneous confidence claim. Post hoc TREE7 corrections separately.',
          free=watch())
    print('freeze',save('lock.json',plan),len(tasks),sum(v['ix']<128 for v in tasks.values()),len({s for s,v in tasks.items()if v['h']==0}))
def lock():
    pins();q=get('lock.json')
    assert codepins()==q['code'] and q['launch']==digest(OUT/'start.json')
    assert q['engine']==digest(OUT/'build/b/serve.exe') and q['base']==BASE
    return q
def get_input(z,j):
    assert digest(OUT/f'inputs/panel/{j}.gz')==z['inputs'][j]
    return read('panel',j)
def ladder(kind):
    z=lock();pop=rows('panel');at=elapsed();big=kind=='more';assert big or kind=='main'
    items=[(s,t)for s,t in z['tasks'].items()if not big or t['ix']<128]
    def worker(w,items):
        with serve('b')as p:
            for idx,(s,t) in items:
                f=OUT/f'{kind}/{s}.gz'
                if f.exists():continue
                j,h,i=t['ix'],t['h'],t['i']
                d,rs=get_input(z,j);q=rs[h];r=pop[i];assert s==sha(raw([r['entry'],q['s']]))
                try:
                    v=solve(p,r,q,z['extended'if big else 'tiers'],1,z['width'])
                    if big:
                        a=get(f'main/{s}.gz')
                        assert a['RC']==v['RC'][:len(a['RC'])]
                        assert [x[:22]for x in a['RS']]==[x[:22]for x in v['RS'][:len(a['RS'])]]
                    for u in range(len(v['RS'])):point(q,v,u)
                except Exception:
                    print('error',kind,s,j,h);raise
                save(f,v)
                if idx%64==0:print(kind,idx,round(elapsed()-at),watch())
    schedule(list(enumerate(items)),4 if big else 6,worker)
    print(kind,len(items),elapsed()-at)
def controls():
    z=lock();pop=rows('panel');at=elapsed()
    def worker(w,items):
        with old.serve('v1',MODELS)as p,old.serve('v35p')as tr:
            for i in items:
                f=OUT/f'contrast/{i}.gz'
                if f.exists():continue
                r=pop[i];runs={};quotes={};common={}
                for k in range(4):
                    ix=i+128*k;x,roots=get_input(z,ix)
                    assert x['key']==key_of('panel',i,k,r)
                    runs[ix]={}
                    for budget in rotate(z['controls'],ix):
                        u=old.play(p,r,x['key'],0,budget,flags=1)
                        assert old.check(u)
                        trace4(tr,r,x['key'],u)
                        runs[ix][budget]=u
                        for b in old.roots(u):
                            sig=sha(raw([r['entry'],b['s']]))
                            quotes.setdefault(sig,{})[budget]=b
                    for q in roots:
                        sig=sha(raw([r['entry'],q['s']]))
                        if sig in common:continue
                        common[sig]={}
                        for budget in z['controls']:
                            b=quotes.get(sig,{}).get(budget)
                            if b is None:
                                u=old.play(p,r,0,0,budget,flags=9,state=q['s'])
                                b=old.roots(u)[0]
                            assert b['s']==q['s']
                            common[sig][budget]=b
                save(f,dict(i=i,games=runs,quotes=common))
                if i%16==0:print('control',i,round(elapsed()-at),watch())
    schedule(range(128),6,worker)
    print('control',elapsed()-at)
if __name__=='__main__':
    for key in sys.argv[1:]:
        if key in ['main','more']:ladder(key)
        else:globals()[key]()
