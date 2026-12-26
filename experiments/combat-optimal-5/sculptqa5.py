from echoqa5 import *
BATCH20=[24306]
def clay(n):
    seeds=iter(itertools.islice(masters('development'),1770,5100))
    for t in range(n):
        yield 'real.24306',prefix(24306)
        for enc in [IDS[16],IDS[7],IDS[0]]:
            for cards in [['SculptingStrike','Anger','PommelStrike'],['EpicRetrieval','DingyDagger','Clash'],['SculptingStrike','Clash','Anger']]:
                yield cards[0],dict(seed=seed(next(seeds),0,0),init=True,control=dict(enc=enc,add=[[nm,t%2]for nm in cards],relics=['MiniatureCannon','JossPaper']))
def select(name,n,g,s,v,k,a,rng):
    if n%5:
        for j in v:
            if j and j<=64 and g.data[(j-1)//4][0]==60:return j
            if j in range(65,81)and g.data[j-65][0]==14:return j
    return a
if __name__=='__main__':exercise(sys.argv[1],sys.argv[2],itertools.chain(clay(int(sys.argv[3])),echoes(10),charged(8),regression20()),select)
