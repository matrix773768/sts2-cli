"""Frozen experimental names. Each exposes a switch back to the same engine's base menu."""
import menus7
def config(name):
    if name in ('D0','D1','D2','D3','D4'):
        return dict(mode=2,design='D',restore={'D0':0,'D1':1,'D2':2,'D3':2,'D4':3}[name],
            order={'D1':'replace','D2':'score','D3':'cash','D4':'cash'}.get(name,'score'))
    from adaptive7 import config as lookup
    return lookup(name)
