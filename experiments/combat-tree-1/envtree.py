"""Local isolated run. All heavy writes stay outside Git."""
from pathlib import Path
import os, sys, json, gzip, shutil, time, csv, io, subprocess, hashlib
from collections import Counter, defaultdict

HOME = Path(__file__).resolve().parent
ROOT = HOME.parents[1]
sys.path.insert(1, str(HOME.parent/'combat-nnue-1'))
import env1
from env1 import LOG, ASSET, sha, pin, read
OUT = LOG/'combat-tree-1'/os.environ.get('TREE1_RUN','run01')
assert __debug__ and OUT.resolve().parent == LOG/'combat-tree-1'
DOC = ROOT/'docs/combat-tree-1' if OUT.name=='run01' else OUT/'tables'
PREV=LOG/'combat-nnue-2/run01'
P2=HOME.parent/'combat-nnue-2'
G1=PREV/'enhancedNet/PC.bin'
G1HASH='26789c8c33c773bc6efec44121276874e3de6fe8dcb3dc970ca0428e8f5a22bc'
def history(name):
    return get(PREV/name)
def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(2**20),b''):h.update(block)
    return h.hexdigest()
BASE = 'b4ebf9f033a09a271d206539d1e943d5a9613131'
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

Z3=LOG/'combat-nnue-3/run01'
P3=HOME.parent/'combat-nnue-3'
C3='ad626c6be21c93a2a5563f36afbf67e9d60740c56ad246c277e2f737be02e46d'
G3HASH='7ea4f2be14f90276143a993b35d4a71229c62ce0d28c30f0a3bfcca655a362fc'

Z4=LOG/'combat-nnue-4/run01'
C4='483c116d78bbbeb9d5cb0b301e006cc41c2ad64cea81613ff55a875ee804252b'
