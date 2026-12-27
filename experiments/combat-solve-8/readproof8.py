"""Proof replay. No solver call. Crosses the auditor menu and the independent
physical-subset iterator in the rule library with exact rational arithmetic."""
from wire8 import *
from fractions import Fraction as F
from types import SimpleNamespace
def ended(s):
    assert s[124]==0
    return not (any(s[i+3]for i in (0,1,2,57,233,135,86))or s[55]in (44,75))
def graph(rows):
    table={}
    for steps,turns,a,l,h,*rest in rows:
        hand,bag,discard,pairs=rest
        x=[0]*KEYS
        for j,r in pairs:
            assert not x[j] and 0<r<=255;x[j]=r
        k=(steps,turns,(int(hand),int(bag),int(discard),*x))
        assert k not in table and l<=h
        table[k]=(a,l,h)
    return table
def measure(u,stop,meta,rows):
    g=SimpleNamespace(code=stop['code']);unit=meta['unit'];pi=graph(rows)
    seen={};points=Counter();moves=Counter()
    def visit(steps,turns,s):
        if ended(s):return F(),0
        assert steps>0 and turns>=0
        key=(steps,turns,s)
        if key in seen:return seen[key]
        a,l,h=pi[key]
        assert a in u.menu(g,s)
        c,draw,end,d,opts=u.step(g,s,a)
        points['outcomes']+=len(opts);points['stochastic']+=len(opts)>1
        moves[a]+=1
        total=F(c);width=0
        for w,y in opts:
            assert w>0
            val,worst=visit(steps-1,turns-end,y)
            total+=val*w/d;width=max(width,worst)
        assert l<=total*unit<=h,(l,str(total*unit),h)
        seen[key]=(total,c+width)
        return seen[key]
    s=tuple(map(int,stop['state']))
    value,worst=visit(*meta['config'][:2],s)
    assert len(seen)==len(pi)and meta['lower']<=value*unit<=meta['upper']
    assert meta['first']==pi[(*meta['config'][:2],s)][0]
    return dict(idx=meta['idx'],nodes=len(seen),ev=str(value),maximum=worst,distinct=len(moves),actions=sorted(moves),**points)
def run(name):
    preflight()
    ref=read(Z/f'proof/{name}.gz');points=read(Z/f"stops/{ref['source']}.gz")['stops']
    meta={v['idx']:v for v in ref['rows']if v['upper']is not None}
    rows={}
    with worker8(ref['tag'])as u:
        for i,pi in ref['witness']:
            assert str(i)not in rows
            try:rows[str(i)]=measure(u,points[i],meta[i],pi)
            except Exception:
                print('failure',i,meta[i]['rank']);raise
            if len(rows)%60==0:print(i,len(rows),timestamp(),flush=True)
    assert len(rows)==len(meta)
    print(len(rows),sum(v['nodes']for v in rows.values()),sum(v.get('stochastic',0)for v in rows.values()),sum(v['outcomes']for v in rows.values()))
    save(f'proof/checked-{name}.gz',rows)
if __name__=='__main__':run(*sys.argv[1:])
