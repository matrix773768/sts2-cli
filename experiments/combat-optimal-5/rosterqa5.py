from gearqa5 import *
BATCH4=[6570,14170,10065,12153,10057]
def more(n):
    seeds=iter(itertools.islice(masters('development'),3100,5000))
    for t in range(n):
        for k in BATCH4:yield f'real.{k}',prefix(k)
        for enc in ['HAUNTED_SHIP_NORMAL','FUZZY_WURM_CRAWLER_WEAK','NIBBITS_NORMAL']:
            for k in ['Taunt','Cleanse']:
                args=dict(enc=enc,add=[[k,t%2],['ShrugItOff',t%2]])
                yield k,dict(seed=seed(next(seeds),0,0),init=True,control=args)
        # Slug openings other than [GLOMP, GOOP] have a different initial phase.
        yield 'real.23297',prefix(23297)
if __name__=='__main__':exercise(sys.argv[1],sys.argv[2],itertools.chain(cases(6),extras(7),more(int(sys.argv[3]))))
