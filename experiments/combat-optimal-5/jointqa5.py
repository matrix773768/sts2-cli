from hornqa5 import *
BATCH15=[28834]
def spores_test(n):
    seeds=iter(itertools.islice(masters('development'),1700,5000))
    for t in range(n):
        yield 'real.28834',prefix(28834)
        yield 'Clarity',dict(seed=seed(next(seeds),0,0),init=True,control=dict(enc=IDS[[7,0,4,19][t%4]],add=[['ShrugItOff',t%2],['DaggerThrow',t%2]],potions=['Clarity']))
def consume(name,n,g,s,v,i,a,rng):
    if g.x[26]==16 and 82 in v and n%4:return 82
    return a
if __name__=='__main__':exercise(sys.argv[1],sys.argv[2],itertools.chain(spores_test(int(sys.argv[3])),bounty(11),regression(6)),consume)
