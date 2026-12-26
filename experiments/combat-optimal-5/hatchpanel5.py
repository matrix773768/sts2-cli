"""Stress the exact phase transition separately from the predeal proof."""
from hatchqa5 import *
from panel5 import register,distribute
def panel():
    for q in [0,1]:
        rows=[('D0',dict(add=[],elite=True))]
        for u in [0,1]:
            for c in ['Whirlwind','IronWave','Bludgeon','TwinStrike','Inflame','ShrugItOff','PommelStrike','Thunderclap']:
                rows.append((c+'+'*u,dict(add=[[c,u]],elite=True)))
        for nm,cards in [('Wave',['ShrugItOff','IronWave']),('Power',['Whirlwind','Inflame']),('Rush',['Whirlwind','Bludgeon'])]:
            rows.append((nm,dict(add=[[c,1]for c in cards],elite=True)))
        yield PHROG+str(q),PHROG,rows
def permutations(tag):
    """Audit all supported initial PHROG kills including multi-attack continuations."""
    from collections import defaultdict
    m=Machine(read(J/f'diff/{tag}.json')['backend'])
    p=Probe('g3');hits=Counter();full=set()
    for path in sorted((J/f'diff/{tag}').glob('*.gz')):
        obj=read(path)
        if obj['inp'].get('control',{}).get('enc')!=PHROG:continue
        tape=obj['result'];states=tape['states']
        for i,st in enumerate(states):
            if int(st['state'][15])>=2:break
            if i+1<len(states) and int(states[i+1]['state'][15])<2:continue
            frames=p(**obj['inp'],actions=tape['tape'][:i+1])
            if 'board'not in frames[-1]and tape['dead']:break
            g=Game(frames[0]);s=tuple(map(int,st['state']));act=st['action']
            kind,u,_,dmg,_,_=g.data[(act-1)//4]
            cost,draw,turn,d,opts=m.step(g,s,act)
            assert d%120==0 and all(x[15]==2 for _,x in opts)
            removed=0
            if kind==64:
                raw=dmg+s[20];per=raw*(3 if s[9]else 2)//2
                remaining=s[21]-(s[3]+per-1)//per
                removed=remaining*raw
                hits[f'continued.{remaining}']+=1
            expected=Counter(tuple(max(0,v-removed)for v in seq)for seq in itertools.permutations(range(18,23),4))
            observed=Counter()
            for w,x in opts:
                hp=x[3:6]+(x[60],)
                observed[hp]+=w
                assert tuple(x[9:12])+(x[62],)==tuple(int(kind==23 and h>0)for h in hp)
            assert observed==Counter({k:v*(d//120)for k,v in expected.items()})
            if 'board'in frames[-1]:
                alive=frames[-1]['board']['enemies'][1:]
                actual=tuple(v['max_hp']for v in alive)
                assert len(actual)==len(set(actual))==4 and 18<=min(actual)<=max(actual)<=22
                full.add(actual)
            hits[st['label']]+=1;hits['total']+=1
            break
    m.close();p.close()
    print(hits,len(full),now(),flush=True)
    store(f'hatch/{tag}.json',dict(hits=hits,seen=sorted(full),at=now()))
if __name__=='__main__':
    if sys.argv[1]=='plan':
        tag=sys.argv[3]
        q=read(J/f'diff/{tag}.json')
        assert not q['bad']
        permutations(tag)
        register(sys.argv[2],q['backend'],panel(),52000000,980000,12)
    else:distribute(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))
