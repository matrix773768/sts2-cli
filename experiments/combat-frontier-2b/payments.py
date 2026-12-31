"""Conditional compensation under ex ante legal, adaptive optimal play after one promise."""
from swap import *
HOME=W/'paths'
TARGET=[19,20,18,24,15,21,14,23]
def register():
    safe()
    HOME.mkdir(exist_ok=True)
    stamp('LOCK-CASES',dict(cells=TARGET,kind='conditional optimal schedules from observed public states. Diagnostic extremes only.'),
        [DOC/'CASES.md',DOC/'SWAP-PLAN-EXAMPLES.csv',OLD/'LOCK-CACHE.json'])
def edges(a,s,w):
    g,h,b,e,d=s
    fee,children,n,lenw=op.boundary(a,g,h,b,e,d,w)
    assert lenw==len(w)
    if not children:return fee,[]
    u=[]
    for flip,q,rest,hand,energy,block,weight in children:
        if flip:
            fresh,z=op.draws(a,q[-1],rest)
            for hh,bb,x in fresh:u.append((F(x*weight,n*z),(q,hh,bb,energy,block)))
        else:u.append((F(weight,n),(q,hand,rest,energy,block)))
    assert sum(p for p,_ in u)==1
    return fee,u
def compute(a,label,smoke=False):
    r=next(u for u in rows(DOC/'SWAP-PLAN-EXAMPLES.csv')if int(u['a'])==a and u['label']==label)
    z=HOME/f'{a}-{label}.gz'
    if z.with_suffix('.ok').exists():assert read(z.with_suffix('.ok'))['sha']==digest(z);return
    safe()
    origin=time.perf_counter()
    meta,states=loadq(a)
    j=int(r['key']);t,st,depth,V,w,menu=states[j]
    master=int(r['master'])
    [event]=[u for u in meta['events']if u[0]==master and u[1]=='T'and u[5]==j]
    assert t+1==int(r['turn'])and st[0][5]==t
    words=[event[6],event[10]]
    assert [op.show(op.word(x))for x in words]==[r['word'],r['alternative']]
    del meta,states
    version='k'+str(op.width(a,depth))
    assert digest(location(version))==read(OLD/'LOCK-CACHE.json')['sha256'][location(version).relative_to(R.parent).as_posix()]
    with closing(Packed(version))as oracle:
        high=0;calls=0;before=0
        evidence=[]
        @lru_cache(None)
        def continuation(s):
            nonlocal high,calls,before
            g,h,b,e,d=s
            if calls%100==0:
                safe(False)
                if now()>HAND:raise TimeoutError()
                high=max(high,peak(oracle.p))
                if high>=4.35e9 and calls-before>=100:
                    oracle.close();oracle.__init__(version);before=calls
                assert high<5.5e9
            stage=g[5]-t
            assert depth>stage
            l,u,_,word,c,*_=oracle.call(int(calls==0),a,depth-stage,g,b,h,e,d,False)
            calls+=1
            assert l==u,(a,s,l,u)
            f=F(l)
            evidence.append([s,l,word,c])
            v,wash,note=follow(s,word)
            assert v==f and (note[0][0] if word[-1]=='E' else 0)==c,(s,v,f,word,c)
            return f,wash,note,word
        def follow(s,word):
            g=s[0]
            fee,child=edges(a,s,word)
            price=F(fee);zero=F(0 if child else 1)
            # cost on this hand, probability of surviving enemy 0 and 1,
            # occurrence of this turn and probability of the lethal hit.
            vec=[[F(fee),F(),F(),F(1),F(0)]]
            if not child:vec[0][4]=F(1)
            end=word[-1]=='E'
            if end:
                y=child[0][1][0]
                for k in (1,2):vec[0][k]=F(y[k]>0)
            for p,q in child:
                x,z,u,_=continuation(q)
                if fee==0:zero+=p*z
                price+=p*x
                for k,vals in enumerate(u,int(end)):
                    if len(vec)<=k:vec.append([F()for _ in range(5)])
                    for l,val in enumerate(vals):
                        if not end and k==0 and l==3:continue
                        vec[k][l]+=p*val
            assert 0<=zero<=1 and sum(q[4]for q in vec)==1
            assert sum(q[0]for q in vec)==price
            return price,zero,vec
        out=[]
        for i,code in enumerate(words):
            word=op.word(code);fee,children=edges(a,st,word)
            cost,zr,turns=follow(st,word)
            assert (fee,cost)==menu[code]
            parts=[];nxt=F()
            for p,s in children:
                v,wash,note,action=continuation(s)
                parts.append([str(p),s,str(v),str(wash),action])
                nxt+=p*wash
            assert fee or zr==nxt
            a0=turns[0][0]
            out.append(dict(word=word,fee=fee,price=str(cost),zero_after_word=str(nxt),
                conditional=str((cost-fee)/(1-nxt))if nxt<1 else None,current=str(a0),future=str(cost-a0),
                turns=[list(map(str,x))for x in turns],first=parts))
        elapsed=time.perf_counter()-origin
        high=max(high,peak(oracle.p));assert high<5.5e9
        print(a,label,calls,round(high/1e9,2),round(elapsed,2),[round(float(F(v['price'])),4)for v in out],flush=True)
        if not smoke:
            with gzip.open(z,'xb',compresslevel=3)as f:
                f.write(orjson.dumps(dict(source=r,t=t,s=st,depth=depth,margin=str(F(out[0]['price'])-F(out[1]['price'])),paths=out,evidence=evidence)))
            dump(z.with_suffix('.ok'),dict(sha=digest(z),peak=high,calls=calls,seconds=elapsed,exe=version))
        continuation.cache_clear()
def run():
    for a in TARGET:
        for label in ('correct','damage'):
            if now()>=HAND:return
            while ram()<8e9:safe(False);time.sleep(60)
            compute(a,label)
if __name__=='__main__':
    if sys.argv[1]=='lock':register()
    elif sys.argv[1]=='batch':run()
    else:compute(int(sys.argv[1]),sys.argv[2],True)
