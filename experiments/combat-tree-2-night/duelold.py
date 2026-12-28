"""Old positive-control domain. Identical independent release stream across variants."""
from transfer2 import *
from dataclasses import replace
def start(dst='duel-n',n='2',skip='0'):
    e=limb(58)
    grid=dict(E58=e,Pair=replace(e,por=e.por+256000),Drift=replace(e,por=e.por+512000))
    collect(dst,'v52',grid,rootset(),int(n),6,'TREE2/DUEL/ordinary/1',skip=int(skip))
def report():
    write('duel-n',{r['rank']:r['donor']for r in rootset()},['E58'],'DUEL-PRICE',extra=['duel-next'])
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
