from rockqa5 import *
import rockqa5
def extras():return ['Armaments','Havoc','ExpectAFight']
def trials34(n):
    seq=iter(itertools.islice(masters('development'),1900,13900))
    for j in range(n):
        for enc in [IDS[0],IDS[4],IDS[7],'FUZZY_WURM_CRAWLER_WEAK','SHRINKER_BEETLE_WEAK']:
            for name in extras():
                if j%3==0:more=[]
                elif j%3==1:more=[['TwinStrike',0],['Peck',j%2]]
                else:more=[['Unrelenting',0],['ShrugItOff',0],['Tremble',0],['Peck',0]]
                inp=dict(enc=enc,add=[[name,j%2]]+more,upgrade=[2,3,5,9]if j%4==2 else [])
                yield name,dict(seed=seed(next(seq),0,0),init=True,control=inp)
        yield 'real.6978',prefix(6978)
if __name__=='__main__':
    ver,tag,n=sys.argv[1:4]
    rockqa5.new_set=extras
    if sys.argv[4]=='raw':
        exercise(ver,tag,itertools.chain(trials34(int(n)),rocks(4),reactive(1),regA(1)))
    else:rockqa5.suite(ver,tag,int(n))
