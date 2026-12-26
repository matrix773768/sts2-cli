from rosterqa5 import *
BATCH5=[12137,12145,5954,15498,5946]
def triggers(n):
    seeds=iter(itertools.islice(masters('development'),3600,5200))
    for t in range(n):
        for k in BATCH5:yield f'real.{k}',prefix(k)
        for enc in ['LIVING_FOG_NORMAL','OVERGROWTH_CRAWLERS',IDS[19]]:
            args=dict(enc=enc,add=[['Headbutt',t%2],['PommelStrike',t%2],['Breakthrough',t%2]],relics=['OrnamentalFan'])
            if enc=='OVERGROWTH_CRAWLERS':args['potions']=['BlockPotion','ExplosiveAmpoule']
            yield enc,dict(seed=seed(next(seeds),0,0),init=True,control=args)
if __name__=='__main__':exercise(sys.argv[1],sys.argv[2],itertools.chain(triggers(int(sys.argv[3])),cases(5),extras(6),more(6)))
