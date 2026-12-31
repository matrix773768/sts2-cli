"""Independent rational backward recursion. No imports from the planner."""
from itertools import combinations,permutations
from functools import lru_cache as memo
from fractions import Fraction as Fr
from collections import Counter,defaultdict
import gzip,json,csv,statistics as st
from pathlib import Path
R=Path(__file__).resolve().parents[2]
D=R/'docs/combat-frontier-4';W=R.parent/'combat-frontier-4'
@memo(None)
def moves(hand):
    out=set()
    for n in range(4):
        for seq in set(permutations(hand,n)):
            if sum(2 if x in 'BK'else 1 for x in seq)<=3:out.add(''.join(seq))
    return sorted(out)
@memo(None)
def play(seq,deb):
    hit=block=0
    for card in seq:
        hit+=dict(B=8,S=6,H=9,D=0,K=0)[card]*(3 if deb else 2)//2
        block+=dict(D=5,K=30).get(card,0)
        if card=='B':deb+=2
    return hit,block,max(0,deb-1)
def opening(hand):
    result=set()
    for seq in moves(hand):
        options=seq[:seq.index('H')]if 'H'in seq else ''
        for target in options or '-':
            result.add((*play(seq,0),'SDKB'.find(target)))
    return result
@memo(None)
def deal(deck,n):
    states=Counter()
    for ids in combinations(range(len(deck)),n):
        selected=''.join(deck[i]for i in ids)
        rest=''.join(t for i,t in enumerate(deck)if i not in ids)
        states[selected,rest]+=1
    return [(u,v,Fr(k,states.total()))for (u,v),k in states.items()]
@memo(None)
def last(deck,hp,vuln,pressure):
    if hp<=0:return Fr(0)
    bill=Fr(0)
    for hand,_,p in deal(deck,5):
        cost=pressure
        for word in moves(hand):
            hit,guard,_=play(word,vuln)
            cost=min(cost,max(0,pressure-guard)if hp>hit else 0)
        bill+=p*cost
    return bill
@memo(None)
def truth(deck,hp,x,y,v,pin):
    total=Fr(0)
    for cards,rest,p in deal(deck,4 if pin else 5):
        opts=[]
        for word in moves(cards+pin):
            hit,guard,after=play(word,v)
            paid=max(0,x-guard)if hp>hit else 0
            opts.append(paid+last(rest,hp-hit,after,y))
        total+=p*min(opts)
    return total
def evaluate():
    a=json.loads(gzip.decompress((W/'solutions.gz').read_bytes()))
    cases=defaultdict(list)
    for t in a:cases[t['j']].append(t)
    assert len(cases)==288
    report=[];total=0
    for j,group in cases.items():
        assert opening(group[0]['opening'])=={tuple(t[k]for k in ['hit','guard','v','pin'])for t in group}
        for t in group:
            deck='S'*t['s']+'D'*t['d']+'K'*t['k']
            seq,pin=t['word'].split('~')
            assert play(seq,0)==(t['hit'],t['guard'],t['v'])
            assert ('SDKB'.find(pin)if pin else -1)==t['pin']
            exact=truth(deck,t['hp']-t['hit'],t['x'],t['y'],t['v'],pin)+max(0,8-t['guard'])
            assert max(abs(t[k]-exact)for k in ['full','real','cold'])<1e-8,(j,t,exact)
            t['exact']=exact;total+=1
        best=min(t['exact']for t in group)
        row={k:group[0][k]for k in ['j','part','s','d','k','opening','hp','x','y']}
        row.update(exact=str(best),winner=next(t['word']for t in group if t['exact']==best))
        pair=[next(t for t in group if t['word']==w)for w in ('BH~B','HSS~')]
        top,plain=pair
        row.update(pin=str(top['exact']),ordinary=str(plain['exact']),gain=float(plain['exact']-top['exact']),
                   omit=float(min(t['exact']for t in pair)-best),fail=top['fail'],stock=top['stock'])
        for label,g in [('pair',pair),('root',group)]:
            for key in ['rough','fade','full','cold']:
                m=min(g,key=lambda t:round(t[key],9))
                cash=m['exact']if key in ('full','cold')else m[key+'_real']
                sub=min(t['exact']for t in g)
                row.update({label+'_'+key:m['word'],label+'_'+key+'_sorting':float(m['exact']-sub),
                            label+'_'+key+'_later':float(cash-m['exact']),label+'_'+key+'_regret':float(cash-best)})
                assert cash+1e-8>=float(m['exact'])
        report.append(row)
    with (D/'WINDOWS.csv').open('x',encoding='utf-8',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(report[0]));w.writeheader();w.writerows(report)
    print('verified',len(report),total,len(deal('SSSSDDDDDDK',4)))
    for part in ('setup','transfer'):
        g=[x for x in report if x['part']==part]
        print(part,len(g),{k:round(st.mean(t[k]for t in g),6)for k in g[0]if k.endswith(('regret','sorting'))or k=='omit'})
if __name__=='__main__':evaluate()
