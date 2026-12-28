"""Extended comparison on missed conditions. Keep the v40 adapter failure as a negative control."""
from delayed import *
import ferryhard
def native_visible(g,s,a,u,hp,nf):
    # A spawned card can be in a public pile without a static row in g.
    # Retain the full projected law in that case; the native engine
    # has already returned the post-action frame at this point.
    if a==0 and getattr(g,'pp',False) and s[139] and 'board'in nf:
        return env().edge8(g,s,a,u,hp,nf)
    return visible(g,s,a,u,hp,nf)
def ready():
    ferryhard.visible=native_visible
def dev(tag='v41',src='window41',keys='',indices='0,16'):
    ready()
    keep(src+'/adapter.json',dict(file=pin(HOME/'window2.py'),based=pin(HOME/'ferryhard.py')))
    battles(tag,src,keys,indices)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
