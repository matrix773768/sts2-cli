"""Windows admission checks and single-reader supervisor. No arbitrary process control."""
import ctypes as c, os, sys, shutil, json, subprocess, time, uuid
from pathlib import Path
from ctypes import wintypes as wt
G=10**9
S=c.c_size_t
D=wt.DWORD
H=wt.HANDLE
K=c.WinDLL('kernel32',use_last_error=True)
def win(name,result,*args):
    f=getattr(K,name);f.argtypes=args;f.restype=result
    return f
def ok(v):
    if not v:raise c.WinError(c.get_last_error())
    return v
class Perf(c.Structure):
    _fields_=[('cb',D)]+[(k,S)for k in 'used limit peak ram free cache kernel paged nonpaged page'.split()]+[('counts',D*3)]
class Memory(c.Structure):
    _fields_=[('cb',D),('faults',D),('sizes',S*8),('private',S)]
class Basic(c.Structure):
    _fields_=[('times',c.c_longlong*2),('flags',D),('low',S),('high',S),('active',D),('cpu',S),('priority',D),('sched',D)]
class Extended(c.Structure):
    _fields_=[('base',Basic),('io',c.c_ulonglong*6),('process',S),('job',S),('peak_proc',S),('peak_job',S)]
class Page(c.Structure):
    _fields_=[('next',D),('allocated',D),('used',D),('peak',D),('length',wt.WORD),('capacity',wt.WORD),('text',c.c_void_p)]
class Account(c.Structure):
    _fields_=[('time',c.c_longlong*4),('faults',D),('count',D),('active',D),('terminated',D)]
getperf=win('K32GetPerformanceInfo',wt.BOOL,c.POINTER(Perf),D)
getmem=win('K32GetProcessMemoryInfo',wt.BOOL,H,c.POINTER(Memory),D)
close=win('CloseHandle',wt.BOOL,H)
def private(handle=-1):
    m=Memory();m.cb=c.sizeof(m);ok(getmem(handle,c.byref(m),m.cb))
    return m.private
def pagefiles(scale):
    buf=c.create_string_buffer(65536);n=D()
    rc=c.windll.ntdll.NtQuerySystemInformation(18,buf,len(buf),c.byref(n))
    if rc or not 0<n.value<=len(buf):raise OSError('pagefile telemetry unavailable',rc)
    result=[];at=0
    while True:
        if at+c.sizeof(Page)>n.value:raise ValueError('invalid pagefile structure')
        row=Page.from_buffer(buf,at)
        if not row.text or not row.length or row.length%2 or not c.addressof(buf)<=row.text<=c.addressof(buf)+n.value-row.length:
            raise ValueError('invalid pagefile name')
        path=c.wstring_at(row.text,row.length//2).removeprefix('\\??\\')
        drive=Path(path).drive.upper()
        if len(drive)!=2 or drive[-1]!=':':raise ValueError('unmapped pagefile volume')
        result.append(dict(drive=drive,allocated=scale*row.allocated,used=scale*row.used,peak=scale*row.peak))
        if not row.next:return result
        at+=row.next
def drive(path):
    # Fail closed for a mounted volume whose root is not the drive letter.
    p=Path(path).resolve(strict=True);buf=c.create_unicode_buffer(512)
    ok(win('GetVolumePathNameW',wt.BOOL,wt.LPCWSTR,wt.LPWSTR,D)(str(p),buf,len(buf)))
    if buf.value.upper()!=p.anchor.upper() or len(p.drive)!=2:raise ValueError('unbudgeted mount')
    return p.drive.upper()
def sample(roots):
    p=Perf();ok(getperf(c.byref(p),c.sizeof(p)))
    pages=pagefiles(p.page)
    vols={drive(x)for x in [*roots,os.environ['SystemRoot'],os.environ['TEMP'],os.environ['TMP']]}
    vols.update(x['drive'] for x in pages)
    return dict(at=time.time(),ram=p.free*p.page,commit=p.used*p.page,limit=p.limit*p.page,pages=pages,
                volumes={v:shutil.disk_usage(v+'\\').free for v in sorted(vols)},parent=private())
def plan(volumes,ram,commit):
    """Five simultaneous byte reserves per volume: batch, review/seal, in-flight, temp, recovery."""
    return dict(volumes=volumes,ram=ram,commit=commit)
def decide(v,budget):
    valid=lambda x:type(x)is int and x>=0
    if not v or not v.get('volumes'):return 'UNKNOWN_HOLD'
    free=list(v['volumes'].values())
    if any(valid(f) and f<=72*G for f in free)or(valid(v.get('ram')) and v['ram']<=4*G):return 'STOP'
    if valid(v.get('commit')) and valid(v.get('limit'))and v['limit']and 100*v['commit']>=85*v['limit']:return 'STOP'
    if not all(map(valid,free+[v.get(k)for k in ('ram','commit','limit')]))or not v['limit']or not v.get('pages'):return 'UNKNOWN_HOLD'
    if not budget or set(budget['volumes'])!=set(v['volumes']):return 'UNKNOWN_HOLD'
    for pf in v['pages']:
        if pf.get('drive')not in v['volumes'] or not all(valid(pf.get(k))for k in ('allocated','used','peak')):return 'UNKNOWN_HOLD'
    if not all(valid(budget.get(k))for k in ('ram','commit')):return 'UNKNOWN_HOLD'
    for d,amounts in budget['volumes'].items():
        if len(amounts)!=5 or not all(map(valid,amounts)):return 'UNKNOWN_HOLD'
        if v['volumes'][d]-sum(amounts)<75*G:return 'HOLD'
    return 'HOLD' if v['ram']-budget['ram']<6*G or 100*(v['commit']+budget['commit'])>=80*v['limit']else 'GO'
class Job:
    """Unnamed job, created per run. No existing process may be attached."""
    def __init__(self,limit):
        self.handle=ok(win('CreateJobObjectW',H,c.c_void_p,wt.LPCWSTR)(None,None))
        try:
            info=Extended();info.base.flags=0x2000|0x200|0x08
            info.base.active=1;info.job=limit
            ok(win('SetInformationJobObject',wt.BOOL,H,D,c.c_void_p,D)(self.handle,9,c.byref(info),c.sizeof(info)))
        except BaseException:self.close();raise
    def gated(self,child):
        ok(win('AssignProcessToJobObject',wt.BOOL,H,H)(self.handle,int(child._handle)))
    def measure(self):
        info=Extended();a=Account()
        for key,item in [(9,info),(1,a)]:
            ok(win('QueryInformationJobObject',wt.BOOL,H,D,c.c_void_p,D,c.c_void_p)(self.handle,key,c.byref(item),c.sizeof(item),None))
        return dict(peak=info.peak_job,active=a.active,limit=info.job)
    def close(self):
        if self.handle:ok(close(self.handle));self.handle=None
class Watch:
    def __init__(self,roots,budget,log,probe=sample):
        self.roots=roots;self.budget=budget;self.log=log;self.probe=probe;self.minutes={};self.breached=False
    def check(self,phase,job=None,proc=None):
        try:
            v=self.probe(self.roots)
            v['job']=job.measure()if job else dict(active=0,peak=0)
            v['reader']=private(int(proc._handle))if proc and proc.poll()is None else 0
            v['tree_private']=v['parent']+v['reader']
            decision=decide(v,self.budget)
            self.breached|=min(v['volumes'].values())<70*G
            slot=self.minutes.setdefault(int(v['at']//60),dict(free={},ram=v['ram'],commit=0,peak=0,private=0))
            slot.update(ram=min(slot['ram'],v['ram']),commit=max(slot['commit'],v['commit']/v['limit']),
                        peak=max(slot['peak'],v['job']['peak']),private=max(slot['private'],v['tree_private']))
            for k,f in v['volumes'].items():slot['free'][k]=min(slot['free'].get(k,f),f)
        except Exception as exc:
            decision='UNKNOWN_HOLD';v=dict(at=time.time(),error=repr(exc))
        if phase!='tick'or decision!='GO':
            print(json.dumps(dict(phase=phase,decision=decision,snapshot=v,breach=self.breached,minutes=self.minutes)),file=self.log,flush=True)
        if decision!='GO' or self.breached:raise RuntimeError('no dispatch or publication: '+decision)
        return v
def supervise(source,expected,target,budget,ceiling=256*1024**2,probe=sample,interval=1):
    """Exactly one bounded reader. Stop or drain unpublished work on any non-GO."""
    source=Path(source).resolve(strict=True);target=Path(target)
    if not 0<interval<=1 or not budget or target.exists()or not 0<ceiling<=min(budget['ram'],budget['commit']):raise ValueError('target or budget')
    uid=uuid.uuid4().hex
    with target.with_name(uid+'.monitor.jsonl').open('x')as log:
        monitor=Watch([source,target.parent,Path(__file__)],budget,log,probe)
        monitor.check('start')
        job=Job(ceiling);worker=None
        try:
            worker=subprocess.Popen([sys.executable,'-I','-B','-X','utf8',str(Path(__file__).with_name('reader5.py')),str(source),expected],
                                    stdin=-1,stdout=-1,stderr=subprocess.DEVNULL)
            job.gated(worker)
            monitor.check('dispatch',job,worker)
            worker.stdin.write(b'GO\n');worker.stdin.close()
            while True:
                try:worker.wait(timeout=interval);break
                except subprocess.TimeoutExpired:monitor.check('tick',job,worker)
            if worker.returncode:raise ValueError('reader failed; unpublished')
            data=worker.stdout.read(2049)
            if len(data)>2048:raise ValueError('oversize response')
            summary=json.loads(data)
            if summary['sha256']!=expected:raise ValueError('source mismatch')
            end=monitor.check('end',job,worker)
            summary.update(peak=end['job']['peak'],monitor=uid)
            tmp=target.with_name(uid+'.part')
            with tmp.open('x')as f:
                json.dump(summary,f);f.flush();os.fsync(f.fileno())
            monitor.check('publish',job,worker)
            tmp.rename(target)
            return summary
        finally:
            job.close()
            if worker:
                if not worker.stdin.closed:worker.stdin.close()
                try:worker.wait(timeout=3)
                except subprocess.TimeoutExpired:worker.kill();worker.wait()
                worker.stdout.close()
