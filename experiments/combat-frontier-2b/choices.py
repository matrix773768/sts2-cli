"""Opportunity at an information boundary. All terms use the same state, rule set and continuation.
Partition all observed regret by nested subsets, using interval arithmetic when needed.
"""
from prices import *
from collections import Counter,defaultdict
from functools import lru_cache
M=['T','P','D21','M21','A21']
INF=math.inf
def readv(y):return F(y) if y!='inf' else INF
def le(a,b):
    lo=max(0,a[0]-b[1])if b[1]!=INF else F()
    hi=a[1]-b[0]if a[1]!=INF else INF
    assert 0<=lo<=hi,(a,b)
    return lo,hi
def best(lst):
    a=list(lst)
    return min(x[0]for x in a),min(x[1]for x in a)
def tight(q):return q[0]==q[1]
def category(a,g,h,b,e,d,w):
    if w[-1]=='E':return 'end'
    if w[-1][0]not in 'PR':return 'kill'
    if w[-1]=='R':return 'R'
    for v in w:g,h,e,d,_=op.step(a,g,h,e,d,v)
    return 'kill' if op.dead(g)else 'P'
@lru_cache(8192)
def targets(w):return frozenset(x[1]for x in w if len(x)>1)
def law(a,st,prefix,pending):
    fee,opt,n,_=op.boundary(a,*st,prefix)
    if not opt:return None
    law=Counter()
    for nxt,g,b,h,e,d,p in opt:
        assert not nxt
        for x in pending:
            if op.dead(g) or x not in op.legal(a,g,h,e):return None
            g,h,e,d,c=op.step(a,g,h,e,d,x)
            assert c==0
        if op.dead(g):return None
        # The burn and discard pool can be reconstructed from these counts.
        law[g,h,b,e,d,fee]+=F(p,n)
    assert sum(law.values())==1
    return law
def price_word(a,st,w,V,menu,cat):
    code=cat[w]
    aim=targets(w)
    match=[v for v in menu if cat[v]==code]
    same=[v for v in match if targets(v)<=aim]
    safe_words=[w];unsafe=[];defer=[]
    if code in ('P','R')and len(w)>1:
        obs=law(a,st,w,())
        for k in range(len(w)-1):
            short=w[:k]+w[-1:]
            if short not in menu or cat[short]!=code:continue
            env=law(a,st,short,w[k:-1])
            if env==obs:
                assert menu[short][0]<=menu[w][1]
                safe_words.append(short)
            else:unsafe.append(short)
    levels=[V,best(menu[v]for v in match),best(menu[v]for v in same),best(menu[v]for v in safe_words),menu[w]]
    delta=le(menu[w],V)
    rec=dict(zip(('event','target','other','delay'),[le(r,l)for r,l in zip(levels[1:],levels)]))
    rec['regret']=delta
    if all(map(tight,rec.values())):
        assert sum(x[0]for k,x in rec.items()if k!='regret')==delta[0]
    force=max((le(menu[v],menu[w])[0]for v in unsafe if menu[v][0]>=menu[w][1]),default=F())
    earlier=best(menu[v]for v in unsafe)if unsafe else menu[w]
    alt=le(menu[w],earlier)[0]if earlier[1]<=menu[w][0]else F()
    record=dict(events=1,draw=int(code in ('P','R')),prepaid=int(code in ('P','R')and len(w)>1),
                nonempty=int(sum(st[2])>0),exchange=int(len(safe_words)>1),helps=int(rec['delay'][0]>0),
                failed=int(bool(unsafe)),wrong_if_early=int(force>0),better_if_early=int(alt>0),
                upper_cost_if_early=float(force),potential_early=float(alt),already=int(len(w)==1 and code in ('P','R')),
                gap=int(not all(map(tight,rec.values()))))
    best_swap=min(safe_words,key=menu.get)
    return record,rec,code,best_swap,unsafe
def report(a):
    safe()
    dest=ST/f'C-{a:02}.gz'
    done=dest.with_suffix('.ok')
    p=result(a)
    if done.exists():assert digest(dest)==read(done)['sha']and read(done)['Q']==digest(p);return
    assert read(p.with_suffix('.ok'))['sha']==digest(p)
    with gzip.open(p)as stream:
        header=orjson.loads(next(stream))
        assert header['a']==a and header['inputs']==[digest(path('pass',z,a).with_suffix('.ok'))for z in range(6)]
        byid=defaultdict(list)
        for x in header['events']:byid[x[5]].append(x)
        output=[];issues=[];illustrations={};retries={}
        for ln in stream:
            v=orjson.loads(ln)
            if v[0]=='retry':
                assert v[1]not in retries;retries[v[1]]=v[2:];continue
            j,t,raw,horizon,lo,hi,res,opt,actions=v
            g,h,b,e,d=raw
            state=tuple(g),tuple(h),tuple(b),e,d
            V=readv(lo),readv(hi)
            menu={op.word(x):(readv(l),readv(r)) for x,c,l,r in actions}
            if j in retries:
                z,st,depth,l,r,_,_,old=retries.pop(j)
                assert t==z and st==raw and horizon>depth and readv(l)<=V[1]and readv(r)>=V[0]
                for w,_,y,x in old:
                    q=menu[op.word(w)]
                    assert readv(y)<=q[1] and q[0]<=readv(x)
            assert best(menu.values())==V,(a,j,V,best(menu.values()))
            assert set(menu)==set(op.segments(a,state[0],state[1],e,d))
            cat={w:category(a,*state,w)for w in menu}
            computed={}
            for s,m,idx,turn,off,q,w,c,dead,options,f in byid.pop(j):
                assert t==turn
                word=op.word(w)
                if w not in computed:computed[w]=price_word(a,state,word,V,menu,cat)
                cnt,terms,code,swap,bad=computed[w]
                facts=cnt.copy();values=terms.copy()
                if m=='T':
                    assert w in options
                    price=best(menu[op.word(x)]for x in options)
                    values['miss']=le(price,V);values['rank']=le(menu[word],price)
                    alt=menu[op.word(f)]
                    values['fix']=le(tuple(max(x,y)for x,y in zip(menu[word],alt)),alt)
                    values['harm']=le(tuple(max(x,y)for x,y in zip(menu[word],alt)),menu[word])
                    facts['swap_on_menu']=int(swap!=word and word4(swap)in options)
                    facts['best_new']=int(f not in options)
                    facts['changed']=int(f!=w)
                    facts['fix_offmenu']=float(values['fix'][0])*facts['best_new']
                    facts['proven_better']=float(max(0,price[0]-alt[1]))
                case=dict(a=a,s=s,m=m,idx=idx,turn=turn+1,off=off,dead=dead,word=w,category=code)
                for field,(l,r) in values.items():
                    if not l==r:issues.append(dict(case,field=field,low=str(l),high=str(r)))
                    facts[field]=float(l);facts[field+'_hi']=float(r)
                facts['early']=float(terms['regret'][0])*(turn<2)
                facts['both']=float(terms['regret'][0])*(min(g[1:3])>0)
                output.append(dict(case,key=j,metrics=facts))
                examples={k:facts[k]for k in ('delay','target','event','other','regret','upper_cost_if_early','potential_early')}
                if m=='T':examples.update({k:facts[k]for k in ('miss','rank','fix','harm')})
                for k,n in examples.items():
                    if n>0 and n>illustrations.get((k,m),(-1,))[0]:
                        illustrations[k,m]=(n,dict(label=k,margin=n,**case,g='.'.join(map(str,g)),hand=op.hand(h),bag=op.hand(b),energy=e,block=d,
                            played=op.show(word),opt=op.show(op.word(opt)),swap=op.show(swap),unverified='|'.join(op.show(v)for v in bad),
                            D21=op.show(op.word(f)),fee=c,V=str(V[0]),Q=str(menu[word][0]),swap_price=str(menu[swap][0]),state=j))
        assert not byid and not retries and len(output)==len(header['events'])
    assert all(math.isfinite(x)for r in output for x in r['metrics'].values())
    payload=dict(rows=output,examples=[x[1]for x in illustrations.values()],issues=issues)
    with gzip.open(dest,'xb',compresslevel=2)as fp:fp.write(orjson.dumps(payload))
    dump(done,dict(a=a,count=len(output),gaps=len(issues),Q=digest(p),sha=digest(dest),utc=now()))
    print('parsed',a,len(output),len(issues),flush=True)
def run():
    todo=list(range(28))
    while todo and now()<HAND:
        for a in todo:
            if not result(a).with_suffix('.ok').exists():continue
            report(a);todo.remove(a)
            break
        else:time.sleep(80)
    print('left',todo)
if __name__=='__main__':
    if len(sys.argv)==2:report(int(sys.argv[1]))
    else:run()
