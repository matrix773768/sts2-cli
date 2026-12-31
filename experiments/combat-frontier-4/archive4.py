"""Pack the two lightweight trees. The raw experiment and asset trees stay external."""
from habitat4 import *
import ast
from concurrent.futures import ThreadPoolExecutor
bundle=R.parent/'CombatLab25/COMBAT-FRONTIER-4-LIGHT.zip'
def files(folder):
    for f in os.scandir(folder):
        assert not f.is_symlink()
        p=Path(f.path)
        if f.is_dir(follow_symlinks=False):yield from files(p)
        else:
            assert f.is_file(follow_symlinks=False)
            yield p
def sha(path):
    hasher=hashlib.sha256()
    with path.open('rb')as f:
        for data in iter(lambda:f.read(1024*1024),b''):hasher.update(data)
    return hasher.hexdigest()
def immutable(file,content):
    if not file.exists():
        with file.open('xb')as f:f.write(content)
    assert file.read_bytes()==content,file
def dump(file,data):immutable(file,orjson.dumps(data,option=orjson.OPT_SORT_KEYS)+b'\n')
def sources():
    counters=0;unique={}
    for p in [D/(k+'.json')for k in ('INTAKE','WINDOW','CHECKS','EFFECT','MIGRATION')]:
        r=get(p)
        assert r['base']==H
        for name,h in r['sha'].items():
            assert unique.setdefault(name,h)==h
            counters+=1
    for name,h in unique.items():assert sha(R.parent/name)==h,name
    for t in ['public','sapling','oak']:
        path=HOST/'build'/t
        pin=get(path/'pin.json');assert sha(path/'input.json')==pin['input']and sha(path/'planner.exe')==pin['sha']
        for k,h in get(path/'input.json')['inputs'].items():
            if k.startswith('src/bin/'):assert sha(path/Path(k).name)==h
    basis=get(D/'MIGRATION.json')['plan']
    assert len(basis['rows'])==88 and len(rows(D/'INDIVIDUAL.csv'))==616
    for f,n in [('DEV',282),('WORLDS',260),('PAIRED',88),('WINDOWS',288),('FOLLOW',20),('SAME',1174)]:
        assert len(rows(D/(f+'.csv')))==n
    assert len(list((W/'validation').glob('*.gz')))==520
    assert len(list((W/'shadow').glob('*.gz')))==88
    assert len(list((HOST/'proof/trial').glob('*.gz')))==616
    assert len(list((W/'trial').glob('*.gz')))==1232
    assert get(D/'INDEPENDENT.json')['donors']==32
    print('locked dependencies',counters,len(unique),flush=True)
def inventory(folder):
    group=sorted(f for f in files(folder)if f not in (folder/'closed.json',folder/'evidence.sha256'))
    with ThreadPoolExecutor(3)as pool:
        raw=''.join(h+'  '+p.relative_to(folder).as_posix()+'\n' for h,p in zip(pool.map(sha,group),group,strict=True)).encode('utf8')
    return raw,dict(base=H,files=len(group),size=sum(p.stat().st_size for p in group),inventory=hashlib.sha256(raw).hexdigest())
def seal():
    assert free()>75e9
    sources();data={}
    for base in (W,HOST):
        idx,meta=inventory(base)
        immutable(base/'evidence.sha256',idx)
        end=base/'closed.json'
        if not end.exists():dump(end,dict(utc=now(),free=free(),**meta))
        o=get(end);assert all(o[k]==v for k,v in meta.items())
        print(base.name,o,flush=True);data[base.relative_to(R.parent).as_posix()]=o
    dump(D/'CLOSED.json',data)
def check():
    sources()
    for base in (W,HOST):
        raw,o=inventory(base)
        assert raw==(base/'evidence.sha256').read_bytes()
        closed=get(D/'CLOSED.json')[base.relative_to(R.parent).as_posix()]
        assert get(base/'closed.json')==closed and all(closed[k]==v for k,v in o.items())
        print('read back',base.name,o,flush=True)
def light():
    items=[]
    for folder in (X,D):
        for f in sorted(files(folder)):
            if f==D/'SHA256SUMS':continue
            assert f.suffix in ('.rs','.json','.csv','.py','.md')or f.name=='.gitattributes',f
            assert f.stat().st_size<500000 and b'\r'not in f.read_bytes(),f
            t=f.read_text('utf8');assert t.strip()
            if f.suffix=='.py':ast.parse(t)
            if f.suffix=='.json':get(f)
            if f.suffix=='.csv':
                with f.open('r',encoding='utf8',newline='')as stream:
                    tab=csv.reader(stream);fields=next(tab)
                    assert len(fields)==len(set(fields))and all(len(r)==len(fields)for r in tab),f
            items.append(f)
    return items
def pack():
    for f in ['REPORT.md','METHOD.md','EVIDENCE.md','REVIEW.md','RUNBOOK.md','CLOSED.json']:assert (D/f).is_file()
    group=light();idx=D/'SHA256SUMS'
    immutable(idx,''.join(sha(f)+'  '+f.relative_to(R).as_posix()+'\n'for f in group).encode('utf8'))
    group.append(idx)
    if not bundle.exists():
        with zipfile.ZipFile(bundle,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9)as z:
            for f in group:z.write(f,f.relative_to(R).as_posix())
    with zipfile.ZipFile(bundle)as z:
        assert z.testzip()is None and len(group)==len(z.namelist())
        for f in group:assert z.read(f.relative_to(R).as_posix())==f.read_bytes()
    immutable(bundle.with_suffix('.sha256'),(sha(bundle)+'  '+bundle.name+'\n').encode())
    print(len(group),sum(f.stat().st_size for f in group),bundle.stat().st_size,sha(bundle),free())
def index():
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip()==H
    assert subprocess.check_output(['git','branch','--show-current'],cwd=R).decode().strip()=='research/m1-rep-9d2a'
    a={f.relative_to(R).as_posix()for f in [*light(),D/'SHA256SUMS']}
    z=subprocess.check_output(['git','ls-files','--stage','-z','--',X.relative_to(R).as_posix(),D.relative_to(R).as_posix()],cwd=R)
    b=set()
    for r in z.decode().split('\0'):
        if r:
            pre,n=r.split('\t');mode,h,stage=pre.split()
            assert mode=='100644'and stage=='0'and n in a
            raw=(R/n).read_bytes();assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==h
            b.add(n)
    assert a==b
    print('staged byte check',len(a),now(),free())
if __name__=='__main__':
    {'check':check,'seal':seal,'light':lambda:print(len(light())),'pack':pack,'index':index}[sys.argv[1]if len(sys.argv)>1 else 'check']()
