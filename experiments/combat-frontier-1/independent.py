"""Independent reader: historical primitive Python rules, physical subsets, cold policy via pipe."""
from native import *
from functools import lru_cache
from collections import Counter
import importlib,math
letters="SDBCHIPRFV"
def bag(word):return tuple(word.upper().count(c)for c in letters)
def public(g,h,b,e,d):return encode((g,list(h),list(b),e,d),0)[:-1]
def code(key):return ''.join(k[0].lower() for k in key)
def check(c,m,hp,budget=6):
    i,a,hps=config(c)
    op=importlib.import_module('rules4' if c>=24 else 'rules3')
    g=op.state(i,[hp])if c<24 else op.roots(0 if i==5 else 4)[0]
    z=server(c,budget,m,True);marks=Counter()
    def validate(st,seq,paid,n,outs):
        cost,targets,den,l=op.boundary(a,*st,seq)
        assert cost==paid and l==len(seq) and den==n and outs==targets
        if outs:assert sum(x[-1]for x in outs)==n
    def wrong(fun):
        try:fun()
        except (AssertionError,ValueError,IndexError):marks['reject']+=1
        else:raise AssertionError('tamper accepted')
    @lru_cache(None)
    def pre(g,b):
        if sum(b)<5:marks['shuffle']+=1
        deals,den=op.draws(a,g[-1],b)
        return sum(F(w,den)*node(g,h,r,3,0)for h,r,w in deals)
    @lru_cache(None)
    def node(g,h,b,e,d):
        st=(g,h,b,e,d)
        (choice,pay,x,extra,src,quoted,short,raw),=ask(z,public(*st))
        marks['segment']+=1
        if marks['segment']<=2:
            # Permute physical copies without disclosing any order.
            ids=[k for k,n in enumerate(b) for _ in range(n)]
            ids.reverse();r=tuple(ids.count(k) for k in range(10))
            assert r==b and choice==ask(z,public(g,h,r,e,d))[0][0]
            marks['permuted']+=1
        paths={code(p):p for p in op.segments(a,g,h,e,d)}
        facts={k:(int(y),int(x))for k,y,x in (w.split('-')for w in raw.split('.'))}
        assert sorted(paths)==sorted(facts) and choice in short.split('.')
        for k,p in paths.items():
            cost,outs,n,l=op.boundary(a,*st,p)
            assert l==len(p) and facts[k][0]==cost
            if outs:assert facts[k][1]==g[1]-outs[0][1][1]
            else:assert facts[k][1]>=g[1]
            marks['legal']+=1
        marks['removed']+=len(paths)-len(short.split('.'))
        seq=paths[choice]
        cost,outs,den,l=op.boundary(a,*st,seq)
        validate(st,seq,int(pay),den,outs)
        if not marks['reject']:
            wrong(lambda:validate(st,seq,int(pay),den+1,outs))
            wrong(lambda:validate(st,seq+('E',),int(pay),den,outs))
            wrong(lambda:validate(st,seq,int(pay)+1,den,outs))
        if src=='9':marks['cert']+=1
        if not outs:return F(cost)
        if outs[0][0] and len(outs)>1:marks['intent']+=1
        if not outs[0][0]:
            marks['extra']+=1
            if not sum(b):marks['midshuffle']+=1
        return cost+sum(F(w,den)*(pre(q,r)if turn else node(q,u,r,battery,block))for turn,q,r,u,battery,block,w in outs)
    try:value=pre(g,op.deck(a))
    finally:close(z)
    ref=F(hps[hp].get('lower',hps[hp].get('L')))
    tag='M'if c<=15 else 'L' if c<=23 else 'X'
    row,=[r for r in rows(W/f'{tag}-roots.csv')if int(r['cell'])==c and r['mode']==m and int(r['budget'])==budget and int(r['hp'])==hp]
    delta=abs(float(row['loss'])-float(value))
    assert delta<1e-8 and value>=ref
    return dict(cell=c,mode=m,hp=hp,budget=budget,paid=str(value),regret=float(value-ref),diff=delta,**{k:marks[k]for k in 'segment legal removed permuted reject shuffle extra midshuffle intent cert'.split()})
def audit(label):
    sys.path.insert(0,str(E.parent/f'combat-optimal-{label}'))
    data=[]
    tests=[(2,'A1',58),(2,'A2',58),(1,'tail',59),(3,'plan',58),(5,'plan',44),(8,'clock',47),(14,'A2',41),(18,'K6',58),(23,'K0',47)] if label==3 else [(24,'plan',70,7),(27,'A2',76,7)]
    for args in tests:
        z=check(*args);print(args,z['diff'],z['segment'],z['extra'],z['intent'],z['cert'],flush=True);data.append(z)
    save(D/f'RECHECK-{label}.csv',data)
if __name__=='__main__':audit(int(sys.argv[1]))
