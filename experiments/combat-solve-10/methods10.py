from base10 import *
from contextlib import contextmanager
from types import SimpleNamespace
FIELDS='winner key initial initial_nodes initial_ends first_ns first_pool_ns nodes edges ends added fresh extra_ns left discover trials cuts decisions revised inner_add inner_won net_calls net_ns walks actions turns events forced tail_nodes tail_edges cache'.split()
def config(mode,k=3,add=5,op=6,cap=400,ask=4,n=24,d=1,width=3,inner=4,eval=0,salt=0x64cb5):
    return [mode,k,add,op,cap,ask,n,d,width,inner,eval,salt]
METHODS=dict(A=config(0,n=64),B=config(1),C=config(2),D=config(3,n=16),K=config(4,n=16),F=config(2,n=64,d=0),
             G=config(2,n=12,d=0,eval=1),H=config(2,n=18,d=1,eval=1),I=config(2,n=16,d=2,inner=3,eval=1),
             J=config(2,n=42,eval=2),U=config(2,k=6,add=8,op=40,cap=1200,n=36,width=4,inner=5),
             L=config(1,k=6,add=8,op=40,cap=1200,n=36,width=4,inner=5),
             W=config(1,k=8,op=400,add=0,n=24),a=config(0),T=config(2,n=24,d=2,eval=2),
             b=config(1,n=8),c=config(2,n=8),X=config(2)+[48],
             p=config(1,cap=18),q=config(2,cap=18))
@contextmanager
def engine():
    with b.engine()as h:
        h.stdin.write('weights '+(DOC/'WEIGHTS.txt').read_text().strip()+'\n');h.stdin.flush()
        assert h.stdout.readline().strip()=='end'
        yield h
def root(rank):
    z=roots(rank)
    return SimpleNamespace(code=z['code']),tuple(z['state'])
def query(h,g,s,cfg):
    started=b.NS()
    data=solve(h,'online',g,s,cfg[:12])
    result=dict(pool=[],signals=[],values=[],changes=[])
    for tag,a in data:
        if tag=='P':
            assert a[0]==len(result['pool'])
            result['pool'].append(list(a[1:]))
        if tag=='V':
            assert a[0]==len(result['values'])
            result['values'].append(a[1])
        if tag=='H':result['signals'].append(list(a))
        if tag=='M':result['changes'].append(list(a))
        if tag=='Q':result.update(dict(zip(FIELDS,a,strict=True)))
    w=result['winner'];front=result['pool']
    assert len(front)==len(result['values'])==result['initial']+result['added'] and front
    if len(cfg)==13:
        short=[i for i,u in enumerate(result['values'])if u<=min(result['values'])+250*cfg[6]]
        if len(short)>1:
            prices,stats=rescore(h,g,s,config(0,n=cfg[12],d=0,salt=0x48fe1),[front[i][:2]for i in short])
            assert not stats['cuts'] and w in short
            result.update(tiebreak=dict(before=w,short=short,prices=prices,stats=stats))
            if prices[short.index(w)]-min(prices)>=cfg[12]*100:
                w=result['winner']=short[prices.index(min(prices))]
    word,size=front[w][:2]
    result.update(ns=b.NS()-started,path=list(word.to_bytes(size,'little')))
    return result
def menu(*args):
    out=[]
    for a in args:
        for x in a['pool']:
            if x[:2]not in out:out.append(x[:2])
    return out
def rescore(h,g,s,cfg,paths):
    data=solve(h,'price',g,s,[*cfg,len(paths),*sum(paths,[])])
    assert data[-1][0]=='Q'
    stats=dict(zip(FIELDS,data[-1][1],strict=True))
    values=[v[1] for name,v in data if name=='V']
    assert len(values)==len(paths)
    return values,stats
def check(q):
    z=q.copy()
    for k in ('first_ns','first_pool_ns','extra_ns','net_ns','ns'):z.pop(k,None)
    return z
