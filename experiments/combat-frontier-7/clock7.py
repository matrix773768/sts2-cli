"""A reboot or discontinuity never renews the budget. Stop new work before review."""
from pathlib import Path
import ctypes,datetime as dt,hashlib,json,os,shutil,time,sys
X=Path(__file__).resolve().parent
D=X.parents[1]/'docs'/X.name
ROOT=X.parents[2]
W=ROOT/X.name
H=ROOT/'sts2-assets/experiment-logs'/X.name/'run01'
T0=dt.datetime.fromisoformat('2027-01-01T00:09:46+08:00')
NS0=1518529800000000
TOTAL=36000
BASE='1c1eb6ea24fbaf8d94fb8f789c6bbc2a7895a55e'
class Power(ctypes.Structure):
    _fields_=[('line',ctypes.c_ubyte),('battery',ctypes.c_ubyte),('percent',ctypes.c_ubyte),('reserved',ctypes.c_ubyte),
             ('life',ctypes.c_uint32),('full',ctypes.c_uint32)]
def state():
    now=dt.datetime.now().astimezone()
    ns=time.monotonic_ns()
    elapsed=max((ns-NS0)*1e-9,(now-T0).total_seconds())
    p=Power()
    assert ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(p))
    return dict(at=now.isoformat(),elapsed=round(elapsed,3),left=round(TOTAL-elapsed,3),
        ac=p.line,free=shutil.disk_usage(ROOT).free,mono=ns)
def pulse(label,start=False,need=0):
    s=state()
    assert __debug__ and label.isidentifier()
    assert s['ac']==1 and s['free']>(75 if start else 72)*10**9 and s['left']>need,s
    assert not any((root/name).exists()for name in ('closed.json','hold')for root in (H,W))
    t=H/'clock'
    t.mkdir(parents=True,exist_ok=True)
    with (t/(str(time.time_ns())+'-'+label+'.json')).open('x',encoding='utf8')as f:json.dump(s,f)
    return s
def init():
    assert not W.exists() and not H.exists()
    draft=Path.home()/'Downloads/COMBAT-FRONTIER-7-NIGHT-v1.1.md'
    doc=hashlib.sha256(draft.read_bytes()).hexdigest()
    assert doc=='8c49884fe92d69102737409ed67ca6239118e4c7462f8a2e8f9c4406e5d8f46e'
    status=pulse('start',True)
    W.mkdir()
    with (W/'start.json').open('x',encoding='utf8')as f:
        json.dump(dict(base=BASE,doc=doc,start=T0.isoformat(),mono=NS0,
            deadline=(T0+dt.timedelta(seconds=TOTAL)).isoformat(),review=(T0+dt.timedelta(seconds=TOTAL-5400)).isoformat(),status=status),f)
    print(status)
if __name__=='__main__':init()if 'start'in sys.argv else print(state())
