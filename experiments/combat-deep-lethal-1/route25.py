"""Audit exact action sequences separately from roots with alternative optima."""
from digest25 import *
from itertools import permutations
def six(name):
    # Direct permutation enumeration independent of the native factorial decoder.
    p=D/'backsix/policy'/name;v=read(p);root=v['visible']['board']
    bag=[sig(x)for x,n in root['bag']for _ in range(n)]
    assert len(bag)==6 and root['top']==[]
    expected=Counter(permutations(bag,5))
    draws=Counter();wins=Counter();acts=Counter()
    for (plan,hp),t in zip(v['expect'],v['trace'],strict=True):
        j=next(i for i,a in enumerate(t['rows'])if a[1]=='EndTurn')+1
        acts[tuple(plan[:j])]+=1
        board=t['rows'][j][2]if len(t['rows'])>j else t['board']
        assert board['round']==root['round']+1
        hand=tuple(sig(c)for c in board['hand'])
        draws[hand]+=1
        wins[bool(hp)]+=1
        if name.startswith('69-'):
            assert bool(hp)==any(x['kind']=='PerfectedStrike'for x in board['hand'])
        else:assert hp==87
    assert expected==draws and sum(draws.values())==720 and len(acts)==1
    return dict(hand_classes=len(draws),multiplicity=sorted(set(draws.values())),first=list(next(iter(acts))),wins=wins[True],lost=wins[False])
def audit():
    grouped=defaultdict(Counter);detail=[]
    for stage,tag in groups():
        for v in read(D/tag/'results.gz'):
            if v['ref'][0]==0:continue
            name=v['name'];z=read(D/tag/'policy'/name)
            n=grouped[v['level']];n['active']+=1
            stems=set()
            for t in z['trace']:
                seq=[]
                for idx,label,board in t['rows']:
                    seq.append(idx)
                    if label=='EndTurn':break
                stems.add(tuple(seq))
            if len(stems)!=1:n['divergent']+=1;continue
            line,=stems
            original=next(r['source']for r in read(D/stage/'baseline.gz')if r['case']['path']==name)
            b=read(D/original/'trees'/name)
            row=dict(name=name,line=line)
            for arm in ('P','W'):
                options=b[arm]['options']
                cand=[o for o in options if tuple(o['actions'])==line]
                assert len(cand)<=1 or len({sig(o['end'])for o in cand})==1
                n[arm+'_same']+=int(bool(cand))
                n[arm+'_new_profit']+=int(not cand and sum(v['actual'])>sum(v[arm]['end']))
                n[arm+'_new_deadline']+=int(not cand and sum(i>0 for i in v['hits'])>v[arm]['p'])
                row[arm]=bool(cand)
            n['both_outside']+=not row['P']and not row['W']
            detail.append(row)
    return dict(sequence=grouped,draws={name:six(name)for name in ('69-0-6.gz','129-0-6.gz')},cases=detail)
if __name__=='__main__':
    a=audit();print(a['draws'],dict(a['sequence']))
    record(Path(sys.argv[1])/'ROUTES.json',a)
