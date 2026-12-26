from pactqa5 import *
def combis():
    for k in range(79,93):yield [KINDS[k]]
    for k in [80,84,85,82,83,81]:yield [KINDS[k],'FeelNoPainCard','Impervious','AshenStrike']
    for title in ['RuptureCard','DemonFormCard','Pyre','CrueltyCard','StoneArmor','Fasten']:
        yield [title,'Breakthrough','Hemokinesis','Uppercut']
    yield ['Brand','Offering','BattleTrance','Headbutt']
    yield ['RuptureCard','Brand','Offering','BloodWall']
    yield ['Dominate','ShrugItOff','Anger']
    yield ['TrueGrit','ForgottenRitual','BurningPact']
def reactive(n):
    seq=iter(itertools.islice(masters('development'),580,17400))
    for j in range(n):
        for enc in [IDS[0],IDS[4],IDS[7],'FUZZY_WURM_CRAWLER_WEAK']:
            for cards in combis():
                yield cards[0],dict(seed=seed(next(seq),0,0),init=True,control=dict(enc=enc,add=[[k,j%2]for k in cards]))
def bias(name,n,g,s,v,k,a,rng):
    if n%3:
        for act in v:
            if 0<act<=64 and g.data[(act-1)//4][0]in [78,87,88,89,90,91,92]:return act
    if n%4:
        for act in v:
            if 0<act<=64 and g.data[(act-1)//4][0]in [79,80,81,82,83,84,85,86]:return act
    return a
if __name__=='__main__':exercise(sys.argv[1],sys.argv[2],itertools.chain(reactive(int(sys.argv[3])),pact_inputs(5),sparse(3),regA(1)),bias)
