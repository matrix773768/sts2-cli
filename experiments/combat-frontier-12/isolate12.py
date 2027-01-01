"""All new driver receipts and carrier binaries belong to F12.
Run legacy calls through this module, e.g. python -B isolate12.py baseline12.py.
"""
from lab12 import *
import source11 as src
import runpy
HOME=old.H.parents[1]/'combat-frontier-12'/'first'
def install():
    assert not (W/'closed.json').exists()
    for name in ('input.json','f5.exe','pin.json'):
        source=old.H/'build/f8'/name
        target=HOME/'build/f8'/name
        if not target.exists():
            target.parent.mkdir(exist_ok=True,parents=True)
            with target.open('xb')as fp:fp.write(source.read_bytes())
        assert digest(target)==digest(source)
    h=src.h
    for mod in (h.old,h.host5,h.host6):
        mod.HOST=HOME
        mod.W=W
    return HOME
install()
if __name__=='__main__':
    sys.argv.pop(0)
    name=Path(sys.argv[0]).name
    assert name in ('baseline12.py','bridge12.py','tickets12.py','shift12.py','runtime12.py')
    runpy.run_path(str(E/name),run_name='__main__')
