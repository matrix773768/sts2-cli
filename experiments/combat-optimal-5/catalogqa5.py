"""Match development decks, not hidden states. Rotate interventions only
among the three publicly offered cards; keep every exposure and failure."""
from arsenalqa5 import *
def check(ver,tag,n):
    p=Probe('g3');m=Machine(ver)
    cards=choose5.static_cards('AttackPotion')
    seeds=iter(itertools.islice(masters('development'),800,5400))
    hits=Counter();bad=Counter();acts=0;rng=random.Random(3446)
    for j in range(n):
        for k,enc,mode in [(11353,'TOADPOLES_WEAK',''),(18642,IDS[17],''),(30178,IDS[13],'energy')]:
            b=real(k);ctrl=dict(enc=enc,add=[[v['kind'],v['level']]for v in b['deck'][11:]],upgrade=[i for i,v in enumerate(b['deck'][:11])if v['level']],
                potions=(['EnergyPotion']if mode else [])+['AttackPotion'],relics=(['Anchor']if mode else []))
            inp=dict(seed=seed(next(seeds),0,0),init=True,control=ctrl)
            root,setup=choose5.begin(p,inp,'AttackPotion',mode)
            pick=min(setup['names'],key=lambda name:hits[str(k)+'-'+name])
            hits[str(k)+'-'+pick]+=1
            v=dict(j=j,k=k,inp=inp,setup=setup,chosen=pick)
            def play_first(g,s,m,choices,i):
                free=[a for a in choices if g.label(a).startswith('free')or g.label(a).startswith(pick)]
                if pick=='BodySlam' and i==0:
                    free=[a for a in choices if g.label(a).startswith('Defend')]or free
                if pick=='TearAsunder' and i==0 and j%2==0:return 0,None
                return rng.choice(free or choices),None
            try:
                f=choose5.commit(p,m,root,setup,'AttackPotion',cards,pick)
                v['result']=choose5.finish(p,m,f,play_first);acts+=len(v['result']['states'])
            except (ValueError,AssertionError,KeyError,IndexError) as exc:
                where=traceback.extract_tb(exc.__traceback__)[-1]
                v['error']=str(exc)[:1900];v['issue']=f'{k}/{pick}/{where.name}/{where.lineno}'
                bad[v['issue']]+=1
                if sum(bad.values())<=5:print(j,v['issue'],v['error'][:145],flush=True)
            store(f'generated/stress/{tag}/{k}-{j:04}.gz',v)
        if j%60==0:print(j,len(hits),sum(bad.values()),now(),flush=True)
    print(len(hits),min(hits.values()),sum(hits.values()),acts,sum(bad.values()),bad.most_common(6),now(),flush=True)
    p.close();m.close()
    store(f'generated/stress/{tag}.json',dict(ver=ver,n=n,cases=n*3,acts=acts,hits=hits,bad=bad,at=now()))
if __name__=='__main__':check(sys.argv[1],sys.argv[2],int(sys.argv[3]))
