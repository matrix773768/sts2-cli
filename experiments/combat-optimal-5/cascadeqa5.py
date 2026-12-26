from forgeqa5 import *
def sample(n):
    seq=iter(itertools.islice(masters('development'),750,22000))
    for i in range(n):
        for enc in [IDS[0],IDS[4],IDS[7],'FUZZY_WURM_CRAWLER_WEAK','SHRINKER_BEETLE_WEAK']:
            for pack in [[],['TwinStrike','IronWave'],['Peck','Tremble','Unrelenting','ShrugItOff']]:
                ctrl=dict(enc=enc,add=[['Cascade',i%2]]+[[c,i%2]for c in pack])
                yield 'Cascade',dict(seed=seed(next(seq),0,0),init=True,control=ctrl)
def choose(name,n,g,s,v,k,a,rng):
    if n%9==0 and k==0:return 0
    if n%3:
        for q in v:
            if q<=64 and q>0 and g.tags[(q-1)//4][0]==99:return q
    return a
if __name__=='__main__':
    v,tag,n=sys.argv[1:4]
    if sys.argv[4]=='raw':exercise(v,tag,itertools.chain(sample(int(n)),trials34(4),regA(1)),choose)
    else:
        rockqa5.new_set=lambda:['Cascade']
        rockqa5.suite(v,tag,int(n))
