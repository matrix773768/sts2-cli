from eliteqa5 import *
BATCH11=[28850,28842]
def belt(n):
    seeds=iter(itertools.islice(masters('development'),3000,5300))
    for t in range(n):
        for k in BATCH11:yield f'real.{k}',prefix(k)
        for enc in [IDS[11],IDS[7],IDS[0],'NIBBITS_WEAK']:
            for kind,add in [('NullCard',[['NullCard',t%2],['NullCard',0]]),('DaggerThrow',[['DaggerThrow',t%2],['RageCard',0],['Cinder',0]])]:
                yield kind,dict(seed=seed(next(seeds),0,0),init=True,control=dict(enc=enc,add=add,relics=['RippleBasin']))
if __name__=='__main__':exercise(sys.argv[1],sys.argv[2],itertools.chain(belt(int(sys.argv[3])),skirmish(10),cooled(9),spawned(9),multiple(10),randoms(9),powers(8),triggers(9),cases(6),extras(6),more(6)))
