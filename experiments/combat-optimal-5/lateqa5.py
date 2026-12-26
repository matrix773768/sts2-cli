from inkqa5 import *
# 20305 starts at half HP with the passive already active. No in-combat
# healing, status crossing or revived path is supported in this batch.
BATCH18=[20305,32578,260]
def charged(n):
    seeds=iter(itertools.islice(masters('development'),2200,5400))
    for t in range(n):
        for i in BATCH18:yield 'real.'+str(i),prefix(i)
        for enc in [IDS[0],IDS[4],IDS[7]]:
            yield 'CrimsonMantle',dict(seed=seed(next(seeds),0,0),init=True,control=dict(enc=enc,add=[['CrimsonMantle',t%2],['Spite',t%2]],relics=['BeltBuckle','SparklingRouge'],potions=['ShipInABottle']))
            yield 'PoorSleep',dict(seed=seed(next(seeds),0,0),init=True,control=dict(enc=enc,add=[['PoorSleep',0],['Peck',t%2]],potions=['DropletOfPrecognition','RadiantTincture']))
def regression20():
    return itertools.chain(inklets(10),fog(10),spores_test(15),bounty(10),regression(5))
if __name__=='__main__':exercise(sys.argv[1],sys.argv[2],itertools.chain(charged(int(sys.argv[3])),regression20()))
