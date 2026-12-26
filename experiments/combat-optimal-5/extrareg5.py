from extra5 import *
import line5
def inputs(count,offset=110500):
    seq=iter(itertools.islice(masters('development'),offset,offset+7400))
    for j in range(count):
        for enc in [IDS[0],IDS[4],IDS[7],'FUZZY_WURM_CRAWLER_WEAK','TOADPOLES_WEAK']:
            for nm in EXTRA+['ShrugItOff','']:
                for u in (0,1):
                    yield nm+'.'+str(u),dict(seed=seed(next(seq),0,0),init=True,control=dict(enc=enc,add=[[nm,u]]if nm else [],upgrade=[0,5,9]if j%3==2 else []))
if __name__=='__main__':
    adapt();line5.Game=Model
    exercise(sys.argv[1],sys.argv[2],inputs(int(sys.argv[3])))
