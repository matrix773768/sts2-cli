"""Controller only. Sample by publicly verified ordered HP, never by hand, cost or outcome."""
from trial import *
def roster(domain,tier):
    assert domain in ('validation','confirmation')
    if domain=='confirmation':assert (J/'search-freeze.json').exists()
    per=spec.TIERS[tier]
    old=reserved()
    prev=[s for s,i in read(J/'dev/d1/plan.json')]+list(itertools.islice(masters('development'),4))
    if domain=='confirmation':
        # Include even attempted QA inputs and discarded controller probes.
        for name,limit in [('development',5450),('challenge',1)]:
            prev.extend(itertools.islice(masters(name),limit))
        prev.extend(q['master']for q in read(J/'registry/validation.gz')['clusters'])
    for s in prev:old.update((s,identity(s)['low32']))
    trace=[];accepted=[];drops=Counter();pool=masters(domain)
    lab=Lab()
    for i in ORDER:
        remain={k:per//len(spec.HP[i])for k in spec.HP[i]}
        for s in pool:
            v=identity(s);l=v['low32']
            if s in old or l in old or s==l:drops['alias']+=1;continue
            old.update((s,l))
            f=lab.start(seed(s,i,0));g=origin(i,0,f)
            hp=g[1:3]
            trace.append([s,i,hp,int(remain[hp]>0)])
            if not remain[hp]:drops['filled']+=1;continue
            remain[hp]-=1
            accepted.append(dict(master=s,i=i,hp0=hp[0],hp1=hp[1],private=v,initial=sha(raw(f))))
            if not any(remain.values()):break
        assert not any(remain.values())
    assert len(set(r['master']for r in accepted))==4*per==len(accepted)
    accepted.sort(key=lambda r:sha(raw(['mix5',domain,r['master']])))
    lab.close()
    record=dict(clusters=accepted,screen=trace,drops=drops,prior=sha(raw(sorted(old))),domain=domain,tier=tier)
    print(domain,store(f'registry/{domain}.gz',record),len(accepted),drops,now(),flush=True)
def specrows(domain):
    orders=('PWX','WXP','XPW','PXW','XWP','WPX')
    for j,r in enumerate(read(J/f'registry/{domain}.gz')['clusters']):
        for k,a in enumerate(DECK):
            yield dict(i=r['i'],hp0=r['hp0'],hp1=r['hp1'],master=r['master'],a=a,order=orders[(7*j+k)%6])
if __name__=='__main__':roster(*sys.argv[1:])
