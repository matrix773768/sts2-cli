"""One diagnostic with a single immutable clock. BV8 is input only."""
from pathlib import Path
import sys,time,os,random,shutil,hashlib,subprocess,ctypes,msvcrt
from collections import defaultdict,Counter
from datetime import datetime
from contextlib import contextmanager
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.with_name('outer-bv-8')))
from bv import (R,E,U,A,CFG,CO,OUT,ROOT,protect,load,save,put,sig,orjson,digest,
                writecsv,readcsv,stamp,od)
W=ROOT/'bv-diag-1/main'
RES=D/'results'
H=D/'handoff'
HEAD='3e03e69f7ac191f80061d060f911012f5536f9d0'
PRIOR='f0cf9f09518fff3233bbefa0215f214bc9858bdf66bf56fcd7ff4ec18357b78c'
WEIGHT='b1c7baeaf836d52d3976343f13049639aaa7083633e4e7a00da989b00efa4f07'
T0=datetime.fromisoformat('2026-12-20T11:39:18+08:00').timestamp()
def rng(*args):return random.Random(int(sig(['BV-DIAG-1/20261220',*args])[:16],16))
def elapsed():return max(time.time()-T0,time.monotonic()-load(W/'start.json')['mono0'])
def safe():
    assert __debug__ and not (W/'closed.json').exists()
    assert elapsed()<6120 and not (W/'stop').exists()
    assert shutil.disk_usage(W).free>=104e9
    pw=(ctypes.c_ubyte*12)()
    assert ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(pw)) and pw[0]==1
    assert digest(CFG)=='e8b4e3c0b1b59d6de5752d8023362ee3a224a04944279825499ed0dabc933bee'
    assert digest(U/'closed.json')==PRIOR and not (ROOT/'outer-learn-1').exists()
@contextmanager
def mutex(name):
    with (W/(name+'.lock')).open('a+b') as f:
        f.seek(0)
        msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        yield
def supervise(main):
    if sys.argv[1]=='child':
        assert sys.stdin.readline().strip()=='begin'
        safe()
        with mutex(sys.argv[2]):main(*sys.argv[2:])
    else:
        import watch_or
        watch_or.guard=safe
        watch_or.U=W
        watch_or.elapsed=elapsed
        watch_or.remaining=lambda:7200-elapsed()-250
        watch_or.__file__=sys.argv[0]
        sys.exit(watch_or.supervise(sys.argv[1:]))
def init():
    import zipfile
    arc=Path.home()/'Downloads/BV-DIAG-1.zip'
    assert digest(arc)=='ddeb32f7f9f06cc6abab85854b8ab1678eaf412ae71fdd90cb5a323b6c63e94d'
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip()==HEAD
    with zipfile.ZipFile(arc) as z:
        for f in z.namelist():
            p=H/Path(f).name
            assert p.read_bytes()==z.read(f)
    for s in (H/'SHA256SUMS').read_text().splitlines():
        h,f=s.split()
        assert digest(H/f)==h
    assert digest(R/'docs/bv-long-term.md')==digest(H/'BV-LONG-TERM.md')
    assert not W.exists()
    W.mkdir(parents=True)
    z=dict(t0=T0,deadline=T0+7200,mono0=time.monotonic()-(time.time()-T0),recorded=stamp(),
           base=HEAD,zip=digest(arc),parent=PRIOR,available=shutil.disk_usage(W).free)
    put(W/'start.json',z)
    put(RES/'start.json',z)
    safe()
    print(z)
if __name__=='__main__':init()
