"""Bind the explicitly imported original Windows accounting functions missing from the kit's import order."""
import reference1
from siteeb import *
def start():
    original=reference1.locked
    def with_clocks():
        ac,g,h,m,pin=original()
        import clocks8
        src=ROOT/'experiments/combat-solve-8/clocks8.py'
        assert Path(clocks8.__file__).resolve()==src
        assert 'from clocks8 import stamp,duration'in (ROOT/'experiments/combat-tree-1/bridge.py').read_text('utf8')
        assert not hasattr(h,'stamp') and not hasattr(h,'duration')
        h.stamp=clocks8.stamp;h.duration=clocks8.duration
        a=h.stamp();b=h.stamp();assert h.duration(a,b)['wall']==b[0]-a[0]
        writeout('clock.json',dict(sha=digest(src),host=digest(Path(h.__file__)),binding='TREE-1 bridge clocks8.stamp/duration',
            manifest=pin,why='v1 missing stamp before first invocation. No completed slot. Same original Reference and same panel.',completed=0))
        return ac,g,h,m,pin
    reference1.locked=with_clocks
    reference1.benchmark()
if __name__=='__main__':start()
