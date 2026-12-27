from guard9 import HERE,ROOT,OUT
import sys,gzip,json,csv,hashlib,io,time
from pathlib import Path
from functools import lru_cache
from ctx8 import authorized,access,hashfile,raw,Z,D,frames,read,key,libs
from admission8 import final_admit8
from roll8 import bind8,worker8
DOC=ROOT/'docs/combat-solve-9'
LAB=ROOT/'docs/combat-tail-lab'
EXE=OUT/'target/release/solve-nine.exe'
def sha(buf):return hashlib.sha256(buf).hexdigest()
def store(name,obj):
    p=OUT/name
    assert p.resolve()==p and (OUT in p.parents or DOC in p.parents)
    p.parent.mkdir(parents=True,exist_ok=True)
    b=obj if type(obj)==bytes else json.dumps(obj,ensure_ascii=False,separators=(',',':')).encode()
    if p.suffix=='.gz':b=gzip.compress(b,compresslevel=3,mtime=0)
    if p.exists():assert p.read_bytes()==b,p
    else:
        with p.open('xb')as f:f.write(b)
    return sha(b)
def load(name):
    p=OUT/name
    return json.loads(gzip.decompress(p.read_bytes())if p.suffix=='.gz'else p.read_bytes())
def csvread(path):
    with path.open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def table(name,rows):
    assert rows
    b=io.StringIO()
    w=csv.DictWriter(b,list(dict.fromkeys(k for row in rows for k in row)),lineterminator='\n')
    w.writeheader();w.writerows(rows)
    return store(DOC/name,b.getvalue().encode('utf8'))
@lru_cache(None)
def inputs():
    authorized()
    b=(OUT.parents[1]/'combat-tail-lab/public.gz').read_bytes()
    assert sha(b)=='26ccd7e358252cd8a0d72e840310dc4d1fb1bc9bce898bcede9baaac10fbeb03'
    data=json.loads(gzip.decompress(b))['rows']
    return data
def verify_all(wanted):
    authorized()
    release=read(D/'DOMAIN.json')
    assert release['data']==hashfile(D/'SCOPE.csv') and release['addendum']==hashfile(HERE.parent/'combat-solve-8/admission8.py')
    assert read(Z/'build/end8/meta.json')['source']==libs() and release['binary']==hashfile(Z/'build/end8/service.exe')
    assert not set(wanted)&{'5786','24978','24986'}
    bind8()
    done=set()
    with worker8('end8')as u:
        for (r,f),a in zip(frames(),read(Z/'gates.gz'),strict=True):
            if r['rank'] not in wanted:continue
            bad,g=final_admit8(r,f,a,u)
            assert not bad and g is not None,(r['rank'],bad)
            done.add(r['rank'])
            yield r,g,u
    assert set(wanted)==done
def eligible():
    rows=inputs()
    assert set(load('admit.json'))=={v['rank']for v in rows}
    return {int(v['j']):v for v in rows}
def wire(v):
    return ' '.join(map(str,[*v['code'],*v['state'],len(v['path']),*v['path']]))
