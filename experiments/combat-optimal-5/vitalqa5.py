from sculptqa5 import *
BATCH21=[11466,23442]
def ruby(n):
    seeds=iter(itertools.islice(masters('development'),1230,7840))
    for t in range(n):
        for k in BATCH21:yield f'real.{k}',prefix(k)
        for extra in [dict(relics=['RedSkull']),dict(potions=['FairyInABottle']),{}]:
            for cards in [['Whirlwind','ViciousCard'],['TwinStrike','ShrugItOff','Bash'],['Whirlwind','Whirlwind']]:
                yield cards[0],dict(seed=seed(next(seeds),0,0),init=True,control=dict(enc=IDS[5],add=[[nm,t%2]for nm in cards],**extra))
def ruby_choice(name,n,g,s,v,k,a,rng):
    if n%8==0 and 0 in v:return 0
    if n%4==2:
        for tag in [65,2,64]:
            for j in v:
                if j and j<=64 and g.data[(j-1)//4][0]==tag:return j
    if a==83 and n%3:return 0
    return a
if __name__=='__main__':exercise(sys.argv[1],sys.argv[2],itertools.chain(ruby(int(sys.argv[3])),clay(3),echoes(4),regression20()),ruby_choice)
