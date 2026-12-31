"""Regenerate native public timelines after the frozen assignment and menu check."""
from scope_read import *
import budgetreader as br
def trace(f,v,j,k,m,at,turns=5):
    out=[]
    for idx,act in enumerate(v['tape']):
        if idx<at:continue
        p=f[idx];b=p['board'];turn=b['turn']
        if turn>turns:break
        mob=b['enemies']
        pic='|'.join(str((e['kind'],e['hp'],e['block'],e['intent'],e['attack']))for e in mob if e['hp']>0)
        label=br.caption(p,act)
        out.append(dict(j=j,k=k,cand=m,at=idx,t=turn,start=int(bool([t for t in v['log']if t[0]==idx])),
            card=label,life=b['hp'],energy=b['energy'],guard=b['block'],foes=pic,powers=str(b['powers']),end=v['settled']))
    return out
def run(j,arms,span,turns,write=False):
    label='early';spec=data('recheck/'+label+'.gz')
    g=spec['cases'][j];u=[]
    with closing(port.Paired())as probe:
        for k in range(span):
            r=recv(label,spec,j,k);items=r['runs']
            for i in arms:
                v=items[i]
                f=port.frames(g['r'],r['ticket'],v['tape'],probe,g['at'])
                x=port.evidence(f,v['tape'])
                assert all(v[k]==x[k]for k in x)
                y=trace(f,v,j,k,i,g['at'],turns)
                if not k:
                    print(j,i,v['settled'])
                    for t,a in itertools.groupby(y,key=lambda r:r['t']):
                        a=list(a);w=a[0];print(t,w['life'],w['foes'],','.join(('~'if r['start']else'')+r['card']for r in a))
                u.extend(y)
    if write:save(W/f'steps-{j}.csv',u)
if __name__=='__main__':run(int(sys.argv[1]),list(map(int,sys.argv[2].split(','))),int(sys.argv[3]),int(sys.argv[4]),len(sys.argv)>5)
