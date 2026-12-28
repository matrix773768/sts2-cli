"""Read immutable inputs, write new records only in a separate home."""
from pathlib import Path
import sys, os, json, csv, gzip, io, time, hashlib, shutil, subprocess
from collections import Counter,defaultdict
from contextlib import contextmanager
from datetime import datetime
HOME=Path(__file__).resolve().parent
ROOT=HOME.parents[1]
ASSET=ROOT.parent/'sts2-assets'
LOG=ASSET/'experiment-logs'
OUT=LOG/'combat-nnue-5'/os.environ.get('NNUE5_RUN','run01')
assert __debug__ and OUT.resolve().parent==LOG/'combat-nnue-5'
DOC=ROOT/'docs/combat-nnue-5'if OUT.name=='run01'else OUT/'tables'
BASE='5098a183a03b986e6a586935585d7192d6ca3ba7'
PREV=LOG/'combat-nnue-2/run01'
Z=LOG/'combat-tree-2-night/run01'
T=HOME.parent/'combat-tree-2-night'
NZ=HOME.parent/'combat-nnue-2'
G1=PREV/'enhancedNet/PC.bin'
G1HASH='26789c8c33c773bc6efec44121276874e3de6fe8dcb3dc970ca0428e8f5a22bc'
C2='975da9acd0dfff79d80d86cc91dbc516bf8380929b266a769a0b7516e6a5fc8e'
PT='5383a1942835186180d9bdd095bcee63e652d299a4e160e6a353d41d2941283b'
os.environ.update(OMP_NUM_THREADS="2", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="2")
sys.path.insert(1,str(T))
def watch():return shutil.disk_usage(LOG).free
def guard():
    assert not (OUT/'closed.json').exists() and not (OUT/'hold').exists()
    assert watch()>100_000_000_000
    OUT.mkdir(exist_ok=True,parents=True)
def sha(buf):return hashlib.sha256(buf).hexdigest()
def digest(f):
    h=hashlib.sha256()
    with f.open('rb')as r:
        for b in iter(lambda:r.read(1<<20),b''):h.update(b)
    return h.hexdigest()
def raw(q):return json.dumps(q,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()
def number(*items):return int(sha(raw(items))[:15],16)
def now():return datetime.now().astimezone().isoformat()
def get(name):
    f=OUT/name;b=f.read_bytes()
    return json.loads(gzip.decompress(b) if f.suffix=='.gz'else b)
def save(name,q):
    guard()
    f=OUT/name
    assert f.resolve()==f and (DOC in f.parents or OUT in f.parents)
    data=q if isinstance(q,bytes)else raw(q)
    if f.suffix=='.gz':data=gzip.compress(data,2,mtime=0)
    f.parent.mkdir(parents=True,exist_ok=True)
    if f.exists():assert f.read_bytes()==data,f
    else:
        with f.open('xb')as fp:fp.write(data)
    return sha(data)
def table(file,rows):
    b=io.StringIO()
    w=csv.DictWriter(b,list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n')
    w.writeheader();w.writerows(rows)
    return save(DOC/file,b.getvalue().encode())
def tab(file):
    with (DOC/file).open(encoding='utf8',newline='')as fp:return list(csv.DictReader(fp))
def check_v2():
    assert digest(Z/'closed.json')==C2 and digest(PREV/'closed.json')==PT
    assert digest(G1)==G1HASH and G1.stat().st_size==51905
def elapsed():return time.perf_counter()
if __name__=='__main__':
    check_v2()
    import torch
    print(torch.__version__,torch.cuda.is_available(),watch())
    if torch.cuda.is_available():print(torch.cuda.get_device_name(),torch.cuda.mem_get_info())
