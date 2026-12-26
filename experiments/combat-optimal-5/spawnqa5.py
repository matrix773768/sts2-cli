from multiqa5 import *
BATCH9=[5938]
def spawned(n):
    seeds=iter(itertools.islice(masters('development'),2600,5200))
    for t in range(n):
        yield 'real.5938',prefix(5938)
        for nm in ['Breakthrough','Dismantle','Bludgeon','Headbutt','PommelStrike']:
            yield nm,dict(seed=seed(next(seeds),0,0),init=True,control=dict(enc=IDS[15],add=[[nm,t%2],['TwinStrike',1],['Anger',1]],relics=['OrnamentalFan']))
if __name__=='__main__':exercise(sys.argv[1],sys.argv[2],itertools.chain(spawned(int(sys.argv[3])),multiple(10),randoms(9),powers(8),triggers(10),cases(6),extras(6),more(6)))
