"""Commitments from D. Do not inspect follow-up labels until the roster is locked."""
from native12 import *
from itertools import combinations
def live(e):return 0<e['hp']<1000000
def incoming(b):return sum(x['attack'][0]*x['attack'][1]for x in b['enemies']if live(x)and x['attack'])
def unpaid(b):return max(0,incoming(b)-b['block'])
def body(b):return tuple((x['kind'],x['hp'],x['block']) for x in b['enemies'])
def stock(b):
    # Hand and discard order are deliberately ignored here. No change for simply
    # playing a basic card that was going to enter discard anyway.
    def kinds(zone):return sorted((u['kind'],u['level'])for u in zone)
    return (kinds(b['discard']+b['hand']),kinds(b['exhaust']),[x['kind']for x in b['top']],
        [(x['kind'],n)for x,n in b['bag']])
def variants(r):
    f=r['nodes'];start=f[0]['b'];target=next((i for i,e in enumerate(start['enemies'])if live(e)),None)
    if target is None or start['hp']<=unpaid(start)+1:return {}
    choices={}
    for i,x in enumerate(f):
        b=x.get('b')
        if not b or b['choice'] or 'EndTurn'not in x['m'] or len(b['enemies'])!=len(start['enemies']):continue
        if any(not live(e) for e in b['enemies'])or b['hp']<=unpaid(b):continue
        key=(body(b),b['hp'],b['block'],str(b['powers']),str(stock(b)),incoming(b))
        seq=moves(f,i)+[x['m'].index('EndTurn')]
        if key not in choices or len(seq)<len(choices[key]):choices[key]=seq
    options={}
    for (a,u),(b,v) in combinations(choices.items(),2):
        da=start['hp']-a[1]+max(0,a[5]-a[2]);db=start['hp']-b[1]+max(0,b[5]-b[2])
        if a[0]==b[0] and a[4]!=b[4]:options.setdefault('inventory',(u,v))
        if da!=db and a[0]!=b[0]:options.setdefault('demand',(u,v))
        if a[4]!=b[4] and (sum(n for c,n in start['bag'])<5 or 'Headbutt' in {c['kind'] for c in start['hand']}):
            options.setdefault('draw',(u,v))
        if len(a[0])>=2 and sum(t!=z for t,z in zip(a[0],b[0]))>=2 or a[3]!=b[3] and 'Strength' in a[3]+b[3]:
            options.setdefault('target',(u,v))
    return options
def census(group):
    pool=[]
    for p in sorted((W/'natural'/group).glob('*.gz')):
        z=read(p)
        for r in z['records']:
            b=r['nodes'][0]['b']
            q=variants(r)
            if not q:continue
            pool.append(dict(id=z['id'],root=sig(b),donor=z['donor'],step=r['start'],prefix=z['tape'][:r['start']],
                target=b['enemies'][0]['kind'],options=q))
    return pool
def select(group):
    pool=census(group)
    print(group,len(pool),Counter(k for a in pool for k in a['options']))
    n=Counter();chosen={};types=Counter(k for a in pool for k in a['options'])
    for kind in sorted(('inventory','demand','draw','target'),key=types.get):
        for _ in range(36 if group=='train'else 13):
            x=min((x for x in pool if x['root'] not in chosen and kind in x['options']),
                key=lambda x:(n[x['donor']],len(x['options']),sig([12031,x['root']])),default=None)
            if not x:break
            q=x.pop('options')[kind]
            x.update(kind=kind,actions=q)
            chosen[x['root']]=x;n[x['donor']]+=1
    print(len(chosen),len(n),Counter(x['kind'] for x in chosen.values()),flush=True)
    save(W/f'pairs/{group}.json',list(chosen.values()))
def roll(group,start='0',stride='1'):
    guard()
    roster=read(W/f'pairs/{group}.json')
    t=time.monotonic();tot=Counter()
    with closing(Probe()) as probe:
        for i,r in enumerate(roster):
            dst=W/f"pairs/{group}/{r['root']}.gz"
            if i%int(stride)!=int(start)or dst.exists():continue
            guard(False)
            z=[]
            for w in range(9):
                key=1200000000000000+int(group=='dev')*10**10+i*10000+w
                for side,a in enumerate(r['actions']):
                    seq=r['prefix']+a
                    d=probe(r['id'],seq,depth=2 if w else 0,cap=2048,fork=[r['step'],key])
                    assert 'error' not in d and not d['unresolved'],(r,key,d.get('error'))
                    cuts=[c for f in d['trail'] if f['i']>=r['step'] for c in f['cuts']]
                    tail=cuts[0][0] if len(cuts)==1 else None
                    reached=bool(tail and d['nodes'] and d['trail'][-1]['i']==len(seq)-1)
                    z.append(dict(key=key,side=side,world=w,c=tail,arrived=reached,end=d['end'],cuts=len(cuts),
                        nodes=d['nodes'] if w and reached else [],events=cuts[0][1]if cuts else []))
                    tot.update(rows=1,miss=not reached,edges=len(d['nodes']))
            save(dst,dict(r=r,z=z))
            tot.update(roots=1,bytes=dst.stat().st_size)
            if tot['roots']%10==1:print(group,tot,time.monotonic()-t,flush=True)
    save(W/f'cost/pairs_{group}_{time.time_ns()}.json',dict(seconds=time.monotonic()-t,counts=tot))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
