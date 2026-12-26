from randomqa5 import *
BATCH8=[23434,28066]
def multiple(n):
    seeds=iter(itertools.islice(masters('development'),3000,5400))
    for t in range(n):
        for k in BATCH8:yield f'real.{k}',prefix(k)
        for enc in [IDS[8],IDS[7],'NIBBITS_WEAK']:
            for nm,kwargs in [('SoldiersStew',dict(add=[['TwinStrike',t%2],['Thunderclap',0],['PerfectedStrike',0]],potions=['SoldiersStew'])),('SwordBoomerang',dict(add=[['SwordBoomerang',t%2]],potions=['FirePotion'])),('CureAll',dict(add=[['Bash',t%2],['Headbutt',0]],potions=['CureAll']))]:
                yield nm,dict(seed=seed(next(seeds),0,0),init=True,control=dict(enc=enc,**kwargs))
if __name__=='__main__':exercise(sys.argv[1],sys.argv[2],itertools.chain(multiple(int(sys.argv[3])),randoms(9),powers(8),triggers(10),cases(6),extras(6),more(6)))
