"""Exercise new boards whose card combinations cannot enter the E58 strike codec."""
from experiments8 import *
def cases():
    for i in range(192):
        w=get(f'p2/dev/{i:04}.gz')['world']
        for j,f in enumerate(w['ov_fights']):
            e=f['entry'];c={v['kind']for v in e['deck']}
            if h.blocked(dict(cards=c,pots=e['potions'])):
                yield [i,j,'card'if 'HellraiserCard'in c else'power',f['enc']]
def test_new(tag):
    verify()
    hits=list(cases());assert len(hits)==19
    base='interactions/'+tag
    if not (OUT/base/'plan.json').exists():save(base+'/plan.json',dict(dev=hits,binary=digest(binary(tag)),source=pins(),at=now()))
    events=Counter();freq=Counter()
    from scope8night import live
    with closing(Verify())as v,closing(Host(tag))as host:
        for i,j,kind,enc in hits:
            path=base+f'/{i}_{j}.gz'
            if not (OUT/path).exists():
                r=from_p2(v.probe,'dev',[i,j]);assert h.protected(r)
                q={}
                for k,policy in [('P',None),('U',COMMON),('E',PAIR)]:
                    x=one(v,host,None,r,k,dict(policy,math=True)if policy else None)
                    assert not x.get('gap'),x.get('gap')
                    if k!='P':
                        assert x['scope']['pass_to_native']==['unsuitable-strike-codec']and x['entry']['held']
                    else:
                        def observe(**args):
                            f=v.probe(**args);x['mechanism']=live(f);return f
                        h.inspect(r,x,observe)
                    q[k]=x
                save(path,orjson.dumps(dict(pos=[i,j],kind=kind,enc=enc,results=q)))
            q=get(path)['results']
            for k,x in q.items():
                taps={n:t for n,t in x['mechanism']['events'].items()if any(z in n for z in ['Hellraiser','ExpectAFight','PowerPotion'])}
                events.update(taps);freq.update(taps.keys())
            info('new',i,j,enc,[q[k]['settled']for k in 'PUE'])
    info('checks',len(hits),len(set(i for i,*_ in hits)),freq,events)
if __name__=='__main__':test_new(sys.argv[1])
