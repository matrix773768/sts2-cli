"""Separate conditional replay panels. Start at open decision 0 or after a known gift."""
from isleproof import *
LOCS.clear()
LOCS.update(Wuppy=('hx-c','29_6','hx2',0,'Leaf'),
            Colony=('hx-c','29_5','hx2',0,'Leaf'),
            Bird=('bird1','25_4','v62',1,'Leaf'))
def plan(dst='hxlot',n='64',secret='3'):
    config(dst,n,','.join(LOCS),secret)
    keep(dst+'/binding.json',dict(code=pin(HOME/'hxlot.py'),cases=LOCS))
def audit(dst='hxlot',name='HX-LOT'):
    assert get(dst+'/binding.json')==json.loads(raw(dict(code=pin(HOME/'hxlot.py'),cases=LOCS)))
    prove(dst,name)
    report(dst,name)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
