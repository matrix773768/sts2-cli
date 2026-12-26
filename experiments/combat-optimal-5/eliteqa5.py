from coolqa5 import *
ELITES=['BYGONE_EFFIGY_ELITE','BYRDONIS_ELITE','SKULKING_COLONY_ELITE','TERROR_EEL_ELITE']
def skirmish(n):
    seeds=iter(itertools.islice(masters('development'),3500,5400))
    for t in range(n):
        for i,e in enumerate(ELITES):
            for add in [[],[['Peck',t%2],['PommelStrike',t%2],['TwinStrike',t%2]], [['PerfectedStrike',t%2],['TwinStrike',1],['SetupStrikeCard',t%2],['Uppercut',0]]]:
                v=dict(enc=e,elite=True,add=add)
                if len(add)==4:v.update(relics=['StrikeDummy'],potions=['FirePotion'])
                yield e,dict(seed=seed(next(seeds),0,0),init=True,control=v)
if __name__=='__main__':exercise(sys.argv[1],sys.argv[2],itertools.chain(skirmish(int(sys.argv[3])),cooled(8),spawned(9),multiple(9),randoms(9),powers(8),triggers(9),cases(6),extras(6),more(6)))
