from phaseqa5 import *
BATCH14=[22362,11234]
def bounty(n):
    seeds=iter(itertools.islice(masters('development'),3600,7000))
    for t in range(n):
        for k in BATCH14:yield f'real.{k}',prefix(k)
        for enc in [IDS[7],IDS[8],'SLIMES_WEAK']:
            for group in [['StampedeCard','IronWave','Cinder','Anger'],['PerfectedStrike','AshenStrike','Cinder','TwinStrike']]:
                yield 'Cinder',dict(seed=seed(next(seeds),0,0),init=True,control=dict(enc=enc,add=[[nm,t%2]for nm in group],relics=['Pendulum','GremlinHorn']))
        yield 'Unrelenting',dict(seed=seed(next(seeds),0,0),init=True,control=dict(enc=IDS[7],add=[['Unrelenting',1],['ShrugItOff',0]],relics=['HappyFlower']))
def regression(n=5):
    return itertools.chain(phase(n),retained(n),belt(n),skirmish(n),cooled(n),spawned(n),multiple(n),randoms(n),powers(n),triggers(n),cases(n),extras(n),more(n))
if __name__=='__main__':exercise(sys.argv[1],sys.argv[2],itertools.chain(bounty(int(sys.argv[3])),regression(7)),post)
