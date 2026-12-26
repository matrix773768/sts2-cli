"""Focused, read-only NTFS accounting. Output only to the private audit folder."""
import os, sys, json, gzip, ctypes as C, msvcrt, stat, shutil, hashlib, time
from pathlib import Path
from collections import Counter,defaultdict
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
HOME=REPO.parent
RUN=HOME/'storage-5/run01'
LOG=HOME/'sts2-assets/experiment-logs'
ROOT=LOG/'combat-math-2/run01'
def read(p):
    return json.loads(p.read_bytes())
def digest(p):
    h=hashlib.sha256()
    with p.open('rb')as f:
        for data in iter(lambda:f.read(524288),b''):h.update(data)
    return h.hexdigest()
def save(name,x):
    with (RUN/name).open('x',encoding='utf8')as f:json.dump(x,f,ensure_ascii=False,sort_keys=True,indent=1)
def children(root):
    assert root.resolve(strict=True)==root
    for p in [root,*root.parents]:assert not p.lstat().st_file_attributes&1024,p
    stack=[root]
    while stack:
        p=stack.pop()
        st=p.lstat()
        if st.st_file_attributes&1024:raise ValueError('reparse '+str(p))
        if stat.S_ISDIR(st.st_mode):stack.extend(p.iterdir())
        elif stat.S_ISREG(st.st_mode):yield p
        else:raise ValueError('special object')
class Std(C.Structure):
    _fields_=[('allocation',C.c_longlong),('size',C.c_longlong),('links',C.c_uint32),('deleting',C.c_ubyte),('directory',C.c_ubyte)]
kernel=C.WinDLL('kernel32',use_last_error=True)
def identity(p):
    with p.open('rb')as fp:
        st=p.stat();handle=C.c_void_p(msvcrt.get_osfhandle(fp.fileno()))
        info=Std()
        if not kernel.GetFileInformationByHandleEx(handle,1,C.byref(info),C.sizeof(info)):raise C.WinError(C.get_last_error())
        assert st.st_size==info.size and st.st_nlink==info.links and not info.deleting and not info.directory
        assert st.st_ino and not st.st_file_attributes&1024
        return dict(name=p.relative_to(HOME).as_posix(),volume=st.st_dev,id=str(st.st_ino),logical=info.size,allocated=info.allocation,
                    links=info.links,attributes=st.st_file_attributes,mtime=st.st_mtime_ns)
def scan(groups):
    records=[];stats={};seen=set()
    for name,roots in groups.items():
        z=Counter()
        for root in roots:
            for p in children(root):
                row=identity(p);records.append(row);key=row['volume'],row['id']
                z['logical']+=row['logical'];z['files']+=1
                z['multi']+=int(row['links']!=1);z['repeated']+=int(key in seen)
                z['sparse']+=bool(row['attributes']&512);z['compressed']+=bool(row['attributes']&2048)
                if key not in seen:z['allocated']+=row['allocated']
                seen.add(key)
        stats[name]=dict(z)
    return stats,sorted(records,key=lambda v:v['name'])
def math(stage):
    pkg=HOME/'CombatLab25';kit=pkg/'kit/COMBAT-MATH-2'
    src=REPO/'experiments/combat-math-2';doc=REPO/'docs/combat-math-2'
    assert sorted(p.name for p in ROOT.parent.iterdir())==['run01']
    refs=read(doc/'INITIAL.json')['source_and_binary_sha256']['kit']
    assert {p.relative_to(kit).as_posix():digest(p)for p in children(kit)}==refs
    m=read(src/'manifest.json');seal=read(ROOT/'closed.json')
    expected=set(seal['light'])|{'experiments/combat-math-2/manifest.json','docs/combat-math-2/SHA256SUMS.txt'}
    assert expected=={p.relative_to(REPO).as_posix()for root in (doc,src)for p in children(root)}
    z=pkg/'COMBAT-MATH-2-results.zip'
    stats,data=scan(dict(indexed=[ROOT],pinned_kit=[kit],code_docs=[src,doc],delivery=[z,z.with_suffix('.zip.sha256')]))
    assert stats['indexed']['files']==m['files_count']+2 and stats['indexed']['logical']==m['total_bytes']
    if stage=='after':
        with gzip.open(RUN/'before-objects.gz')as f:assert json.load(f)==data
    with gzip.open(RUN/(stage+'-objects.gz'),'xt')as f:json.dump(data,f,separators=(',',':'))
    snap=dict(stats=stats,free=shutil.disk_usage(HOME).free,volumes=sorted({v['volume']for v in data}),time=time.time())
    save(stage+'-physical.json',snap);print(snap)
def optimal():
    m=read(REPO/'experiments/combat-optimal-5/manifest.json')
    ref=m['files']['index'];p=HOME/'sts2-assets'/ref['path']
    assert p.stat().st_size==ref['size']and digest(p)==ref['sha256']
    totals=defaultdict(Counter);roles=Counter();n=0
    with gzip.open(p)as f:
        while row:=f.readline(65537):
            assert len(row)<=65536
            x=json.loads(row);n+=1
            assert x['path'].startswith(m['root']+'/')
            sub=x['path'][len(m['root'])+1:].split('/')[0]
            totals[sub][x['role']]+=x['size'];roles[x['role']]+=x['size']
    assert roles==dict(protected=m['protected'],rebuild=m['rebuildable'])
    assert n==m['files_count'] and sum(roles.values())+m['cache']+sum(x['size']for x in m['files'].values())==m['total_bytes']
    save('optimal-index.json',dict(count=n,roles=roles,groups=totals))
    print(n,roles,sorted(totals.items(),key=lambda x:-sum(x[1].values()))[:6])
if __name__=='__main__':
    assert __debug__ and RUN.resolve()==RUN
    for stage in sys.argv[1:]:
        if stage=='optimal':optimal()
        elif stage in ('before','after'):math(stage)
        elif stage=='cost':
            summary,_=scan(dict(private=[RUN],tools=[HERE],docs=[REPO/'docs/storage-5']))
            print(json.dumps(summary),sum(x['allocated']for x in summary.values()),shutil.disk_usage(HOME).free)
        else:raise ValueError(stage)
