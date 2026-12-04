"""Run queued research commands inside a single low-priority, absolute-time-limited job tree."""
from paths import *
import ctypes as ct, subprocess, traceback
from ctypes import wintypes as wt
sys.path.insert(0,str(HERE.parent/"ComboNight"))
import quiet_mode as quiet
from training_manager import windows as win
queue=LOG/"queue"
queue.mkdir(exist_ok=True)
def host():
    quiet.OUT=OUT
    live={}
    with quiet.envelope("compute-envelope"):
        try:
            while time.time()<END-50 and not (LOG/"stop").exists():
                for file in sorted(queue.glob("*.job")):
                    if file in live or file.with_suffix(".done").exists(): continue
                    args=read(file); cm=win.process_tree();job=cm.__enter__()
                    f=(LOG/(file.stem+".log")).open("ab",buffering=0)
                    proc=subprocess.Popen([sys.executable,"-X","utf8",str(HERE/args[0]),*args[1:]],stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW|4,env=dict(os.environ,CARGO_BUILD_JOBS="1",OMP_NUM_THREADS="1",MKL_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",PYTHONUNBUFFERED="1",PYTHONUTF8="1"))
                    live[file]=(proc,job,cm,f,time.time())
                    win.attach(job,proc.pid)
                    assert ct.windll.ntdll.NtResumeProcess(wt.HANDLE(int(proc._handle)))==0
                for file,(proc,job,cm,f,start) in list(live.items()):
                    if proc.poll() is None:continue
                    stats=win.JobAccounting();win.checked(win.query_job(job,1,ct.byref(stats),ct.sizeof(stats),None))
                    win.drain(job);cm.__exit__(None,None,None);f.close()
                    write(file.with_suffix(".done"),dict(start=start,end=time.time(),exit=proc.returncode,cpu_s=sum(stats.times[:2])/1e7,args=read(file)))
                    del live[file]
                time.sleep(.5)
        finally:
            for file,(proc,job,cm,f,start) in live.items():
                win.drain(job);proc.wait();cm.__exit__(None,None,None);f.close()
                write(file.with_suffix(".done"),dict(start=start,end=time.time(),exit=proc.returncode,interrupted=True))
            write(OUT/"shutdown.json",dict(epoch=time.time(),deadline=END,drained=True,interrupted=[f.stem for f in live]))
if __name__=="__main__":
    if sys.argv[1]=="run": host()
    elif sys.argv[1]=="stop": (LOG/"stop").touch()
    else:
        job=queue/(sys.argv[1]+".job")
        if job.exists(): raise FileExistsError(job)
        write(job,sys.argv[2:])

