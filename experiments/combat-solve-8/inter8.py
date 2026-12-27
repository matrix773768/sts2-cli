"""Budget ladder over exact tactical envelopes. An infinite upper bound stays explicit."""
from roll8 import *
from types import SimpleNamespace
from statistics import median
from fractions import Fraction as F
INF=2**64-1
META='unit lower upper first nodes edges hits rows terminals limit omitted cuts witnesses'.split()
def point8(u,g,s,conf,emit=False):
    at=NS()
    result=iter(map(int,u.call(g,'cert',s,*conf,int(emit))))
    ns=NS()-at
    o={k:next(result)for k in META}
    assert o['lower']<=o['upper']
    if o['upper']==INF:o.update(upper=None,gap=None,status='unbound')
    else:
        d=o['upper']-o['lower']
        o.update(gap=d/o['unit'],status='exact'if not d else'within'if d<=2*o['unit']else'wide')
    o.update(ns=ns,config=conf)
    pi=[]
    for _ in range(o['witnesses']):
        steps,turns,a,l,h,hand,bag,discard,n=[next(result)for _ in range(9)]
        sparse=[[next(result),next(result)]for _ in range(n)]
        pi.append([steps,turns,a,l,h,str(hand),str(bag),str(discard),sparse])
    assert next(result,None)is None
    if emit and o['upper']is not None:assert pi
    return o,pi
def subject(v):
    return SimpleNamespace(code=v['code'],enemy=v['code'][0]),tuple(map(int,v['state']))
def summaries(rows):
    print(len(rows),Counter(r['status']for r in rows),'ms median max sum',
        round(median(r['ns']for r in rows)/1e6,4),round(max(r['ns']for r in rows)/1e6,3),round(sum(r['ns']for r in rows)/1e6,3))
    print('diff',Counter(r['status'] for r in rows if r['status']!='unbound'and r['first']!=r['actual']))
    print('nonzero',Counter(r['status']for r in rows if r['upper']and r['lower']))
def run(tag,label,source='reached',states='1800',turns='1',steps='14',atoms='112',roster='all'):
    preflight()
    stops=read(Z/f'stops/{source}.gz')['stops'];out=[]
    cfg=list(map(int,(steps,turns,states,atoms)))
    with worker8(tag)as u:
        for i,v in enumerate(stops):
            g,s=subject(v)
            if s[124]or roster!='all'and str(i)not in roster.split(','):continue
            p,_=point8(u,g,s,cfg)
            out.append(dict(idx=i,rank=v['rank'],q=v['q'],actual=v['path'][0],**p))
    summaries(out)
    save(f'bounds/{label}.gz',dict(tag=tag,source=source,config=cfg,data=out))
if __name__=='__main__':run(*sys.argv[1:])
