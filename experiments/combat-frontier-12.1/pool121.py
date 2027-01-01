"""Discovery by legal public commitments. Screen on mechanics, not continuation reward."""
from pay121 import *
import itertools
def inventory(b):
    def zone(k):
        return sorted((c['kind'],c['level'])for c in b[k])
    return (sorted(zone('discard')+zone('hand')),zone('exhaust'),zone('top'),
            sorted((c['kind'],c['level'],m)for c,m in b['bag']),zone('bottom'))
def law(c):
    # Exact first ordinary card law where the player draws from a pinned card,
    # existing bag, or a fresh shuffle. Retain numerator and denominator.
    if c['top']:return [(sig(c['top'][0]),1)]
    bag=Counter()
    for v,n in c['bag']:bag[sig(v)]+=n
    if not bag:
        if c['bottom']:return [(sig(c['bottom'][0]),1)]
        bag.update(sig(v)for v in c['discard'])
    g=math.gcd(*bag.values())or 1
    return sorted((k,n//g)for k,n in bag.items())
def actor(b):return [(e['kind'],e['hp'],e['block'],e['powers'])for e in b['enemies']]
def proposal(b):
    return [(e['hp'],e['attack'])for e in b['enemies']if living(e)]
def threat(b):
    return sum(math.prod(e['attack'])for e in b['enemies']if e['attack']and living(e))
def select(nodes,root):
    b=nodes[0]['b'];j=initial(b)
    if j is None or b['choice']:return {}
    alts={}
    for i,n in enumerate(nodes):
        u=n.get('b')
        if not u or u['choice']or 'EndTurn'not in n['m']:continue
        if any(not living(e)for e in b['enemies']if e['hp']>0)or len(u['enemies'])!=len(b['enemies']):continue
        if any(living(e)!=living(v)for e,v in zip(u['enemies'],b['enemies'])):continue
        if not distinct(u,j):continue
        pay=flow(e for a in branch(nodes,i) for e in a['events'])[0]
        cost=pay+max(0,threat(u)-u['block'])
        if u['hp']<=cost:continue
        d=tuple(e['hp']for e in u['enemies'])
        change=any(e.get('draws')for e in branch(nodes,i))or b['top']!=u['top']
        tag=(d,u['hp'],u['block'],sig(inventory(u)),sig(u['powers']),sig(actor(u)),change)
        seq=moves(nodes,i)+[n['m'].index('EndTurn')]
        if tag not in alts or len(seq)<len(alts[tag][0]):alts[tag]=(seq,cost,pay)
    count=Counter();answer={}
    for (a,(w,c,x)),(d,(v,h,y))in itertools.combinations(alts.items(),2):
        gap=abs(a[0][j]-d[0][j])
        tags=[]
        if a[0]==d[0]and c==h and (a[3]!=d[3]or a[4]!=d[4]):tags.append(('inventory',int(a[3]!=d[3])*5))
        if c!=h and gap:tags.append(('demand',15-min(abs(gap-6),12)))
        if a[3]!=d[3]and(a[6]or d[6]or sum(n for _,n in b['bag'])<5):tags.append(('draw',int(a[6]or d[6])*8))
        if sum(living(e)for e in b['enemies'])>=2 and a[0]!=d[0] or a[4]!=d[4] and any(k in str(b['hand'])for k in ('DemonForm','Inflame')):
            tags.append(('target',sum(t!=s for t,s in zip(a[0],d[0]))*12+min(gap,18)))
        if 2<=gap<=16:tags.append(('rectangle',12-abs(gap-6)+int(c!=h)*3))
        for tag,bonus in tags:
            score=bonus-abs(len(w)-len(v))*.4
            if score>count.get(tag,-100):
                count[tag]=score;answer[tag]=[w,v]
    return answer
def scan(g,n='0',skip='0'):
    guard();t=time.monotonic()
    parents=read(F/f'pairs/{g}.json')
    priorities={r['id']for r in parents}
    files=sorted((W/f'events/{g}').glob('*.gz'),key=lambda p:(p.stem not in priorities,sig([121,p.stem])))
    if int(n):files=files[:int(n)]
    totals=Counter()
    with closing(Probe())as pr:
        for i,p in enumerate(files[int(skip):]):
            path=W/f'menus/{g}/{p.name}'
            if path.exists():continue
            if i%10==0:guard(False)
            v=read(p);tape=v['tape'];k=v['id'];pool=[]
            for j,s in enumerate(v['full']['trail']):
                b=s['b']
                if not b or b['choice'] or sum(m.startswith('PlayCard')for m in s['m'])<1:continue
                if g=='train'and j and not v['full']['trail'][j-1]['cuts']and j%3:continue
                pre=tape[:j];root=sig(b)
                z=pr(k,pre,depth=2,cap=512)
                assert z['nodes'][0]['b']==b
                a=select(z['nodes'],root)
                if not a:continue
                da=[j for j in range(len(b['enemies'])) if distinct(b,j)]
                totals.update(a.keys())
                pool.append(dict(id=k,root=root,donor=v['donor'],step=j,prefix=pre,options=a,
                    target_index=da[0],other=da[1]if len(da)>1 else None,enemy=actor(b),powers=b['powers'],turn=b['turn'],
                    attack=threat(b),cards=[c['kind'] for c in b['hand']],trunc=z['unresolved']))
            save(path,pool)
            if i%25==0:print(i,totals,time.monotonic()-t,flush=True)
    print(g,totals,time.monotonic()-t,flush=True)
def more(g='dev',n='160'):
    guard();start=time.monotonic()
    assert g=='dev'
    old={x['root']for x in read(F/'pairs/dev.json')}
    pool=[r for p in sorted((W/f'menus/{g}').glob('*')) for r in read(p)if 'rectangle'in r['options']and r['root']not in old]
    pool=sorted(pool,key=lambda x:sig([121,x['root']]))
    plan=[]
    for i,r in enumerate(pool[:int(n)]):
        r['actions']=r['options']['rectangle']
        plan.append([r,1301000000000000+1000*i,int(sig([r['root'],121])[:8],16)%4*3])
    save(W/f'rosters/v3rect{n}.gz',plan)
    with closing(Probe())as pr:
        for i,(r,key,off)in enumerate(plan):
            dest=W/f"paid/challenge/{r['root']}.gz"
            if dest.exists():continue
            res=rectangle(pr,r,key,off)
            save(dest,dict(r=r,key=key,**res))
            if not i%12:guard(False)
    print(len(pool),len(plan),time.monotonic()-start)
    count('challenge')
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
