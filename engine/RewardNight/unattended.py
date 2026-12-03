"""One local handoff for an interrupted client session, bounded by the existing experiment deadline."""
import msvcrt
import subprocess
from night_inputs import *

def free_writer():
    try:
        with (MODEL/"writer.lock").open("r+b") as f:
            msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
            msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
        return True
    except OSError:return False

def main():
    cutoff=deadline("deadline");train_stop=deadline("train_stop")
    cuda=REPO.parent/"rep3e-build/venv/Scripts/python.exe"
    started=set()
    def spawn(key,cmd):
        if key in started:return
        with (LOG/f"handoff-{key}.log").open("ab") as stream:
            subprocess.Popen(cmd,stdout=stream,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
        started.add(key)
    save(LOG/"handoff-ready.json",dict(pid=os.getpid(),time=time.time(),training_stop=train_stop,deadline=cutoff))
    while time.time()<cutoff-40:
        t=time.time()
        if (LOG/"confirmed.json").exists():return
        supervised=LOG/"supervisor.json"
        if not supervised.exists() and t<train_stop-90:
            if t-(LOG/"train.log").stat().st_mtime>95 and free_writer():
                spawn("resume",[str(cuda),str(HERE/"recover_io.py"),"supervise"])
        elif not supervised.exists() and t>=train_stop and free_writer():
            if (LOG/"training-end.json").exists():save(supervised,dict(exit=0,stopped=t))
        if supervised.exists():
            if read(supervised)["exit"] and not (LOG/"authorize-final.json").exists():return
            files=[supervised]
            files.extend((LOG/n) for n in ("seal_final.log","sealed.json","confirm.log","ledger.log","archive_results.log") if (LOG/n).exists())
            for n in ("final","full-replication"):files.extend((LOG/n).glob("*.gz"))
            if t-max(f.stat().st_mtime for f in files)>150 and t<cutoff-180:
                spawn("evaluation",[sys.executable,str(HERE/"postrun.py")])
        time.sleep(15)
if __name__=="__main__":main()
