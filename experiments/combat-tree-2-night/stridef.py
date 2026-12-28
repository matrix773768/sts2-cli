from stride import *
from clust2 import write
def nset():
    u=nominees()
    return {k:u[k] for k in ('single','mini','step','cycle','aim')}|dict(
        B8a=replace(u['orig'],depth=1),B8lo=replace(u['orig'],fuel=24000),
        B8hi=replace(u['orig'],fuel=220000),Cheap=replace(u['single'],groups=9),
        B8d=replace(u['orig'],depth=2))
def run():
    collect('range1','v11',nset(),rootset(),8,6,'independent-development')
def result():
    write('range1',{r['rank']:r['donor']for r in rootset()},['D1','F8'],'STRIDE-RANGE',extra=['range0'])
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
