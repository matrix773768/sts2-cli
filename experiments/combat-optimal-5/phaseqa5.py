from retainqa5 import *
BATCH13=[22354]
def phase(n):
    seeds=iter(itertools.islice(masters('development'),3200,5400))
    for t in range(n):
        yield 'real.22354',prefix(22354)
        for enc in [IDS[0],IDS[4],IDS[7],'NIBBITS_WEAK']:
            for group in [['StampedeCard','IronWave','Anger'],['StampedeCard','AshenStrike','Cinder','TwinStrike']]:
                yield 'StampedeCard',dict(seed=seed(next(seeds),0,0),init=True,control=dict(enc=enc,add=[[nm,t%2]for nm in group],relics=['Pendulum']))
def post(name,n,g,s,v,i,a,rng):
    if g.count[49]:
        for x in v:
            if x and x<=64 and g.data[(x-1)//4][0]==49:return x
        if s[79]and 0 in v and rng.random()<.35:return 0
    return a
if __name__=='__main__':exercise(sys.argv[1],sys.argv[2],itertools.chain(phase(int(sys.argv[3])),retained(10),belt(10),skirmish(8),cooled(8),spawned(8),multiple(8),randoms(8),powers(8),triggers(8),cases(6),extras(6),more(6)),post)
