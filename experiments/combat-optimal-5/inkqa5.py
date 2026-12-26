from fogqa5 import *
BATCH17=[6978]
def inklets(n):
    seeds=iter(itertools.islice(masters('development'),1550,5300))
    for t in range(n):
        yield 'real.6978',prefix(6978)
        for enc in [IDS[3],IDS[[0,4,7,19][t%4]]]:
            for add in [['ExpectAFight','Bludgeon','PommelStrike'],['StampedeCard','PommelStrike','Breakthrough'],['ExpectAFight','StampedeCard','Rampage','Cleanse']]:
                yield add[0],dict(seed=seed(next(seeds),0,0),init=True,control=dict(enc=enc,add=[[nm,t%2]for nm in add],relics=['Gorget','HornCleat','Vajra']))
def mark(name,n,g,s,v,k,a,rng):
    if g.count[51]and n%3:
        for j in v:
            if j and j<=64 and g.data[(j-1)//4][0]==51:return j
    return post(name,n,g,s,v,k,a,rng)
if __name__=='__main__':exercise(sys.argv[1],sys.argv[2],itertools.chain(inklets(int(sys.argv[3])),fog(12),spores_test(20),bounty(12),regression(6)),mark)
