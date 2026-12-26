from jointqa5 import *
BATCH16=[932]
def fog(n):
    seeds=iter(itertools.islice(masters('development'),1700,6200))
    for t in range(n):
        yield 'real.932',prefix(932)
        for enc in ['FOGMOG_NORMAL',IDS[[0,7,4,19][t%4]]]:
            for add in [['Spite','InfernoCard','IronWave'],['Spite','Headbutt','Hemokinesis'],['Spite','Bloodletting','Inflame']]:
                yield 'Spite',dict(seed=seed(next(seeds),0,0),init=True,control=dict(enc=enc,add=[[nm,t%2]for nm in add],relics=['Permafrost']))
if __name__=='__main__':exercise(sys.argv[1],sys.argv[2],itertools.chain(fog(int(sys.argv[3])),spores_test(25),bounty(10),regression(6)))
