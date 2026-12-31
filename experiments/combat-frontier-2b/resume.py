"""Paths, budgets and manifests for FRONTIER-2's independent extension."""
import sys,os,time,shutil,subprocess,hashlib,json,csv,gzip,itertools,statistics,collections,datetime,zipfile
import ctypes as ct
from pathlib import Path
from fractions import Fraction as F
from contextlib import closing,ExitStack
from statistics import mean
import orjson
X=Path(__file__).resolve().parent
R=X.parents[1]
P=X.parent/'combat-frontier-2'
OLD=R/'docs'/P.name
A=R.parent/P.name
DOC=R/'docs'/X.name
LOG=R.parent/'sts2-assets/experiment-logs'
SRC=LOG/P.name/'run01'
W=R.parent/X.name
OUT=LOG/X.name/'run01'
SEA=W/'sea'
BASE='d7013349eaf5b58d655da97040f67199c3ee32d9'
START='2026-12-31T02:43:33'
END='2026-12-31T10:43:33'
HAND='2026-12-31T09:13:00'
sys.path.insert(1,str(P))
from lab import read,save,rows,digest,free,now
def dump(p,v):
    assert not p.exists(),p
    p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def ram():
    z=(ct.c_uint64*8)();z[0]=64
    assert ct.windll.kernel32.GlobalMemoryStatusEx(ct.byref(z))
    return z[2]
def safe(start=True):
    assert __debug__ and free()>(75e9 if start else 72e9)
    assert ram()>(5e9 if start else 4e9)
    assert not any((c/k).exists()for c in (OUT,W)for k in ('closed.json','hold'))
    assert now()<END
def stamp(name,plan,add=()):
    safe()
    files=[p for p in sorted(X.iterdir())if p.is_file()]+list(add)
    h={p.relative_to(R.parent).as_posix():digest(p)for p in files}
    dump(DOC/(name+'.json'),dict(utc=now(),free=free(),ram=ram(),base=BASE,plan=plan,hashes=h))
def recheck(tag):
    for k,v in read(DOC/(tag+'.json'))['hashes'].items():assert digest(R.parent/k)==v,k
def validate(full=False):
    rec=read(OLD/'CLOSED.json')
    n=0
    for name,slot in rec.items():
        folder=R.parent/name
        assert slot==read(folder/'closed.json') and digest(folder/'evidence.sha256')==slot['inventory']
        for line in (folder/'evidence.sha256').read_text('utf8').splitlines():
            sha,path=line.split(None,1)
            if full or path.startswith('seapunk/play/D-') or path in ('duo2.exe','grid3.exe','seapunk/plan.json'):
                assert digest(folder/path)==sha,path;n+=1
    for line in (OLD/'SHA256SUMS').read_text('utf8').splitlines():
        h,p=line.split(None,1)
        assert digest(R/p)==h,p
    f=R.parent/'CombatLab25/COMBAT-FRONTIER-2-NIGHT-LIGHT.zip'
    assert digest(f)=='f854d44f0c38a5537df15af905ac0ad1fddefbe2de8bdb2e0b375fb9e6a96628'
    with zipfile.ZipFile(f) as z:
        assert z.testzip()==None
        for k in z.namelist():assert z.read(k)==(R/k).read_bytes()
    print('validated',n,len(z.namelist()),now(),free(),ram(),flush=True)
def intake():
    safe()
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip()==BASE
    for d in (W,SEA,OUT):d.mkdir(parents=True,exist_ok=True)
    validate()
    old=read(OLD/'INTAKE.json')
    for f in ('COMBAT-FRONTIER-2-NIGHT.md','frontier2-addendum.md'):
        assert digest(Path.home()/'Downloads'/f)==old['sha256'][f]
    stamp('INTAKE',dict(start=START,end=END,review=HAND,scope='Repeat lock SEA as registered. No result selection; extend only the wall budget. No edits to sealed files.',rules=old['sha256']),[DOC/'START.md',OLD/'LOCK-SEA.json',OLD/'SHA256SUMS',OLD/'CLOSED.json',A/'seapunk/plan.json',A/'duo2.exe',A/'grid3.exe'])
if __name__=='__main__':
    if 'intake'in sys.argv:intake()
    else:validate(True)
