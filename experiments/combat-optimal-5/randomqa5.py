from powerqa5 import *
BATCH7=[32345,32337,18002,593]
def randoms(n):
    seeds=iter(itertools.islice(masters('development'),2900,5300))
    for t in range(n):
        for k in BATCH7:yield f'real.{k}',prefix(k)
        for enc in [IDS[0],IDS[4],'NIBBITS_WEAK']:
            for cards in [['Havoc','Bully','Peck','PommelStrike','Stomp'],['Peck','Bully','Tremble']]:
                yield cards[0],dict(seed=seed(next(seeds),0,0),init=True,control=dict(enc=enc,add=[[card,t%2]for card in cards]))
        for enc in [IDS[7],'SLIMES_WEAK']:
            for cards in [['Cinder','Tremble','Inflame'],['SwordBoomerang','Cinder','Bash','Peck']]:
                yield cards[0],dict(seed=seed(next(seeds),0,0),init=True,control=dict(enc=enc,add=[[card,t%2]for card in cards]))
if __name__=='__main__':exercise(sys.argv[1],sys.argv[2],itertools.chain(randoms(int(sys.argv[3])),powers(10),triggers(10),cases(6),extras(6),more(6)))
