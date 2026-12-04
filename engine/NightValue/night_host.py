"""Windows Job supervisor with absolute phase bounds and auditable shutdown."""

import ctypes as ct
from ctypes import wintypes as wt
import os
import subprocess
import sys
import time

from contract import ARCHIVE, CONFIRM, END, HERE, OUT, RAW, REPO, write

sys.path.insert(1,str(REPO/'tools'))
from training_manager import windows as win


def accounting(job=None):
    a=win.JobAccounting()
    win.checked(win.query_job(job,1,ct.byref(a),ct.sizeof(a),None))
    return a


def cpu():
    return sum(accounting().times[:2])/1e7


cpu_seconds=cpu


def run(phase,args):
    assert phase in {'build','h0','reveal','future_probe','value','evaluate','campaign','report'}
    mode=args[0] if args else ''
    if phase=='campaign':
        limit=END-15
    elif phase=='report':
        limit=END-30
    elif phase=='evaluate' and mode in ('hold','acts','seal'):
        limit=ARCHIVE
    else:
        limit=CONFIRM
    start=time.time()
    if start>=limit:raise RuntimeError('Absolute phase limit reached')
    RAW.mkdir(parents=True,exist_ok=True)
    log=RAW/f'{phase}-{time.time_ns()}.log'
    env=dict(os.environ,OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',PYTHONUTF8='1')
    env.pop('REP12B_QUIET',None)
    samples=[]
    with win.process_tree() as job,log.open('wb',buffering=0) as stream:
        p=subprocess.Popen([sys.executable,'-u',HERE/(phase+'.py'),*args],cwd=REPO,env=env,
            stdout=stream,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW|4)
        try:
            win.attach(job,p.pid)
            ident=win.process_identity(p.pid)
            assert ct.windll.ntdll.NtResumeProcess(wt.HANDLE(int(p._handle)))==0
            while p.poll() is None and time.time()<limit:
                stat=accounting(job)
                samples.append(dict(time=time.time(),cpu=sum(stat.times[:2])/1e7,active=stat.active,
                                    **win.resources(REPO,gpu=True)))
                try:
                    write(OUT/('live-'+log.stem+'.json'),dict(phase=phase,args=args,pid=ident,limit=limit,
                         sample=samples[-1],log=log.name))
                except PermissionError:
                    pass
                try:p.wait(timeout=max(.1,min(25,limit-time.time())))
                except subprocess.TimeoutExpired:pass
        finally:
            forced=p.poll() is None
            usage=sum(accounting(job).times[:2])/1e7
            win.drain(job)
            p.wait()
            remaining=accounting(job).active
    write(OUT/(log.stem+'.json'),dict(phase=phase,args=args,start=start,end=time.time(),cpu=usage,
        limit=limit,forced=forced,exit=p.returncode,remaining=remaining,drained=remaining==0,
        pid=ident,log=log.name,sensors=samples))
    live=OUT/('live-'+log.stem+'.json')
    if live.exists():live.unlink()
    return p.returncode


if __name__=='__main__':
    raise SystemExit(run(sys.argv[1],sys.argv[2:]))
