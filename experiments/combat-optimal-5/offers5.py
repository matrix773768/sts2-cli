"""Catalogue cross-check from separate public development offers."""
from batch5 import *
def pool(kind):
    table=read(J/'build/catalogB/meta.json')['rows']
    if kind=='ColorlessPotion':return sorted(w[2] for w in table if w[0]=='white')
    return sorted(w[2] for w in table if w[:2]==['red',kind[:-6]])
def gather(tag,reps):
    p=Probe('g3')
    seeds=iter(itertools.islice(masters('development'),2400,5400))
    for kind in ['AttackPotion','SkillPotion','ColorlessPotion']:
        idx=pool(kind);freq=Counter();cards={};logs=[]
        for i in range(reps):
            sd=next(seeds)
            inp=dict(seed=seed(sd,0,0),init=True,control=dict(enc=IDS[0],potions=[kind],add=[]))
            f,=p(**inp);[a]=[j for j,r in enumerate(f['detail'])if 'DrinkPotion'in r]
            y,=p(actions=[a]);c=y['board']['choice']
            assert c['kind']=='AddGeneratedFreeToHand' and c['skip']and len(c['options'])==3
            names=[card[0]for card in c['options']]
            assert len(set(names))==3
            freq.update(names)
            j=next((k for k,n in enumerate(names)if n not in cards),i%3)
            assert y['detail'][j]=='CombatResolveChoice { option: Some('+str(j)+') }'
            step,=p(actions=[j]);val=step['board']['hand'][-1]
            assert val['kind']==names[j]
            if names[j]not in cards:cards[names[j]]=val
            logs.append((sd,names,j,sha(raw(step))))
        print(kind,len(freq),len(idx),min(freq.values()),max(freq.values()),'missing',set(idx)-set(freq),'extra',set(freq)-set(idx),flush=True)
        store(f'generated/{tag}/{kind}.gz',dict(cards=cards,freq=freq,expected=idx,log=logs,at=now()))
    p.close()
if __name__=='__main__':gather(sys.argv[1],int(sys.argv[2]))
