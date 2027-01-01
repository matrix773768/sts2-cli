"""Mount a new job spool only. Do not run legacy installers in closed archives."""
from lab121 import *
import types,source11 as src
def mount(home):
    for name in ('input.json','f5.exe','pin.json'):
        source=old.H/'build/f8'/name
        target=home/'build/f8'/name
        if not target.exists():
            target.parent.mkdir(exist_ok=True,parents=True)
            with target.open('xb')as fp:fp.write(source.read_bytes())
        assert digest(target)==digest(source)
    for mod in (src.h.old,src.h.host5,src.h.host6):
        mod.HOST=home;mod.W=W
    backend=types.ModuleType('isolate12')
    backend.HOME=home
    sys.modules['isolate12']=backend
if (W/'closed.json').exists():
    import tempfile
    restore=tempfile.TemporaryDirectory(prefix='recheck121_',dir=HOME.parent)
    mount(Path(restore.name))
else:mount(HOME)
import runtime12 as rt
