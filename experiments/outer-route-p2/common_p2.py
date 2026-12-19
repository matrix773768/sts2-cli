"""One private output root. Frozen sources and the old evidence root are read-only."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.with_name('outer-route-1')))
from base_or import A,R,U,CO,D,P,Y,load,save,put,digest,sig,os,msvcrt,ctypes,shutil,orjson,time
import csv
from contextlib import contextmanager
O=U.parents[1]/HERE.name/'main'
OUT=HERE/'results'
HEAD='8017673a648edea4bb26db560ce48cfa864912d8'
def safe():
    assert __debug__ and not (O/'closed.json').exists() and not (O/'stop').exists()
    status=(ctypes.c_ubyte*12)()
    assert ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(status)) and status[0]==1
    free=shutil.disk_usage(O).free
    assert free>=105_000_000_000
    return free
@contextmanager
def mutex(k):
    with (O/(k+'.lock')).open('a+b') as f:
        f.seek(0)
        msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        yield
def csvsave(dest,rows):
    dest.parent.mkdir(exist_ok=True,parents=True)
    tmp=dest.with_suffix('.partial')
    with tmp.open('x',encoding='utf8',newline='') as f:
        out=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        out.writeheader()
        out.writerows(rows)
    assert not dest.exists()
    tmp.rename(dest)
def readcsv(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def verify_lock():
    cfg=load(O/'lock.json')
    assert cfg['base']==HEAD and cfg['n']==len(cfg['seeds'])==1024
    for path,h in cfg['code'].items():assert digest(R/path)==h,path
    for path,h in cfg['pins'].items():assert digest(A/path)==h,path
    assert cfg['seeds']==load(O/'reservation.json')['roles']['confirm']
    return cfg
