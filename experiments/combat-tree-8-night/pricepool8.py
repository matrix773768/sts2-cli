"""Spawn a fresh Windows child without importing the parent's historical math module path list."""
import sys
from pathlib import Path
if __name__=='__main__':
    standard=list(sys.path)
    import counter8night as c
    import fork8
    root=Path(__file__).resolve().parent
    assert all(Path(m.__file__).resolve().parent==root for m in (c,fork8))
    f=c.locked()
    name=sys.argv[1]
    if name=='primary':
        p=c.get('reprices/primary/plan.json')
        assert p['group']=='frozen'and p['depth']==64 and p['details']['freeze']==c.digest(c.OUT/'freeze.json')
        assert p['exe']==f['sha']and p['details']['names']==['U','K']
        assert len(p['rows'])==36
    sys.path[:]=standard
    c.start(*sys.argv[1:4],*map(int,sys.argv[4:]))
