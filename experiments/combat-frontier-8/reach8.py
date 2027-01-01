"""Long support, same sealed engine. Supersedes incomplete 13-hand test."""
import price8 as p
from lab8 import *
import wire8 as w
def extended(deck,pairs,arm='D21',**opts):
    hp,*rest=pairs;b=p.pack(deck)
    return w.line(w.DUAL,w.sea(24),hp,b-(1<<18),b,detail=int(arm[1]),draws=int(arm[2]),
            freeze=arm[0]=='F',blur=arm[0]=='K',vanish=63<<18,mode='loop',extra=[v for pair in rest for v in pair],**opts)
p.request=extended
if __name__=='__main__':
    if sys.argv[1]=='lock':
        verify('M_LOCK')
        pin('EXTEND',dict(failure='build 6 39.47 reaches t=14. Original table incomplete. Not scored. Keep partial files.',
          original=len(list((W/'m1/D21').glob('*.ok'))),retry='24 hands all entries including controls, otherwise identical; no truncation.'),
          [D/'M_LOCK.json',Path(__file__)])
    else:
        verify('EXTEND')
        p.main(*sys.argv[1:])
