"""Single sequential controller. Each task has its own AC, storage and immutable deadline watchdog."""
from pathlib import Path
import json,subprocess,sys,time,msvcrt,datetime
D=Path(__file__).resolve().parent
Z=D.parents[2]/'sts2-assets/experiment-logs/combat-self-improve-1/main'
GPU=D.parents[2]/'rep3e-build/venv/Scripts/python.exe'
def call(name,done=None):
    if done and (Z/done).is_file():return
    exe=str(GPU) if name.split()[0] in ('rp_fit_si','rp_gradient_si') else sys.executable
    at=datetime.datetime.now().astimezone()
    assert at<datetime.datetime.fromisoformat(json.loads((Z/'start.json').read_bytes())['deadline'])
    print(at.isoformat(),name,flush=True)
    subprocess.run([exe,'-B',str(D/'si.py'),*name.split()],check=True)
    if done:assert (Z/done).is_file()
def main():
    assert not (Z/'closed.json').exists()
    plan=json.loads((Z/'lock.json').read_bytes())['tier']
    call('rp_roots_si main','main/preflight.json')
    call('rp_domain_si','domain.json')
    call('rp_trip_si dev','dev/trips.json.gz')
    call('rp_review_si dev trips','dev/verified.json.gz')
    for i in range(1,plan['g']+1):
        p=f'main/g{i:02d}/';q=f'dev/g{i:02d}/'
        if (Z/q/'audit.json.gz').exists():continue
        call(f'rp_lock_si {i}')
        for task,receipt in [('play','played'),('cert','certified'),('fit','learn'),('gradient','gradient')]:
            call(f'rp_{task}_si main {i}',p+receipt+'.json')
        call(f'rp_arena_si dev {i}',q+'arena.json')
        call(f'rp_review_si dev {i}',q+'audit.json.gz')
    call('rp_freeze_si confirm','freeze.json')
    call('rp_trip_si confirm','confirm/trips.json.gz')
    call('rp_review_si confirm trips','confirm/verified.json.gz')
    call('rp_arena_si confirm','confirm/arena.json')
    call('rp_review_si confirm','confirm/audit.json.gz')
    call('rp_arena_si confirm reverse','confirm/reverse.json')
    call('rp_trip_si whole','whole/trips.json.gz')
    call('rp_review_si whole trips','whole/verified.json.gz')
    print('native and training pass ended',datetime.datetime.now().astimezone(),flush=True)
if __name__=='__main__':
    with (Z/'controller.lock').open('a+b') as h:
        h.seek(0);msvcrt.locking(h.fileno(),msvcrt.LK_NBLCK,1)
        main()
