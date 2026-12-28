"""An enemy's lodged arrow is checked before the boss-only status projection."""
from flight2 import *
@lru_cache(1)
def ready60():
    w=ready59()
    import bosswatch
    old=bosswatch.checked
    def check(w,g,s,b):
        if g.enemy>=201 and g.count[254]:
            assert g.enemy==201 and s[371]in(0,1)and 0<=s[372]<=3 and bool(s[371])==bool(s[372])
            x,=b['enemies'];powers=dict(x['powers'])
            assert powers.pop('Impaled',0)==s[371]
            b=dict(b,enemies=[dict(x,powers=list(powers.items()))])
        return old(w,g,s,b)
    bosswatch.checked=check
    return w
def run(tag='v53',dst='curve60',keys='50_4,50_5',arms='Leaf,Rotate,Tree,Press'):
    ready60();play(tag,dst,keys,require59,arms,script='flightfix')
def proof(dst='curve60',label='ARCING2'):prove(ready60(),dst,label,require59)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
