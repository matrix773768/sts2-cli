"""Rerun the F4 exact evaluator on the two commitments. No old result is used by the new policy."""
from lab_f6 import *
import audit_math as math4
def windows():
    pool=get(R.parent/'combat-frontier-4/solutions.gz')
    rows=[];sign=defaultdict(dict)
    for r in pool:
        if r['word']not in ('BH~B','HSS~'):continue
        seq,pin=r['word'].split('~')
        hit,block,v=math4.play(seq,0)
        deck='S'*r['s']+'D'*r['d']+'K'*r['k']
        exact=math4.truth(deck,r['hp']-hit,r['x'],r['y'],v,pin)+max(0,8-block)
        assert abs(r['real']-float(exact))<1e-8
        sign[r['j']][seq]=(exact,hit,block,v,pin,r)
    pairs=defaultdict(list)
    for i,parts in sorted(sign.items()):
        a,b=parts['BH'],parts['HSS']
        assert a[1:3]==b[1:3]and a[4]!=b[4]
        t=a[-1];k=tuple(t[n]for n in ['s','d','k','opening','hp'])
        pairs[k].append((i,t['x'],t['y'],b[0]-a[0]))
        rows.append(dict(j=i,hand=t['opening'],s=t['s'],d=t['d'],k=t['k'],hp=t['hp'],x=t['x'],y=t['y'],
            hit=a[1],block=a[2],pin=str(a[0]),plain=str(b[0]),gain=float(b[0]-a[0])))
    assert len(rows)==288
    flips=[(i,j)for group in pairs.values()for i,x,y,g in group for j,z,w,h in group if (x,y)==(w,z)and g>0>h]
    print('pairs',len(rows),'reversals',len(flips),flips[:4])
    table('WINDOWS',rows)
    record(W/'windows.json',dict(swaps=flips,input=digest(R.parent/'combat-frontier-4/solutions.gz'),source=digest(Path(math4.__file__))))
if __name__=='__main__':windows()
