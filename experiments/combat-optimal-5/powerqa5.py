from triggerqa5 import *
BATCH6=[962,28074,27449]
def powers(n):
    seeds=iter(itertools.islice(masters('development'),3400,5300))
    for t in range(n):
        for k in BATCH6:yield f'real.{k}',prefix(k)
        for enc in [IDS[0],IDS[7],'NIBBITS_WEAK']:
            for nm,kwargs in [('InfernoCard',dict(add=[['InfernoCard',t%2],['ShrugItOff',0]],potions=['SpeedPotion'])),('Clumsy',dict(add=[['Clumsy',0]],relics=['Orichalcum'])),('SwiftPotion',dict(add=[['Anger',0],['TwinStrike',0]],potions=['BlockPotion','SwiftPotion']))]:
                yield nm,dict(seed=seed(next(seeds),0,0),init=True,control=dict(enc=enc,**kwargs))
if __name__=='__main__':exercise(sys.argv[1],sys.argv[2],itertools.chain(powers(int(sys.argv[3])),triggers(12),cases(6),extras(6),more(6)))
