from beltqa5 import *
BATCH12=[27978]
def retained(n):
    seeds=iter(itertools.islice(masters('development'),3300,5400))
    for t in range(n):
        yield 'real.27978',prefix(27978)
        for i in [0,4,7]:
            for cards in [['Equilibrium','Unrelenting','InfernoCard'],['Unrelenting','Anger','PerfectedStrike']]:
                yield cards[0],dict(seed=seed(next(seeds),0,0),init=True,control=dict(enc=IDS[i],add=[[card,t%2]for card in cards],relics=['Vambrace']))
def choose(name,n,g,s,v,i,a,rng):
    if name=='real.27978' and n%2:
        want=[k for k in v if 1<=k<=64 and g.data[(k-1)//4][0]==29]
        if want:return rng.choice(want)
    return a
if __name__=='__main__':exercise(sys.argv[1],sys.argv[2],itertools.chain(retained(int(sys.argv[3])),belt(10),skirmish(8),cooled(8),spawned(8),multiple(8),randoms(8),powers(8),triggers(8),cases(6),extras(6),more(6)),choose)
