"""Local arithmetic specialization for 15490, never a global smaller scale.
Only Battle Trance draws (three and blocks further drawing); only Neow's
Fury retrieves (two once). The attacker can grow by at most one per play."""
from attainreal5 import *
from resource5 import ram
import floor5
class Small(Game):
    def __init__(self,f):
        assert f==real(15490)
        super().__init__(f)
        assert self.n==18 and self.enemy==0 and not f['board']['potions']
        assert set(self.count)=={0,1,2,3,11,12,13,14,18,20,24,26,27}
        assert all(self.count[j]==1 and (j,0)in self.tags for j in (14,18,20))
        assert set(dict(f['board']['relics']))=={'BurningBlood','NeowsTorment','Anchor','LetterOpener'}
    def units(self,t,s=None):
        # Can enter only on the initial visible hand, never a derived root.
        assert s is None or s==self.init
        upper=18+8*t+2
        return 1,2*unit(upper,5),unit(upper,3)
def run():
    k='15490';f=real(15490);d=A/k
    att.Game=floor5.Game=Small
    att.material=lambda q:(real(int(q)),0,'nxp',['ec1'])
    old=read(J/f'reach/ec1/{k}/03/result.json')
    if not(d/'floor.json').exists():
        u=floor5.evaluate(f,3,0,1600000,75000000,'nxp16')
        assert u['value']==old['low']['value']==old['solve']['lo']
        store(d/'floor.json',u)
    for t in (4,5):
        r=att.trial(k,3,t,56000000,1620000)
        if not r:continue
        if 'exact'in r:
            g=Small(f);m=Machine('m40b',d/f'3-{t}')
            try:z=proof5.audit(m,g,g.init,t,0,2400000,'choice.txt')
            finally:m.close()
            assert z['value']==r['lo']
            store(d/'confirm.json',dict(t=t,version='m40b',value=z,at=now()))
            break
def native():
    import attaincheck5 as checker
    t=read(A/'15490/confirm.json')['t']
    checker.Game=Small;checker.DESIGN[15490]=(3,t,0)
    checker.check(15490)
if __name__=='__main__':
    if sys.argv[1]=='run':run()
    if sys.argv[1]=='native':native()
