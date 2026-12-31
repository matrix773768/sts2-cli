"""Condition the frozen values on *each* visible initial hand. Independent backward check."""
from resume import *
from op4cache import Packed,op,location
from physical2 import compact
from trial import peak
from functools import lru_cache
LAB=W/'review'/'opening'
def schedule():
    plan=read(A/'seapunk/plan.json');work=[[]for _ in range(4)]
    old={p['a']:p for p in (read(f)for f in (A/'seapunk').glob('exact-*.json'))if p['closed']}
    assert sorted(old)==plan['new']
    for a in sorted(old,key=lambda a:-old[a]['elapsed']):
        r=min(work,key=lambda q:sum(old[m]['elapsed']for m in q))
        r.append(a)
    return work,old
def init():
    LAB.mkdir(exist_ok=True,parents=True)
    order,ref=schedule()
    stamp('LOCK-OPENING',dict(lanes=order,depths={i:x['t']for i,x in ref.items()},status='review of fixed choices only'),
        [DOC/'OPENING.md',DOC/'SEAPUNK-PROOF.csv',OLD/'SEA-ROOTS.csv',P/'op4cache.py',P/'physical2.py'])
    print(order)
def policy(a,g0,m):
    hp=f'{g0[1]}.{g0[2]}'
    p=W/'physical'/f'{a}-{g0[1]}_{g0[2]}-{m}.gz'
    old=read(p.with_suffix('.ok'))
    assert digest(p)==old['sha']
    words={}
    with gzip.open(p,'rt')as f:
        for line in f:
            tag,actor,x,y,*r=line.strip().split(',')
            assert actor==m and x+'.'+y==hp
            if tag!='PAIR':continue
            k=(*map(int,r[:8]),r[8],r[9],*map(int,r[10:12]))
            assert k not in words
            words[k]=(op.word(r[13]),int(r[14]))
    @lru_cache(None)
    def starting(turn,g,b):
        cases,n=op.draws(a,g[-1],b)
        return sum(F(w,n)*after(turn,g,h,r,3,0)for h,r,w in cases)
    @lru_cache(None)
    def after(turn,g,h,b,e,d):
        word,paid=words[compact(turn,g,h,b,e,d)]
        cost,outs,n,length=op.boundary(a,g,h,b,e,d,word)
        assert len(word)==length and paid==cost
        return F(paid)+sum(F(w,n)*(starting(turn+1,k,u)if advance else after(turn,k,z,u,v,r))
                           for advance,k,u,z,v,r,w in outs)
    result={}
    hands,n=op.draws(a,g0[-1],op.deck(a))
    for h,b,w in hands:
        word,paid=words[compact(0,g0,h,b,3,0)]
        result[h]=word,paid,after(0,g0,h,b,3,0)
    root=sum(F(w,n)*result[h][2]for h,b,w in hands)
    assert root==F(old['cost']) and after.cache_info().currsize==len(words)==old['n']
    starting.cache_clear();after.cache_clear()
    return result
def solve_one(a,ref):
    safe()
    target=LAB/f'initial-{a}.csv'
    if target.with_suffix('.ok').exists():
        assert digest(target)==read(target.with_suffix('.ok'))['sha'];return
    depth=ref['t'];tag='k'+str(op.width(a,depth))
    assert digest(location(tag))==ref['sha']==read(OLD/'LOCK-CACHE.json')['sha256'][location(tag).relative_to(R.parent).as_posix()]
    start=time.perf_counter();rows0=[];budget=0
    with closing(Packed(tag))as lab:
        for j,g in enumerate(op.roots(19)):
            safe(False)
            hp=f'{g[1]}.{g[2]}'
            records={m:policy(a,g,m)for m in ('D21','A21')}
            hands,n=op.draws(a,g[-1],op.deck(a))
            total=F();mass=F()
            for i,(h,b,w)in enumerate(hands):
                lo,hi,rem,top,_,_,menu,_=lab.call(int(not(i or j)),a,depth,g,b,h,3,0,True)
                assert lo==hi and rem=='0' and menu[top][1]==lo
                prob=F(w,n)
                total+=prob*F(lo);mass+=prob
                for m,v in records.items():
                    word,payment,cost=v[h]
                    charge,lower,upper=menu[word]
                    assert charge==payment
                    ll=F(lower);uu=min(cost,F(upper))if upper!='inf'else cost
                    assert F(lo)<=ll<=uu<=cost,(a,hp,h,m,lo,ll,uu,cost)
                    reg=cost-F(lo)
                    rows0.append(dict(a=a,hp=hp,m=m,hand=op.hand(h),bag=op.hand(b),conditional=str(prob),
                       arrival=str(prob/12),opt=lo,policy=str(cost),R=float(reg),impact=float(reg*prob/12),
                       played=op.show(word),ideal=op.show(top),paid=payment,immediate_lo=float(ll-F(lo)),
                       immediate_hi=float(uu-F(lo)),rest_lo=float(cost-uu),rest_hi=float(cost-ll)))
            old=ref['roots'][j]
            assert hp==old['hp']and mass==1 and total==F(old['lo'])==F(old['hi'])
            budget=max(budget,peak(lab.p))
            assert budget<5.5e9
            print(a,hp,len(rows0),round(time.perf_counter()-start,1),budget,flush=True)
    save(target,rows0)
    dump(target.with_suffix('.ok'),dict(sha=digest(target),n=len(rows0),seconds=time.perf_counter()-start,peak=budget))
def lane(i):
    plan=read(DOC/'LOCK-OPENING.json')['plan']
    s,r=schedule()
    assert s==plan['lanes']
    for a in s[i]:
        assert now()<END
        while ram()<8.5e9:safe(False);time.sleep(10)
        solve_one(a,r[a])
def summary():
    chosen=[];summary=[];logs=[]
    plan=read(A/'seapunk/plan.json');s,ref=schedule()
    for a in plan['new']:
        f=LAB/f'initial-{a}.csv';p=read(f.with_suffix('.ok'))
        assert digest(f)==p['sha']
        all0=list(rows(f));logs.append(dict(a=a,**p))
        for m in ['D21','A21']:
            z=[r for r in all0 if r['m']==m]
            assert sum(F(r['arrival'])for r in z)==1
            for hp in plan['hp']:
                q=[r for r in z if r['hp']==hp]
                old=read((W/'physical'/f"{a}-{hp.replace('.','_')}-{m}.ok"))
                for key,back in [('opt','opt'),('policy','cost')]:
                    assert sum(F(r[key])*F(r['conditional'])for r in q)==F(old[back])
            for k in ('R','impact'):
                chosen.append(dict(rank=k,**max(z,key=lambda r:float(r[k]))))
            summary.append(dict(a=a,m=m,n=len(z),R=sum(float(v['impact'])for v in z),
               open=sum(r['immediate_lo']!=r['immediate_hi']for r in z),
               **{k:sum(float(F(r['arrival']))*float(r[k])for r in z)for k in ('immediate_lo','immediate_hi','rest_lo','rest_hi')}))
    save(DOC/'OPENING-EXTREMES.csv',chosen);save(DOC/'OPENING-BY-DECK.csv',summary);save(DOC/'OPENING-PROOF.csv',logs)
    print(len(chosen),sum(q['n']for q in logs),sum(r['open']for r in summary))
if __name__=='__main__':
    if sys.argv[1]=='init':init()
    elif sys.argv[1]=='summary':summary()
    else:lane(int(sys.argv[1]))
