"""Read attributes only. Enumerate explicit project roots, never recurse through a reparse point.
Only new inventory rows are compressed. No source bytes are copied into the index.
"""
from domain5 import *
import ctypes as c,ctypes.wintypes as w,re,gzip,stat
from collections import Counter
from contextlib import contextmanager
from hashlib import sha256
from datetime import datetime

SCOPE=REPO.parent
DEST=JOB/"inventory"
WORKTREES=("sts2-cli","sts2-infra","sts2-infra3a","sts2-infra3b","sts2-rep","rep12h-night-work")
PAT=re.compile(r"^(?:CombatSolver-m1-[a-z][a-z0-9]*|core-(?:d1|d11|l0\d?)-[\w.-]+|engine|fw[1-5][ab]?-[\w.-]+|hk0-isolated-131d10a|infra3[abc]-[\w.-]+|rep[0-9][\da-z]*-[\w.-]+|storage-emergency-0|sts2-assets)$")
LEAF=re.compile(r"^(?:infra|p[01]-|rep\d|throughput-|outer-)[\w.-]+$")
IGNORE=("sts2-assets/experiment-logs/outer-replay-5","sts2-rep/experiments/outer-replay-5",
        "sts2-rep/docs/outer-replay-5-")
K=c.WinDLL("kernel32",use_last_error=True)
def api(name,restype,*args):
    f=getattr(K,name)
    f.argtypes=args
    f.restype=restype
    return f
get=api("CreateFileW",w.HANDLE,w.LPCWSTR,w.DWORD,w.DWORD,c.c_void_p,w.DWORD,w.DWORD,w.HANDLE)
info=api("GetFileInformationByHandle",w.BOOL,w.HANDLE,c.c_void_p)
ext=api("GetFileInformationByHandleEx",w.BOOL,w.HANDLE,c.c_int,c.c_void_p,w.DWORD)
close=api("CloseHandle",w.BOOL,w.HANDLE)
volume=api("GetVolumeInformationW",w.BOOL,w.LPCWSTR,w.LPWSTR,w.DWORD,c.c_void_p,c.c_void_p,c.c_void_p,w.LPWSTR,w.DWORD)
class Std(c.Structure):
    _fields_=[("allocation",c.c_longlong),("end",c.c_longlong),("links",w.DWORD),("pending",c.c_byte),("dir",c.c_byte)]


def disk():
    vol,flags=w.DWORD(),w.DWORD()
    fs=c.create_unicode_buffer(64)
    assert volume(SCOPE.anchor,None,0,c.byref(vol),None,c.byref(flags),fs,64)
    return dict(serial=f"{vol.value:08x}",fs=fs.value,flags=flags.value,block_clone=bool(flags.value&0x08000000))


def attrs(p):
    obj=get("\\\\?\\"+str(p),128,7,None,3,0x00200000,None)
    if obj==c.c_void_p(-1).value:
        raise c.WinError(c.get_last_error())
    try:
        h=(w.DWORD*13)()
        s=Std()
        if not info(obj,c.byref(h)) or not ext(obj,1,c.byref(s),c.sizeof(s)):
            raise c.WinError(c.get_last_error())
        if h[0]&0x400 or s.dir or s.pending or s.links!=h[10] or s.end!=((h[8]<<32)|h[9]):
            raise OSError("changed/reparse")
        return (f"{h[7]:08x}",f"{h[11]:08x}{h[12]:08x}",h[10],s.end,s.allocation,h[0],((h[6]<<32)+h[5]-116444736000000000)//10000000)
    finally:
        close(obj)


def scope():
    roots,omit,files=[],[],[]
    for f in sorted(SCOPE.iterdir()):
        a=f.lstat().st_file_attributes
        if a&1024:
            omit.append([f.name,"reparse"])
        elif a&16:
            if f.name in WORKTREES or PAT.fullmatch(f.name):
                roots.append(f.name)
            else:
                omit.append([f.name,"outside project allowlist"])
        elif LEAF.fullmatch(f.name):
            files.append(f.name)
        else:
            omit.append([f.name,"outside file allowlist"])
    assert set(WORKTREES)<=set(roots)
    assert ASSET.resolve()==SCOPE/"sts2-assets"
    return dict(root=str(SCOPE),volume=disk(),roots=roots,files=files,omit=omit,new=IGNORE,
                start=START.isoformat(),fields="relative_path volume_serial ntfs_file_id nlink logical allocation attributes mtime_s".split(),
                protected=["Git and active worktrees","RP0..4","official policy and core inputs","all model and recovery chains",
                           "SQLite transactions","unique source and proof","unverified paths"])


def walk(p,issues):
    try:
        with os.scandir(p) as it:
            entries=sorted(it,key=lambda f:f.name)
    except OSError as e:
        issues.append([str(p),str(e)])
        return
    for e in entries:
        path=Path(e.path)
        try:
            if e.stat(follow_symlinks=False).st_file_attributes&1024:
                issues.append([str(path),"reparse"])
                continue
            if e.name.startswith('outer-replay-5') and path.relative_to(SCOPE).as_posix().startswith(IGNORE):
                continue
            if e.is_dir(follow_symlinks=False):
                yield from walk(path,issues)
            else:
                yield path
        except OSError as ex:
            issues.append([str(path),str(ex)])


def scan():
    idle()
    gate(1600000000)
    DEST.mkdir(exist_ok=True)
    plan=DEST/"scope.json"
    if not plan.exists():
        save(plan,scope())
    sc=read(plan)
    assert sc["root"]==str(SCOPE) and sc["volume"]==disk()
    print(sc["volume"],len(sc["roots"]),len(sc["files"]),sc["omit"][:3],flush=True)
    touched=Counter()
    for root in ["top"]+sc["roots"]:
        leaf=DEST/(root+".jsonl.gz")
        receipt=DEST/(root+".done.json")
        if receipt.exists():
            assert sha(leaf)==read(receipt)["sha256"]
            continue
        assert not leaf.exists()
        gate(800000000)
        defects=[]
        if root=="top":
            it=(SCOPE/r for r in sc["files"])
        else:
            assert not (SCOPE/root).lstat().st_file_attributes&1024
            it=walk(SCOPE/root,defects)
        tmp=leaf.with_suffix(f".{time.time_ns()}.part")
        sums=Counter()
        start=time.time()
        with tmp.open("xb") as out,gzip.GzipFile(filename="",fileobj=out,mode="wb",compresslevel=1,mtime=0) as f:
            for path in it:
                rel=path.relative_to(SCOPE).as_posix()
                try:
                    v,i,n,l,b,a,t=attrs(path)
                except OSError as e:
                    defects.append([rel,str(e)])
                    continue
                f.write(orjson.dumps([rel,v,i,n,l,b,a,t])+b"\n")
                sums["logical"]+=l
                sums["allocated_before_link_dedup"]+=b
                sums["files"]+=1
                sums["linked"]+=int(n>1)
                sums["unusual"]+=int(bool(a&0x4a00))
                sums["newer"]+=int(t>=START.timestamp())
                if sums["files"]%10000==0:
                    gate(500000000)
        tmp.rename(leaf)
        save(receipt,dict(sha256=sha(leaf),root=root,start=start,end=time.time(),counts=dict(sums),gaps=defects))
        touched.update(sums)
        print(root,sums["files"],round(sums["logical"]/1e9,3),len(defects),round(time.time()-start,1),flush=True)
    save(DEST/"complete.json",dict(files={p.name:sha(p) for p in sorted(DEST.glob("*.done.json"))},
                                  scope=sha(plan),finished=now().isoformat()))
    print(touched,flush=True)


if __name__=="__main__":
    scan()
