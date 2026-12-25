from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(next(p for p in (HERE.parent/'combat-kernel-1',HERE.parent/'src') if (p/'common25.py').exists())))
from common25 import *
import nchance as nc,deepnative as nd,deeper as dr,deepplan,deepjudge
def initialize(folder,slots=None,keyed=False):
    boot(folder,slots)
    if keyed:nc.verifier()
    else:
        nd.PARENT=dict(eng.P)
        nd.co_bridge=inspect.getclosurevars(lab.ww.lab.bridge.run).nonlocals['old']
        nd.primed();nd.setup_side()
        import atexit
        atexit.register(nd.side.close)
        assert Path(nd.side.exe).resolve()==Path(lab.live.nv.LAB.bridge.exe).resolve()
def spec(tag,build,meta):
    folder=DL/tag
    binary=read(DL/'build'/build/'meta.json')['binary']
    if not folder.exists():prep(folder,binary,dict(version=binary,**meta))
    else:
        src=read(folder/'start.json')
        assert all(src[k]==v for k,v in dict(version=binary,**meta).items())
    return folder
def commitment(z):
    q=z['submission']
    return q['committed'] or [q['lead']]
def width():
    k=read(DL/'open.json')['kernel']
    return dict(policy('N2816m28'),kernel=k)
