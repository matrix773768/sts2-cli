"""Trusted local side of the evaluation registry. The controller never gets these records."""
from pathlib import Path
import os,sys,time,subprocess,hashlib,json,gzip,shutil,csv,ctypes
from contextlib import closing,contextmanager
from collections import Counter,defaultdict
from datetime import datetime
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
KIT=ROOT.parent/'COMBAT-A1-EB-PANEL-1'
NAME='combat-a1-eb-panel-1'
DOC=ROOT/'docs'/NAME
sys.path.insert(1,str(KIT))
import ebpanel as panel,eb_native as native
from ebpanel import read,digest,sha,raw,check,write,table,csvbytes,STRATA,aliases
LOG=native.LOG
OUT=native.OUT
BASE='b7b0dcf6a9441ba51ce6dc8a2f0e2d143d796731'
BRANCH='research/m1-rep-9d2a'
START='2026-12-28T22:28:39+08:00'
assert __debug__ and Path.cwd().resolve()==ROOT and OUT==ROOT.parent/'sts2-assets'/'experiment-logs'/NAME/'run01'
assert KIT==panel.HERE and os.name=='nt'and sys.version_info>=(3,10)
def now():return datetime.now().astimezone().isoformat()
def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT,encoding='utf8').strip()
def watch():
    s=(ctypes.c_ubyte*12)();assert ctypes.windll.kernel32.GetSystemPowerStatus(s)
    m=(ctypes.c_ulonglong*8)();m[0]=64;assert ctypes.windll.kernel32.GlobalMemoryStatusEx(m)
    return dict(ac=s[0],ram=m[2],total=m[1],free=shutil.disk_usage(LOG).free)
def guard():
    z=watch()
    assert z['free']>100*10**9 and z['ac']==1 and z['ram']>=4*10**9,z
    assert not any((OUT/f).exists()for f in ['hold','closed.json'])
    return z
def kit():
    assert digest(KIT/'SHA256SUMS')==KITPIN
    panel.verify_kit()
def writeout(key,obj):
    guard();dest=OUT/key
    assert dest.resolve()==dest and OUT in dest.parents
    write(dest,obj)
def output(n,rs):
    guard();assert (DOC/n).parent==DOC and rs
    write(DOC/n,csvbytes(rs))
def get(n):return read(OUT/n)
def emit(n,obj):
    guard();assert (DOC/n).parent==DOC
    write(DOC/n,obj)
def codepins():
    return {p.name:digest(p)for p in sorted(HERE.glob('*.py'))}
def codes(pins):
    assert all(digest(HERE/n)==h for n,h in pins.items())
def setup():
    kit();guard()
    assert git('branch','--show-current')==BRANCH and git('rev-parse','HEAD')==BASE
    ac,base,g,h=native.imports()
    assert native.OUT==ac.OUT==h.OUT
    return ac,base,g,h
KITPIN='3e6d260ac1d5aeb2a59faa6012be24ddf3adcae6c47cd76cb862f2f20a0c9fe2'
