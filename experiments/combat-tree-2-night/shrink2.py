"""Rebuild Vantom attack intent, including Shrink before rounding."""
from demise2 import *
@lru_cache(1)
def ready46():
    ready45()
    w=register();prev=w.project8
    def view(g,s,b):
        if g.enemy==205 and 'BeetleJuice'in g.original_pots:
            e,=b['enemies'];x=s[3:]
            assert x[297]==dict(e['powers']).get('Shrink',0)
            if x[297] and e['attack']:
                base=(8,7,30,0)[x[12]]+x[13]+x[111]-x[128]
                n=max(0,base)*(3 if x[9]else 4)*(3 if x[16]else 2)
                d=16 if x[150]and x[6]else 8
                assert e['attack'][0]==7*n//(10*d)
                e=dict(e,attack=[n//d,e['attack'][1]])
            b=dict(b,enemies=[dict(e,powers=[a for a in e['powers']if a[0]!='Shrink'])])
        return prev(g,s,b)
    w.project8=w.check.project=w.wire7.project7=view
def run(tag='v43',dst='trace46'):
    ready46()
    rerun(tag,dst,['32_7'],gate44,script='shrink2')
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
