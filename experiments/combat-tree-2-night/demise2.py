"""Demise on single-target Slippery, verified against the post-command frame."""
from shore44 import *
@lru_cache(1)
def ready45():
    ready44()
    w=register();old=w.project8
    def check(g,s,b):
        if g.enemy==205 and 'PowderedDemise'in g.original_pots:
            e,=b['enemies']
            assert s[194]==dict(e['powers']).get('Demise',0)
            b=dict(b,enemies=[dict(e,powers=[q for q in e['powers']if q[0]!='Demise'])])
        return old(g,s,b)
    w.project8=w.check.project=w.wire7.project7=check
def run(tag='v43',dst='trace45'):
    ready45()
    rerun(tag,dst,['32_7'],gate44,script='demise2')
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
