"""Seal local evidence without adding binaries, models, full games or detailed traces to Git."""
from pathlib import Path
import ast,sys,json,hashlib,os,zipfile,datetime,subprocess
from review_f6 import R,X,D,W,H,get,table
BUNDLE=R.parent/'CombatLab25/COMBAT-FRONTIER-6-LIGHT.zip'
def sha(p):
    h=hashlib.sha256()
    with p.open('rb')as f:
        for buf in iter(lambda:f.read(1024*1024),b''):h.update(buf)
    return h.hexdigest()
def put(p,b):
    if not p.exists():
        with p.open('xb')as f:f.write(b)
    assert p.read_bytes()==b,p
def putjson(p,obj):put(p,json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()+b'\n')
def hashblock(root,pairs):
    return ''.join(sha(f)+'  '+f.relative_to(root).as_posix()+'\n'for f in pairs).encode()
def inputs():
    cfg=get(D/'FROZEN.json')
    for f,h in cfg['files'].items():assert sha(R.parent/f)==h,f
    pins=get(H.parents[1]/'combat-frontier-5/run01/deps.json')
    for key,root in [('code',R),('assets',R.parent/'sts2-assets')]:
        for name,value in pins[key].items():assert sha(root/name)==value,name
    for k in ('build/beta','clean/cold1'):
        p=H/k;pin=get(p/'pin.json')
        assert sha(p/'f5.exe')==pin['sha']and sha(p/'input.json')==pin['input']
        sources=get(p/'input.json')['inputs']
        assert all(sha(p/'src'/n)==h for n,h in sources.items())
        assert sources==get(H/'build/beta/input.json')['inputs']
    for name in ('test','cold'):
        host=get(H/(name+'.json'))
        assert host['order']==cfg['plan']['order'][name]and not host['identity']['denied']
        assert host['identity']['control']==dict(entry=3,binary=1,records=1)
        assert len(host['order'])==55
    for n,count in [('MATCH',55),('FULL',275),('TIMING',550),('THREAT',63),('SWAPS',12),('PAY',6),
                    ('WINDOWS',288),('TRANSFER',128),('REST',5211),('BROAD',538),('HISTORY',32)]:
        assert len(table(n))==count,n
    assert get(W/'depthAudit.gz')['n']==7130
    assert get(H.parent/'cli1/checks.json')['counters']['episodes']==6
    assert not list(W.rglob('*.fail'))
    print('inputs',len(pins['code']),len(pins['assets']),len(sources))
def index(root):
    files=[]
    for path,folders,names in os.walk(root):
        parent=Path(path)
        for n in folders+names:
            f=parent/n
            assert not f.is_symlink()and root in f.resolve().parents,f
        for n in names:
            if parent==root and n in ('closed.json','evidence.sha256'):continue
            files.append(parent/n)
    return sorted(files)
def close(commit):
    inputs()
    roots=[W,H,R.parent/'combat-frontier-6-cli1',H.parent/'cli1']
    notes=[]
    for root in roots:
        assert root.is_dir()
        files=index(root);evidence=hashblock(root,files)
        indexfile=root/'evidence.sha256'
        if commit:put(indexfile,evidence)
        assert indexfile.read_bytes()==evidence
        stamp=root/'closed.json'
        mark=dict(path=root.relative_to(R.parent).as_posix(),sha=sha(indexfile),bytes=sum(p.stat().st_size for p in files),
                  files=len(files),lock=sha(D/'FROZEN.json'))
        if commit and not stamp.exists():putjson(stamp,dict(mark,at=datetime.datetime.now(datetime.timezone.utc).isoformat()))
        t=get(stamp);assert mark=={k:t[k]for k in mark}
        notes.append(dict(t,receipt=sha(stamp)))
        print(root.name,len(files),mark['bytes'])
    if commit:putjson(D/'CLOSED.json',notes)
    assert get(D/'CLOSED.json')==notes
def light(build=False):
    files=sorted(index(X)+index(D))
    for p in files:
        b=p.read_bytes();s=b.decode('utf-8-sig')
        assert b'\r'not in b and len(b)<500000 and b'\0'not in b,p
        if p.suffix=='.py':ast.parse(s,str(p))
        elif p.suffix=='.json':json.loads(s)
        else:assert p.suffix in {'.rs','.md','.csv'}or p.name=='.gitattributes'
    manifest=hashblock(R,files)
    if build:
        with zipfile.ZipFile(BUNDLE,'x',zipfile.ZIP_DEFLATED,compresslevel=8)as z:
            for p in files:z.write(p,p.relative_to(R).as_posix())
            z.writestr('SHA256SUMS',manifest)
        put(BUNDLE.with_suffix('.zip.sha256'),(sha(BUNDLE)+'  '+BUNDLE.name+'\n').encode())
    with zipfile.ZipFile(BUNDLE)as z:
        assert z.testzip()is None and z.read('SHA256SUMS')==manifest
        assert len(z.namelist())==len(files)+1
        for p in files:assert z.read(p.relative_to(R).as_posix())==p.read_bytes()
    assert sha(BUNDLE)==BUNDLE.with_suffix('.zip.sha256').read_text().split()[0]
    print(len(files),BUNDLE.stat().st_size,sha(BUNDLE))
def staged():
    names=subprocess.check_output(['git','--no-optional-locks','diff','--cached','--name-only','-z'],cwd=R).decode().split('\0')[:-1]
    files=index(X)+index(D)
    assert set(names)=={p.relative_to(R).as_posix()for p in files}
    for n in names:assert subprocess.check_output(['git','show',':'+n],cwd=R)==(R/n).read_bytes(),n
    print('exact index',len(names))
if __name__=='__main__':
    assert __debug__
    {'inputs':inputs,'seal':lambda:close(True),'check':lambda:close(False),'pack':lambda:light(True),'light':light,'staged':staged}[sys.argv[1]]()
