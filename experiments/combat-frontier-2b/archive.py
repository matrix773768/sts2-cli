"""Read-only verification is the default. Only new extension stores can be sealed."""
from resume import *
from concurrent.futures import ThreadPoolExecutor
import ast,re
BUNDLE=R.parent/'CombatLab25/COMBAT-FRONTIER-2-NIGHT-EXTENSION-LIGHT.zip'
CUR=(X,DOC)
def pins():
    locks=[DOC/'INTAKE.json',*sorted(DOC.glob('LOCK-*.json'))]
    unique=collections.defaultdict(list)
    for p in locks:
        r=read(p)
        assert r['base']==BASE
        for name,sha in r['hashes'].items():unique[name,sha].append(p.name)
    diffs=[];counts=0
    for (name,sha),sources in unique.items():
        path=R.parent/name
        if digest(path)!=sha:
            before=W/'versions'/sha/path.name
            assert path.parent==X and digest(before)==sha,(path,sha)
            diffs.append(dict(name=name,sha=sha,version=before.relative_to(W).as_posix(),sources=len(sources)))
        counts+=len(sources)
    assert {Path(k['name']).name for k in diffs}=={'bench.py','transport.py','link_report.py'}
    p=read(DOC/'PAIR-PACK.json')
    assert digest(R.parent/p['path'])==p['sha256']
    with zipfile.ZipFile(R.parent/p['path'])as z:
        for name in z.namelist():
            if name in ('SHA256SUMS','COLUMNS'):continue
            source=W/name if name.startswith('paired/')else (X if name.endswith('.py')else DOC)/name
            assert source.read_bytes()==z.read(name)
    print('pins',len(locks),counts,len(unique),diffs,flush=True)
    return dict(locks=len(locks),instances=counts,unique=len(unique),versions=diffs,paired=p['sha256'])
def scan(folder):
    with os.scandir(folder)as entries:
        for f in entries:
            assert not f.is_symlink()
            p=Path(f.path)
            if f.is_dir(follow_symlinks=False):yield from scan(p)
            else:
                assert f.is_file(follow_symlinks=False)
                yield p,f.stat(follow_symlinks=False).st_size
def inspect_store(folder):
    assert folder in (W,OUT)
    files=sorted((p.relative_to(folder).as_posix(),n)for p,n in scan(folder)if p not in (folder/'closed.json',folder/'evidence.sha256'))
    size=sum(n for name,n in files)
    idx=folder/'evidence.sha256'
    with ThreadPoolExecutor(max_workers=3)as pool:
        h=pool.map(digest,(folder/name for name,n in files))
        raw=''.join(sha+'  '+name+'\n'for sha,(name,_)in zip(h,files,strict=True)).encode('utf8')
    return raw,dict(files=len(files),size=size,base=BASE,inventory=hashlib.sha256(raw).hexdigest())
def seal():
    assert now()<END and free()>75e9 and ram()>5e9
    assert read(W/'review'/'pins.json')==pins()
    for tag in ('assignment','proof','commitments','mechanisms','challenge'):assert (W/'review'/(tag+'.json')).is_file()
    assert len(list(rows(DOC/'OPENING-PROOF.csv')))==21
    rec={}
    for folder in (W,OUT):
        idx=folder/'evidence.sha256';end=folder/'closed.json'
        blob,meta=inspect_store(folder)
        if not idx.exists():
            assert not end.exists()
            with idx.open('xb')as f:f.write(blob)
        assert idx.read_bytes()==blob and digest(idx)==meta['inventory']
        if not end.exists():dump(end,dict(utc=now(),free=free(),**meta))
        closed=read(end)
        assert all(closed[k]==v for k,v in meta.items())
        rec[folder.relative_to(R.parent).as_posix()]=closed
        print(folder,closed,flush=True)
    if not (DOC/'CLOSED.json').exists():dump(DOC/'CLOSED.json',rec)
    assert read(DOC/'CLOSED.json')==rec
def check_full():
    records=read(DOC/'CLOSED.json')
    for folder in (W,OUT):
        r=records[folder.relative_to(R.parent).as_posix()]
        assert read(folder/'closed.json')==r
        scan_bytes,meta=inspect_store(folder)
        assert all(r[k]==v for k,v in meta.items())
        assert scan_bytes==(folder/'evidence.sha256').read_bytes()
        print('read back',r['files'],r['size'],r['inventory'],flush=True)
def light():
    files=[f for d in CUR for f,n in sorted(scan(d))if f!=DOC/'SHA256SUMS']
    for p in files:
        assert p.suffix in ('.py','.rs','.md','.csv','.json')or p.name=='.gitattributes',p
        assert p.stat().st_size<500000 and p.read_bytes().decode('utf8')
        if p.suffix=='.json':read(p)
        if p.suffix=='.py':ast.parse(p.read_text('utf8'))
        if p.suffix=='.csv':
            with p.open('r',encoding='utf8',newline='')as f:
                cr=csv.reader(f);head=next(cr)
                assert len(set(head))==len(head)and all(len(row)==len(head)for row in cr),p
        if p.suffix=='.md':
            for target in re.findall(r'\]\(([^)]+)\)',p.read_text('utf8')):
                if '://'not in target:
                    assert (p.parent/target.split('#')[0]).exists(),(p.name,target)
    return files
def pack():
    assert now()<END and free()>75e9
    assert read(W/'review'/'pins.json')==pins()
    for d in (W,OUT):
        assert read(DOC/'CLOSED.json')[d.relative_to(R.parent).as_posix()]==read(d/'closed.json')
        assert read(d/'closed.json')['inventory']==digest(d/'evidence.sha256')
    for f in ('REPORT.md','REVIEW.md','RUNBOOK.md','CLOSED.json','PAIR-PACK.json'):assert (DOC/f).is_file()
    files=light();idx=DOC/'SHA256SUMS'
    raw=''.join(f'{digest(f)}  {f.relative_to(R).as_posix()}\n'for f in files).encode('utf8')
    if not idx.exists():
        with idx.open('xb')as f:f.write(raw)
    assert idx.read_bytes()==raw
    files.append(idx)
    if not BUNDLE.exists():
        with zipfile.ZipFile(BUNDLE,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9)as z:
            for f in files:z.write(f,f.relative_to(R).as_posix())
    with zipfile.ZipFile(BUNDLE)as z:
        assert z.testzip()is None and len(z.namelist())==len(files)
        for f in files:assert z.read(f.relative_to(R).as_posix())==f.read_bytes()
    side=BUNDLE.with_suffix('.sha256')
    if not side.exists():
        with side.open('x',encoding='ascii',newline='')as f:f.write(digest(BUNDLE)+'  '+BUNDLE.name+'\n')
    assert side.read_text().split()[0]==digest(BUNDLE)
    print(len(files),sum(p.stat().st_size for p in files),BUNDLE.stat().st_size,digest(BUNDLE),now())
def indexed():
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip()==BASE
    wanted={x.relative_to(R).as_posix()for x in [*light(),DOC/'SHA256SUMS']}
    listing=subprocess.check_output(['git','ls-files','--stage','-z','--',*[d.relative_to(R).as_posix()for d in CUR]],cwd=R)
    marked=set()
    for chunk in listing.decode().split('\0'):
        if not chunk:continue
        meta,name=chunk.split('\t');kind,oid,stage=meta.split()
        assert kind=='100644'and stage=='0' and name in wanted
        raw=(R/name).read_bytes()
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==oid,name
        marked.add(name)
    assert wanted==marked
    print(len(marked),'exact staged blobs',now())
if __name__=='__main__':
    cmd=sys.argv[1]if len(sys.argv)>1 else 'check'
    if cmd=='pins':
        p=W/'review'/'pins.json';obj=pins()
        if not p.exists():dump(p,obj)
        assert read(p)==obj
    if cmd=='check':check_full()
    if cmd=='seal':seal()
    if cmd=='light':print(len(light()))
    if cmd=='pack':pack()
    if cmd=='index':indexed()
