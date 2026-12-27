"""Local isolated run. All heavy writes stay outside Git."""
from pathlib import Path
import os, sys, json, gzip, shutil, time, csv, io, subprocess, hashlib
from collections import Counter, defaultdict

HOME = Path(__file__).resolve().parent
ROOT = HOME.parents[1]
sys.path.insert(1, str(HOME.parent/'combat-nnue-1'))
import env1
from env1 import LOG, ASSET, sha, pin, read
OUT = LOG/'combat-nnue-2'/os.environ.get('NN2_RUN','run01')
assert __debug__ and OUT.resolve().parent == LOG/'combat-nnue-2'
DOC = ROOT/'docs/combat-nnue-2' if OUT.name=='run01' else OUT/'tables'
OLD = LOG/'combat-nnue-1/run01/verify1/PC.bin'
BASE = 'a3ac503b30a1a4735ac8edc0ccd0c0ea4d901390'
env1.OUT,env1.DOC=OUT,DOC
guard=env1.guard

def raw(q):
    return json.dumps(q,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
def save(name,q):
    f=OUT/name
    assert f.resolve()==f and (DOC in f.parents or OUT in f.parents)
    data=q if isinstance(q,bytes) else raw(q)
    if f.suffix=='.gz': data=gzip.compress(data,compresslevel=2,mtime=0)
    env1.write(f,data)
    return sha(data)
def get(name):
    f=OUT/name
    return json.loads(gzip.decompress(f.read_bytes()) if f.suffix=='.gz' else f.read_bytes())
def table(name, rows):
    s=io.StringIO()
    w=csv.DictWriter(s,list(dict.fromkeys(k for a in rows for k in a)),lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    save(DOC/name,s.getvalue().encode())
def base():
    sys.path.insert(1,str(HOME.parent/'combat-solve-10'))
    import base10 as t
    return t
def number(*parts):
    return int(sha(raw(parts))[:15],16)
def watch():
    return shutil.disk_usage(OUT).free
