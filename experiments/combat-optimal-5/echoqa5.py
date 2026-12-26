from lateqa5 import *
BATCH19=[23289]
def echoes(n):
    seeds=iter(itertools.islice(masters('development'),2100,5300))
    for t in range(n):
        yield 'real.23289',prefix(23289)
        for enc in [IDS[12],IDS[4],IDS[7]]:
            for nm in ['FightMe','Cinder','Uppercut']:
                yield nm,dict(seed=seed(next(seeds),0,0),init=True,control=dict(enc=enc,add=[[nm,t%2],['TwinStrike',t%2]],potions=['Duplicator','DexterityPotion']))
def echo(name,n,g,s,v,k,a,rng):
    if g.x[26]==22:
        choice=[j for j in v if 1<=j<=64 and g.data[(j-1)//4][0]in (2,16,24,42,55,56)]
        if n%4 and choice and s[3+26]in (21,22)and 82 in v:return 82
        if choice and s[3+110]:return rng.choice(choice)
    return a
if __name__=='__main__':exercise(sys.argv[1],sys.argv[2],itertools.chain(echoes(int(sys.argv[3])),charged(12),regression20()),echo)
