"""Verify all retained bytes. Binaries, models, trials and all replay data remain local."""
from pathlib import Path
import ast,hashlib,json,os,sys,zipfile,datetime,subprocess,time
from concurrent.futures import ThreadPoolExecutor
from scores7 import R,X,D,W,H,load,read
BUNDLE=R.parent/'CombatLab25/COMBAT-FRONTIER-7-LIGHT.zip'
def digest(p):
    h=hashlib.sha256()
    with p.open('rb')as f:
        while chunk:=f.read(1024*1024):h.update(chunk)
    return h.hexdigest()
def put(p,b):
    if not p.exists():
        with p.open('xb')as f:f.write(b)
    assert p.read_bytes()==b
def record(p,value):
    put(p,json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()+b'\n')
def contents(root):
    assert root.resolve()==root and not root.is_symlink()
    listing=[]
    def scan(q):
        with os.scandir(q)as stream:
            for x in stream:
                s=x.stat(follow_symlinks=False)
                assert not x.is_symlink()and not (s.st_file_attributes & 0x400),x.path
                if x.is_dir(follow_symlinks=False):scan(Path(x.path));continue
                if root==q and x.name in ('closed.json','evidence.sha256'):continue
                assert x.is_file(follow_symlinks=False)
                listing.append((Path(x.path),s.st_size))
    scan(root)
    return sorted(listing,key=lambda t:t[0].relative_to(root).as_posix())
def hashblock(root,paths,workers=6):
    with ThreadPoolExecutor(workers)as pool:
        return ''.join(f'{h}  {p.relative_to(root).as_posix()}\n'for p,h in zip(paths,pool.map(digest,paths),strict=True)).encode()
def checkpins():
    distinct={}
    for p in sorted(D.glob('*.json')):
        data=load(p)
        if not isinstance(data,dict)or 'files'not in data or not isinstance(data['files'],dict):continue
        for f,h in data['files'].items():
            assert f not in distinct or h==distinct[f],f
            distinct[f]=h
    for f,h in distinct.items():assert digest(R.parent/f)==h,f
    return len(distinct)
def inputs():
    s=checkpins()
    parent=load(H.parents[1]/'combat-frontier-5/run01/deps.json')
    for key,base in [('code',R),('assets',R.parent/'sts2-assets')]:
        for name,h in parent[key].items():assert digest(base/name)==h,name
    raw=load(H/'build/quick1/input.json')['inputs']
    for folder in ('build/quick1','clean/cold7'):
        p=H/folder;info=load(p/'pin.json')
        assert info['sha']==digest(p/'f5.exe')and info['input']==digest(p/'input.json')
        assert load(p/'input.json')['inputs']==raw
        assert all(digest(p/'src'/k)==h for k,h in raw.items())
        for k,h in load(p/'extra.json')['inline'].items():assert digest(X/k)==h
    print('versioned',s,'code',len(parent['code']),'assets',len(parent['assets']),'build',len(raw),flush=True)
def census():
    for path in W,H:
        items=contents(path)
        f=[p for p,n in items]
        trial=f[::max(1,len(f)//800)]
        start=time.perf_counter()
        data=hashblock(path,trial)
        print(path.name,len(f),sum(n for p,n in items),len(trial),len(data),round(time.perf_counter()-start,1),flush=True)
def close(write):
    inputs()
    assert (D/'FROZEN.json').is_file()
    notes=[]
    for root in W,H:
        f=contents(root);start=time.perf_counter()
        index=hashblock(root,[p for p,n in f])
        key=root/'evidence.sha256'
        if write:put(key,index)
        assert key.read_bytes()==index
        assert f==contents(root)
        stamp=root/'closed.json'
        metadata=dict(name=root.relative_to(R.parent).as_posix(),count=len(f),bytes=sum(n for p,n in f),
             evidence=digest(key),freeze=digest(D/'FROZEN.json'))
        if write and not stamp.exists():
            record(stamp,dict(metadata,when=datetime.datetime.now(datetime.timezone.utc).isoformat()))
        receipt=load(stamp)
        assert all(receipt[k]==v for k,v in metadata.items())
        notes.append(dict(receipt,marker=digest(stamp)))
        print('verified',root.name,len(f),metadata['bytes'],round(time.perf_counter()-start,1),flush=True)
    if write:record(D/'CLOSED.json',notes)
    assert load(D/'CLOSED.json')==notes
def small():
    a=sorted([p for k in (D,X)for p,n in contents(k)])
    for p in a:
        b=p.read_bytes()
        assert b'\r'not in b and b'\0'not in b and len(b)<500000,p
        v=b.decode('utf-8-sig')
        if p.suffix=='.py':ast.parse(v,str(p))
        elif p.suffix=='.json':json.loads(v)
        else:assert p.suffix in ['.md','.rs','.csv']or p.name=='.gitattributes',p
    return a
def pack(write):
    assert (D/'CLOSED.json').exists()
    f=small();m=hashblock(R,f)
    if write:
        with zipfile.ZipFile(BUNDLE,'x',zipfile.ZIP_DEFLATED,compresslevel=8)as zip:
            for p in f:zip.write(p,p.relative_to(R).as_posix())
            zip.writestr('SHA256SUMS',m)
        put(BUNDLE.with_suffix('.zip.sha256'),(digest(BUNDLE)+'  '+BUNDLE.name+'\n').encode())
    with zipfile.ZipFile(BUNDLE)as zip:
        assert not zip.testzip()and len(f)+1==len(zip.namelist())and zip.read('SHA256SUMS')==m
        for p in f:assert zip.read(p.relative_to(R).as_posix())==p.read_bytes()
    assert digest(BUNDLE)==BUNDLE.with_suffix('.zip.sha256').read_text().split()[0]
    print('bundle',len(f),BUNDLE.stat().st_size,digest(BUNDLE))
def staged():
    def git(*args):
        return subprocess.check_output(['git','--no-optional-locks',*args],cwd=R)
    files=small()
    targets=[p.relative_to(R).as_posix()for p in (X,D)]
    raw=git('ls-files','-s','-z','--',*targets).decode().split('\0')[:-1]
    index={}
    for rec in raw:
        bits,name=rec.split('\t',1);mode,h,stage=bits.split()
        assert mode=='100644'and stage=='0'
        index[name]=h
    assert set(index)=={p.relative_to(R).as_posix()for p in files}
    for f in files:
        b=f.read_bytes()
        h=hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
        assert h==index[f.relative_to(R).as_posix()],f
    assert not git('diff','--cached','--check','--',*targets).strip()
    assert git('branch','--show-current').strip()==b'research/m1-rep-9d2a'
    print('verified staged files',len(files))
if __name__=='__main__':
    assert __debug__ and not os.getenv('F7_SPACE')
    {'census':census,'inputs':inputs,'light':lambda:pack(False),'seal':lambda:close(True),
     'check':lambda:close(False),'pack':lambda:pack(True),'staged':staged,'lint':lambda:print(len(small()))}[sys.argv[1]]()
