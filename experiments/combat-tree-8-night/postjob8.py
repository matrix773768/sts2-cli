"""A separate, bounded report writer. No experiments, restore, native replay, or model evaluation."""
from post8 import *
import msvcrt
ALLOWED=['post8','book8','expose8','diverge8','journey8','freport8','conclusion8','statread8','decisions8','report8','summary8','tracecheck8','priorityaudit8','reversals8']
if sys.argv[1]=='reader':
    assert sys.argv[2]in ALLOWED and sys.stdin.buffer.readline()==b'GO\n'
    import runpy
    sys.argv=[str(HERE/(sys.argv[2]+'.py')),*sys.argv[3:]]
    runpy.run_path(sys.argv[0],run_name='__main__')
    sys.exit(0)
assert sys.argv[1]in ALLOWED
sys.path.insert(1,str(HERE.parent/'storage-5'))
import guard5 as g
with (OUT.parent/'writer.lock').open('r+b')as file:
    msvcrt.locking(file.fileno(),msvcrt.LK_NBLCK,1)
    cap=4_000_000_000
    job=g.Job(cap)
    try:
        b=g.Extended();b.base.flags=0x2200;b.job=cap
        g.ok(g.win('SetInformationJobObject',g.wt.BOOL,g.H,g.D,g.c.c_void_p,g.D)(job.handle,9,g.c.byref(b),g.c.sizeof(b)))
        env=check_light();at=time.time();free=env['free'];ram=env['ram'];start=now()
        child=subprocess.Popen([sys.executable,'-B','-u','-X','utf8',__file__,'reader',*sys.argv[1:]],stdin=-1)
        job.gated(child);child.stdin.write(b'GO\n');child.stdin.close()
        while child.poll()is None:
            e=check_light();free=min(free,e['free']);ram=min(ram,e['ram'])
            try:child.wait(.7)
            except subprocess.TimeoutExpired:pass
        rec=dict(args=sys.argv[1:],mode='report',start=start,at=at,remaining=remain(),elapsed=time.time()-at,free=free,ram=ram,result=child.returncode,**job.measure())
        write(OUT.parent/'jobs'/f'{time.time_ns()}.json',rec)
        print('report',rec['result'],round(rec['elapsed'],2),rec['peak'],rec['active'],free)
        assert not rec['active']
        sys.exit(child.returncode)
    finally:
        job.close();file.seek(0);msvcrt.locking(file.fileno(),msvcrt.LK_UNLCK,1)
