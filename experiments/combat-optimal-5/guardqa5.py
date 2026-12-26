from cascadeqa5 import *
BUILD=['BarricadeCard','Unmovable','JuggernautCard']
def block_inputs(n):
    seq=iter(itertools.islice(masters('development'),32820,81000))
    for it in range(n):
        for e in [IDS[0],IDS[4],'FUZZY_WURM_CRAWLER_WEAK',IDS[7]]:
            for c in BUILD:
                if c==BUILD[2]and e==IDS[7]:continue
                for extra in [[],['IronWave','ShrugItOff'],['EvilEye','Impervious'],['BattleTrance','Headbutt','Rampage']]:
                    yield c,dict(seed=seed(next(seq),0,0),init=True,control=dict(enc=e,add=[[k,it%2]for k in [c]+extra]))
def promote(name,n,g,s,v,k,a,rng):
    if n%4:
        for q in v:
            if q<=64 and q>0 and 100<=g.tags[(q-1)//4][0]<=102:return q
    return a
if __name__=='__main__':
    ver,tag,n=sys.argv[1:4]
    exercise(ver,tag,itertools.chain(block_inputs(int(n)),sample(10),reactive(3),regA(1)),promote)
