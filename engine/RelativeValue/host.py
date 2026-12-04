"""Own all workers in a Windows Job until the absolute deadline."""

import os
import subprocess
import sys
import time
from ctypes import byref, sizeof, windll, wintypes

from rg_contract import END, HERE, OUT, RAW, REPO, RESERVE, write

sys.path.insert(1, str(REPO / 'tools'))
from training_manager import windows as win


def cpu_seconds(job=None):
    accounting = win.JobAccounting()
    win.checked(win.query_job(job, 1, byref(accounting), sizeof(accounting), None))
    return sum(accounting.times[:2]) / 1e7


def run(name, args):
    assert name in {'build','produce','encode','fit','evaluate','report'}
    begin = time.time()
    deadline = END - 45 if name == 'report' else RESERVE
    if begin >= deadline: raise RuntimeError('REP-12G phase deadline reached')
    RAW.mkdir(parents=True, exist_ok=True)
    log = RAW / f'{name}-{time.time_ns()}.log'
    env = dict(os.environ, OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', PYTHONUTF8='1')
    env.pop('REP12B_QUIET', None)
    samples = []
    with win.process_tree() as job, log.open('wb',buffering=0) as stream:
        proc = subprocess.Popen([sys.executable,'-u',HERE/(name+'.py'),*args],cwd=REPO,env=env,
             stdout=stream,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW | 4)
        try:
            win.attach(job,proc.pid)
            assert windll.ntdll.NtResumeProcess(wintypes.HANDLE(int(proc._handle))) == 0
            while proc.poll() is None and time.time() < deadline:
                samples.append(dict(at=time.time(),**win.resources(REPO,gpu=True)))
                try:
                    proc.wait(timeout=max(.1,min(20,deadline-time.time())))
                except subprocess.TimeoutExpired:
                    pass
        finally:
            cpu=cpu_seconds(job)
            forced=proc.poll() is None
            win.drain(job)
            proc.wait()
    write(OUT/(log.stem+'.json'),dict(phase=name,begin=begin,end=time.time(),deadline=deadline,cpu=cpu,drained=True,
        pid=proc.pid,exit=proc.returncode,forced=forced,sensors=samples,args=args,log=log.name))
    if proc.returncode: raise SystemExit(1)


if __name__=='__main__':
    run(sys.argv[1],sys.argv[2:])
