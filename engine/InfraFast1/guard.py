"""Start suspended inside a kill-on-close Job. Record actual tree accounting after drain."""
import ctypes as ct
from ctypes import wintypes as wt
from datetime import datetime
import os
import subprocess
import sys
import time
import threading

from fast1_paths import HERE, OUT, RAW, REPO, save

sys.path.insert(0, str(REPO / 'tools'))
from training_manager import windows as win


def account(job=None):
    stats = win.JobAccounting()
    win.checked(win.query_job(job, 1, ct.byref(stats), ct.sizeof(stats), None))
    return stats


def cpu(job=None):
    return sum(account(job).times[:2]) / 1e7


def peak(job=None):
    limits = win.ExtendedLimits()
    win.checked(win.query_job(job, 9, ct.byref(limits), ct.sizeof(limits), None))
    return limits.memory[3] / 2**20


def supervise(module, args):
    if (OUT/'archive.json').exists():
        raise FileExistsError('Archived run. Set FAST1_RUN to a new reproduction ID.')
    deadline = datetime.fromisoformat(os.environ['FAST1_DEADLINE'])
    if deadline.tzinfo is None:
        raise ValueError('Timezone required')
    end = deadline.timestamp()
    if time.time() >= end:
        raise TimeoutError('Absolute deadline passed')
    RAW.mkdir(parents=True, exist_ok=True)
    token = f'{module}-{time.time_ns()}'
    log = RAW / (token + '.log')
    env = dict(os.environ, PYTHONUTF8='1', OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1')
    start = time.time()
    samples = []
    with win.process_tree() as job, log.open('xb') as stream:
        stop_watch = threading.Event()
        deadline_fired = threading.Event()
        def enforce_deadline():
            while not stop_watch.is_set():
                remaining = end-time.time()
                if remaining<=0:
                    deadline_fired.set()
                    win.checked(win.terminate_job(job,124))
                    return
                stop_watch.wait(min(1,remaining))
        watcher = threading.Thread(target=enforce_deadline)
        proc = subprocess.Popen([sys.executable, '-u', HERE / (module+'.py'), *args], env=env, cwd=REPO,
                                stdout=stream, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW | 4)
        identity = win.process_identity(proc.pid)
        try:
            win.attach(job, proc.pid)
            watcher.start()
            assert ct.windll.ntdll.NtResumeProcess(wt.HANDLE(int(proc._handle))) == 0
            while proc.poll() is None and time.time() < end:
                samples.append(dict(epoch=time.time(), system_cpu=win.cpu_times(), job_cpu=cpu(job),
                                    peak_mb=peak(job), **win.resources(REPO, gpu=True)))
                try:
                    proc.wait(timeout=min(3, max(.01, end-time.time())))
                except subprocess.TimeoutExpired:
                    pass
        finally:
            stop_watch.set()
            if watcher.ident is not None:
                watcher.join()
            before_drain = account(job).active
            forced = proc.poll() is None or deadline_fired.is_set()
            if forced:
                proc.kill()
            win.drain(job)
            proc.wait()
            remaining = account(job).active
            save(OUT / 'jobs' / (token+'.json'), dict(module=module, args=args, start=start, stop=time.time(),
                 deadline=end, pid=proc.pid, exit=proc.returncode, forced=forced, active_after=remaining,
                 cpu=cpu(job), peak_mb=peak(job), samples=samples, log=log.relative_to(RAW).as_posix(),
                 process_identity=identity,active_before_drain=before_drain,deadline_fired=deadline_fired.is_set()))
            assert remaining == 0
    if proc.returncode:
        print(log.read_text(encoding='utf8', errors='replace')[-4000:])
    return proc.returncode


if __name__ == '__main__':
    raise SystemExit(supervise(sys.argv[1], sys.argv[2:]))
