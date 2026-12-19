"""Deadline supervisor. Own one job tree only, require a ready signal before launch."""
from base_or import *
from ctypes import wintypes as w
import subprocess,runpy
def supervise(args):
    guard()
    dll=ctypes.WinDLL('kernel32',use_last_error=True)
    dll.CreateJobObjectW.restype=w.HANDLE
    dll.AssignProcessToJobObject.argtypes=[w.HANDLE,w.HANDLE]
    dll.SetInformationJobObject.argtypes=[w.HANDLE,ctypes.c_int,ctypes.c_void_p,w.DWORD]
    dll.CloseHandle.argtypes=[w.HANDLE]
    job=dll.CreateJobObjectW(None,None)
    assert job and ctypes.sizeof(ctypes.c_void_p)==8
    # JOBOBJECT_EXTENDED_LIMIT_INFORMATION, BasicLimitInformation.LimitFlags on Win64.
    flags=ctypes.create_string_buffer(144)
    w.DWORD.from_buffer(flags,16).value=0x2000
    assert dll.SetInformationJobObject(job,9,ctypes.byref(flags),144),ctypes.get_last_error()
    proc=subprocess.Popen([sys.executable,'-X','utf8','-B',__file__,'child',*args],stdin=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
    log=U/'telemetry'/f'{args[0]}-{time.time_ns()}.jsonl'
    log.parent.mkdir(exist_ok=True)
    try:
        assert dll.AssignProcessToJobObject(job,w.HANDLE(proc._handle)),ctypes.get_last_error()
        proc.stdin.write(b'begin\n')
        proc.stdin.close()
        with log.open('xb') as f:
            while True:
                free=shutil.disk_usage(U).free
                power=(ctypes.c_ubyte*12)()
                assert dll.GetSystemPowerStatus(ctypes.byref(power))
                memory=(ctypes.c_ulonglong*8)()
                memory[0]=64
                assert dll.GlobalMemoryStatusEx(ctypes.byref(memory))
                f.write(orjson.dumps([elapsed(),free,power[0],memory[2],proc.pid,args])+b'\n')
                f.flush()
                if remaining()<910 or free<104e9 or power[0]!=1:
                    if not (U/'stop').exists():put(U/'stop',dict(t=elapsed(),free=free,ac=power[0]))
                    if remaining()<830 or free<101e9:raise TimeoutError('controlled job drain deadline')
                try:return proc.wait(timeout=5)
                except subprocess.TimeoutExpired:pass
    finally:
        if not proc.stdin.closed:proc.stdin.close()
        dll.CloseHandle(job)
        proc.wait(timeout=15)
if __name__=='__main__':
    if sys.argv[1]=='child':
        assert sys.stdin.readline().strip()=='begin'
        sys.argv=sys.argv[2:]
        assert sys.argv[0] in ['batch_or','history_or','fit_or','prepare_or']
        import importlib
        importlib.import_module(sys.argv[0]).main()
    else:sys.exit(supervise(sys.argv[1:]))
