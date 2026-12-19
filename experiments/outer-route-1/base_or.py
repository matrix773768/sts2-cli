"""Explicit production roots and immutable parent bindings. All times are local UTC+8."""
import sys,time,os,json,hashlib,shutil,gzip,ctypes,msvcrt,orjson
from pathlib import Path
D=Path(__file__).resolve().parent
P=D.with_name('outer-deploy-1')
sys.path.insert(0,str(P))
from od_build import A,R,Y,CO,digest,put,check,patch
from od_run import load,save
from route_check import ARMS,PAIRS
U=Y.parents[1]/D.name/'main'
L=D/'results'
T=load(U/'start.json')
def elapsed():return max(time.time()-T['start'],time.monotonic()-T['clock'])
def remaining():return 7200-elapsed()
def guard(produce=True):
    check(U)
    status=(ctypes.c_ubyte*12)()
    assert ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(status)) and status[0]==1
    assert remaining()>(900 if produce else 0) and not (U/'stop').exists()
    return shutil.disk_usage(U).free
def lock(k='writer'):
    f=(U/(k+'.lock')).open('a+b')
    f.seek(0)
    msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
    return f
def sig(v):
    return hashlib.sha256(orjson.dumps(v,option=orjson.OPT_SORT_KEYS|orjson.OPT_NON_STR_KEYS)).hexdigest()
