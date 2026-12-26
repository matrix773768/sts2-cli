from spawnqa5 import *
BATCH10=[28738]
def cooled(n):
    seeds=iter(itertools.islice(masters('development'),2900,5300))
    for t in range(n):
        yield 'real.28738',prefix(28738)
        for nm in ['PommelStrike','BattleTrance','MoltenFist','IronWave','ShrugItOff']:
            yield nm,dict(seed=seed(next(seeds),0,0),init=True,control=dict(enc=IDS[10],add=[[nm,t%2],['DefendIronclad',1],['DefendIronclad',1]],relics=['OddlySmoothStone','TuningFork']))
def slow(name,n,g,s,menu,i,a,rng):
    if g.enemy==114 and n%4==0:
        guard=[k for k in menu if k>0 and k<=64 and g.data[(k-1)//4][4]]
        if guard:return rng.choice(guard)
        if 0 in menu:return 0
    return a
if __name__=='__main__':exercise(sys.argv[1],sys.argv[2],itertools.chain(cooled(int(sys.argv[3])),spawned(10),multiple(10),randoms(9),powers(8),triggers(10),cases(6),extras(6),more(6)),slow)
