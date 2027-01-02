"""Resident bounded Windows Job. Supervisor owns all descendants. Based on nightjob.py."""
from base13 import *
import ctypes as ct,msvcrt
from contextlib import contextmanager
@contextmanager
def writer():
    with (W/'writer.lock').open('a+b')as f:
        f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        try:yield
        finally:f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
def target(p):
    p.parent.mkdir(exist_ok=True,parents=True)
    assert W in p.resolve().parents and not p.exists()
    return p
import subprocess,importlib,traceback
from ctypes import wintypes as wt
def supervise(args):
    assert (E/(args[0]+'.py')).is_file() and args[0].endswith('13')
    guard(12000000)
    k=ct.WinDLL('kernel32',use_last_error=True)
    k.CreateJobObjectW.restype=wt.HANDLE
    k.AssignProcessToJobObject.argtypes=[wt.HANDLE,wt.HANDLE]
    k.SetInformationJobObject.argtypes=[wt.HANDLE,ct.c_int,ct.c_void_p,wt.DWORD]
    k.QueryInformationJobObject.argtypes=k.SetInformationJobObject.argtypes+[ct.c_void_p]
    k.CloseHandle.argtypes=[wt.HANDLE]
    job=k.CreateJobObjectW(None,None)
    assert job and ct.sizeof(ct.c_void_p)==8
    flags=ct.create_string_buffer(144);wt.DWORD.from_buffer(flags,16).value=0x2000
    assert k.SetInformationJobObject(job,9,ct.byref(flags),144),ct.get_last_error()
    p=subprocess.Popen([sys.executable,'-B','-u',__file__,'child',*args],stdin=-1,creationflags=subprocess.CREATE_NO_WINDOW)
    def info():
        b=ct.create_string_buffer(144)
        assert k.QueryInformationJobObject(job,8,b,96,None),ct.get_last_error()
        q=lambda i:ct.c_ulonglong.from_buffer(b,i).value
        s=stamp();s.update(cpu=(q(0)+q(8))*1e-7,processes=wt.DWORD.from_buffer(b,36).value,
            active=wt.DWORD.from_buffer(b,40).value,read=q(72),write=q(80),leader=p.pid)
        assert k.QueryInformationJobObject(job,9,b,144,None)
        s['peak']=q(136)
        return s
    log=target(W/'meter'/f'{args[0]}-{time.time_ns()}.jsonl')
    try:
        assert k.AssignProcessToJobObject(job,wt.HANDLE(p._handle)),ct.get_last_error()
        with log.open('xb')as f:
            p.stdin.write(b'begin\n');p.stdin.close()
            while True:
                d=info();done=p.poll()
                f.write(raw(dict(args=args,exit=done,**d))+b'\n');f.flush()
                if done is not None:
                    for _ in range(80):
                        if not info()['active']:break
                        time.sleep(.125)
                    end=info();f.write(raw(dict(args=args,exit=done,drained=True,**end))+b'\n')
                    print('drain',end,flush=True)
                    assert end['active']==0
                    return done
                if d['ac']!=1 or d['ram']<=4*GB or d['commit']>=.85 or d['free']<=72*GB:
                    raise RuntimeError(('resource stop',d))
                try:p.wait(timeout=1.5)
                except subprocess.TimeoutExpired:pass
    finally:
        if not p.stdin.closed:p.stdin.close()
        k.CloseHandle(job);p.wait(timeout=20)
if __name__=='__main__':
    if sys.argv[1]!='child':sys.exit(supervise(sys.argv[1:]))
    assert sys.stdin.readline().strip()=='begin'
    with writer():
        try:getattr(importlib.import_module(sys.argv[2]),sys.argv[3])(*sys.argv[4:])
        except BaseException:
            if not (W/'closed.json').exists():
                put(W/'errors'/f'{time.time_ns()}.txt',(repr(sys.argv)+'\n'+traceback.format_exc()).encode('utf8'))
            raise
