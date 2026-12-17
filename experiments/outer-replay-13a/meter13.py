"""Account for one standalone script, with no persistent workers."""
import sys, os, json, shutil, subprocess, time, ctypes, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'experiments/outer-replay-13a'
WORK=ROOT.parent/'sts2-assets/experiment-logs/outer-replay-13a/main'
def alloc():
    return sum((f.stat().st_size+4095)//4096*4096 for root in [OUT,WORK] for f in root.rglob('*') if f.is_file())
def meter():
    start=time.time()
    label,exe,*args=sys.argv[1:]
    assert label.isalnum() and not (WORK/'closed.json').exists() and Path.cwd()==ROOT
    assert start-time.mktime(time.strptime('2026-12-17 12:47:10','%Y-%m-%d %H:%M:%S'))<5400
    first=shutil.disk_usage(ROOT).free
    low=first
    hi=alloc()
    assert first>112_000_000_000 and hi<1_900_000_000
    run=WORK/'runs'
    run.mkdir(exist_ok=True)
    log=run/(label+'-'+str(time.time_ns())+'.json')
    for name in ['MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS']:os.environ[name]='1'
    os.environ['PYTHONUTF8']='1'
    with subprocess.Popen([exe,'-B',*args]) as proc:
        while proc.poll() is None:
            low=min(low,shutil.disk_usage(ROOT).free)
            hi=max(hi,alloc())
            if low<=110_000_000_000 or hi>=1_950_000_000:
                proc.terminate()
                proc.wait()
                break
            try:proc.wait(timeout=4)
            except subprocess.TimeoutExpired:pass
        words=(ctypes.c_uint64*4)()
        assert ctypes.windll.kernel32.GetProcessTimes(ctypes.c_void_p(int(proc._handle)),
            *[ctypes.byref(words,i*8) for i in range(4)])
        cpu=(words[2]+words[3])/1e7
        exitcode=proc.returncode
    row=dict(label=label,args=args,started=start,wall=time.time()-start,cpu=cpu,exit=exitcode,pid=proc.pid,
         lowest=min(low,shutil.disk_usage(ROOT).free),max_alloc=max(hi,alloc()),active_after=int(proc.poll() is None))
    with log.open('xb') as f:f.write(json.dumps(row).encode())
    print(label,'wall %.1fs cpu %.1fs'%(row['wall'],cpu),exitcode,flush=True)
    sys.exit(exitcode)
if __name__=='__main__':meter()
