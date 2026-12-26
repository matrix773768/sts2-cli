from ctx import *
from dp import DP,layer
class IndependentTransition(DP):
    def __init__(self):
        self.p=subprocess.Popen([M/'build/exact/roll.exe'],stdin=-1,stdout=-1)
def verify():
    v=list(math1.read(D/'ROOTS.csv'))
    for a,t in [(0,8),(4,10)]:
        [parent]=[r for r in v if r['i']=='0'and int(r['a'])==a]
        s=IndependentTransition()
        try:
            z=layer(s,0,a,t,mode=2)
            print(z,flush=True)
            lo,hi,m=z['v']['0.70.0']
            assert lo==hi==parent['lower']==parent['upper']and m=='0'
            put1(f'exact/{a}.json',dict(run=z,mode=2,parent=hashfile(D/'ROOTS.csv'),engine=hashfile(M/'build/exact/roll.exe')))
        finally:s.close()
if __name__=='__main__':verify()
