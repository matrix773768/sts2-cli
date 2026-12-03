"""Kill an isolated writer and its real native worker during a checkpoint copy."""
import ctypes
import subprocess
from ctypes import wintypes
from night_inputs import *
from control import bounded

def child(folder):
    with subprocess.Popen([str(EXE),"worker",str(REPO/"experiments"),str(folder)],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as worker:
        save(folder/"pids.json",dict(writer=os.getpid(),native=worker.pid))
        with (MODEL/"restored-pilot/latest.pt").open("rb") as original,(folder/"next.writing").open("wb") as dest:
            for block in iter(lambda:original.read(65536),b""):
                dest.write(block);dest.flush();time.sleep(.065)
        os.replace(folder/"next.writing",folder/"latest.pt")
        worker.stdin.close()

def exited(pid):
    k=ctypes.WinDLL("kernel32",use_last_error=True);k.OpenProcess.restype=wintypes.HANDLE
    h=k.OpenProcess(0x100000,False,pid)
    if not h:
        if ctypes.get_last_error()!=87:raise ctypes.WinError(ctypes.get_last_error())
        return True
    try:return k.WaitForSingleObject(wintypes.HANDLE(h),0)==0
    finally:k.CloseHandle(wintypes.HANDLE(h))

def verify():
    src=MODEL/"pilot"
    with tempfile.TemporaryDirectory(dir=LOG) as tmp:
        folder=Path(tmp)
        for name in ("latest.pt","capacity.bin","capacity.json"):copyfile(src/name,folder/name)
        before=assets.sha(folder/"latest.pt");start=time.time()
        rc=bounded([sys.executable,str(HERE/"shutdown_check.py"),str(folder)],start+3,LOG/"shutdown-test.log")
        elapsed=time.time()-start
        pids=read(folder/"pids.json");partial=(folder/"next.writing").stat().st_size
        assert 0<partial<(MODEL/"restored-pilot/latest.pt").stat().st_size and assets.sha(folder/"latest.pt")==before
        assert all(exited(pid) for pid in pids.values()) and rc==124
        save(LOG/"shutdown-proof.json",dict(code=rc,old_checkpoint=before,partial_bytes=partial,processes=pids,
                writer_and_native_exited=True,elapsed=elapsed,timeout=3))
if __name__=="__main__":
    if len(sys.argv)>1:child(Path(sys.argv[1]))
    else:verify()
