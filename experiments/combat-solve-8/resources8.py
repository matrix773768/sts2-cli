"""Final resource inventory limited to the current SOLVE-8 run.
FileStandardInfo measures NTFS allocation. Count each physical identity once."""
from ctx8 import *
from pulse8 import peaks
from collections import Counter,defaultdict
import ctypes as c, ctypes.wintypes as w,stat
dll=c.WinDLL('kernel32',use_last_error=True)
def native(name,ty,*params):
    fn=getattr(dll,name);fn.restype=ty;fn.argtypes=params
    return fn
openinfo=native('CreateFileW',w.HANDLE,w.LPCWSTR,w.DWORD,w.DWORD,w.LPVOID,w.DWORD,w.DWORD,w.HANDLE)
getinfo=native('GetFileInformationByHandleEx',w.BOOL,w.HANDLE,c.c_int,w.LPVOID,w.DWORD)
release=native('CloseHandle',w.BOOL,w.HANDLE)
class Standard(c.Structure):
    _fields_=[('bytes',c.c_longlong),('end',c.c_longlong),('links',w.DWORD),('delete',c.c_ubyte),('directory',c.c_ubyte)]
class Identity(c.Structure):
    _fields_=[('serial',c.c_ulonglong),('uid',c.c_ubyte*16)]
def measure(p):
    h=openinfo(str(p),0x80,7,None,3,0x00200000,None)
    if h is None or h==w.HANDLE(-1).value:raise c.WinError(c.get_last_error())
    try:
        v=Standard();q=Identity()
        for code,t in [(1,v),(18,q)]:
            if not getinfo(h,code,c.byref(t),c.sizeof(t)):raise c.WinError(c.get_last_error())
        assert not (v.delete or v.directory)and v.bytes>=0 and v.end>=0 and v.links
        return (q.serial,bytes(q.uid)),v
    finally:assert release(h)
def inventory():
    groups=defaultdict(Counter);seen=set();total=Counter()
    for zone,src in [('current',Z),('experiments',H),('docs',D),('library',LIB)]:
        for folder,dirs,files in os.walk(src):
            for n in dirs+files:
                p=Path(folder)/n
                assert not p.lstat().st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT
            for n in files:
                p=Path(folder)/n
                key,v=measure(p);new=key not in seen;seen.add(key)
                x=dict(paths=1,ids=int(new),bytes=v.end,allocated=v.bytes*new,multilink=int(v.links>1))
                name=zone if zone!='current'else p.relative_to(src).parts[0]if p.parent!=src else 'root'
                groups[name].update(x)
                if zone=='current':total.update(x)
    return dict(total=total,groups=groups)
def run(mode):
    now=gate();stats=peaks();size=inventory();counts=Counter();bad=[];gaps=[]
    latest=max((Z/'monitor').glob('*.jsonl'))
    for p in sorted((Z/'monitor').glob('*.jsonl')):
        if p==latest:continue
        lines=[orjson.loads(r)for r in p.open('rb')]
        if not lines:bad.append(p.name);continue
        for y in lines[1:]:counts[y['phase']]+=1
        if lines[-1].get('phase')!='end':
            gaps.append(dict(name=p.name,at=lines[0].get('at'),last=lines[-1].get('phase'),args=lines[0].get('args')))
    times=sorted((Z/'control').glob('*.json'));complete=[read(p) for p in times]
    checkpoints=[r for r in complete if 'logical_bytes'in r]
    report=dict(scope='Pre-seal. Assets total excludes repo and subsequent packaging. Index and closed receipt follow this snapshot.',
        clock=watch.start,now=timestamp(),elapsed=elapsed(),remaining=36000-elapsed(),storage=watch.bill,
        current=now,limits=watch.budget,extremes=stats,dispatch=counts,partial=gaps,empty=bad,checkpoint_count=len(times),
        observed_logical_high=max(r['logical_bytes']for r in checkpoints),files=size,stage=mode,
        coverage='One initial access launch stopped before its dispatch log. A later timeout lacks final extrema. Subsequent dispatchers include interval and cancellation records. Delivery logs are outside the sealed scope.')
    print(timestamp(),size['total'],stats,len(gaps),bad,flush=True)
    print('largest',[(k,v['allocated'])for k,v in sorted(size['groups'].items(),key=lambda x:-x[1]['allocated'])[:14]])
    print('gaps',str(gaps)[:580],'observed',report['observed_logical_high'])
    assert not stats['alerts']
    if mode=='final':save(D/'RESOURCES.json',report)
    elif mode=='check':save('study/resources-pre.json',report)
    else:assert mode=='dry'
if __name__=='__main__':run(*sys.argv[1:])
