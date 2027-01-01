"""Replay the sealed public F8 policy table through the actual OP4 carrier.
Only hp at the opening and the visible state select rows. Lookups contain
one decoded action and no offline prices or probabilities."""
from price8 import *
from public8 import decode
import wire8 as w
def index(a,pair):
    index0=PAIRS.index(pair)//4*4
    path=W/'long/D21'/f'{a}-{index0}-{index0+4}.gz'
    assert digest(path)==get(path.with_suffix('.ok'))['sha']
    out={};want=('%s.%s'%pair).encode()
    with gzip.open(path,'rb')as f:
        for line in f:
            if not line.startswith(b'P '):continue
            _,k,*p=line.split()
            if k!=want:continue
            s=tuple(map(int,p[:15]))
            assert s not in out
            out[s]=int(p[16])
    return out
def public(b):
    assert not b['top']and not b['bottom']and len(b['enemies'])==2
    # Legal post-reveal card zones. Decode carried cards with the same projection,
    # then split the visible hand back out. The exposed block belongs to this hand.
    view=dict(b,phase='PlayerTurnStart',hand=[],block=0,discard=b['discard']+b['hand'])
    axis=[(c,i==3)for i,c in enumerate(w.DUAL)]
    q,due,gap=decode(view,axis)
    assert q['pool']==w.DUAL and not gap['cards']
    hand=pack(op.counts(b['hand']))
    slots=[j for j,e in enumerate(b['enemies'])if e['hp']>0]
    def restore(x):
        return tuple(x[slots.index(j)]if j in slots else 0 for j in [0,1])
    return (b['round']-1,*restore(q['hp']),*restore(q['v']),q['power'],*restore(due[2:4]),hand,
         q['active'],q['bag'],0,b['energy'],b['block'],3-b['energy'])
def run():
    tick('entity',True);totals=Counter()
    with closing(op.Lab())as lab:
        for a in DECKS:
            path=W/'entity'/f'{a}.gz'
            if path.exists():totals.update(get(path)['count']);continue
            seed=op.seed(133415,19,a)
            f=lab.start(seed);pair=tuple(e['hp']for e in f['board']['enemies'])
            policy=index(a,pair)
            trace=[f];queries=[]
            while 'board'in f:
                s=public(f['board'])
                assert s in policy,(a,s,f['board']['powers'])
                word=policy[s];seq=steps(word)
                if not seq or seq[-1][0]not in 'PR':seq=seq+['E']
                queries.append([len(trace)-1,s,word])
                for k in seq:
                    f,=lab(actions=[f['menu'].index(k)])
                    trace.append(f)
                    if 'board'not in f:break
                assert len(trace)<150
            counters=Counter();root,total,history=op.replay(seed,trace,counters)
            assert [u[0]for u in history]==[x[0]for x in queries]
            assert trace==lab(init=True,seed=seed,actions=[y['index']for y in trace[1:]])
            log(path,dict(seed=seed,a=a,frames=trace,queries=queries,count=counters,paid=total))
            totals.update(counters);tick('entity')
            print(a,len(queries),total,flush=True)
    log(D/'PHYSICAL.json',dict(actor='stored public policy',count=totals,decks=list(DECKS),host=digest(op.native())))
    print(totals)
if __name__=='__main__':run()
