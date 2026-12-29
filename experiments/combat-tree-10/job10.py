"""One writer and one Windows job object for the entire stage, including native children."""
from local10 import *
import msvcrt
if sys.argv[1]=='worker':
    assert sys.stdin.buffer.readline()==b'GO\n'
    cmd=HOME/(sys.argv[2]+'.py')
    assert cmd.is_file() and sys.argv[2].isidentifier() and cmd.name!='job10.py'
    import runpy
    sys.argv=[str(cmd),*sys.argv[3:]]
    runpy.run_path(str(cmd),run_name='__main__')
    sys.exit(0)
sys.path.insert(1,str(HERE.parent/'storage-5'))
import guard5 as g
assert guard()['free']>=75*10**9
OUT.parent.mkdir(exist_ok=True)
assert OUT.parent.resolve()==OUT.parent
lane={'take10':'intake','build10':'build','compat10':'compat','reference10':'reference'}.get(sys.argv[1],'lab')
if sys.argv[1]=='dose10':
    assert sys.argv[3].isidentifier()
    lane='dev-'+sys.argv[3]
if sys.argv[1]=='panels10' and sys.argv[2] in ('both','legacy','fresh'):
    assert sys.argv[3] in ('P','T')
    lane='panel-'+sys.argv[3]
with (OUT.parent/(lane+'.lock')).open('a+b')as file:
    file.seek(0);msvcrt.locking(file.fileno(),msvcrt.LK_NBLCK,1)
    cap=4_000_000_000 if lane=='intake' else 6_000_000_000
    j=g.Job(cap)
    try:
        v=g.Extended();v.base.flags=0x2200;v.job=cap
        g.ok(g.win('SetInformationJobObject',g.wt.BOOL,g.H,g.D,g.c.c_void_p,g.D)(j.handle,9,g.c.byref(v),g.c.sizeof(v)))
        at=time.time();z=guard();free=z['free'];ram=z['ram'];started=now()
        proc=subprocess.Popen([sys.executable,'-B','-u','-X','utf8',__file__,'worker',*sys.argv[1:]],stdin=-1)
        j.gated(proc);proc.stdin.write(b'GO\n');proc.stdin.close()
        while proc.poll()is None:
            z=guard();free=min(free,z['free']);ram=min(ram,z['ram'])
            try:proc.wait(.7)
            except subprocess.TimeoutExpired:pass
        rec=dict(args=sys.argv[1:],start=started,at=at,remaining=None,elapsed=time.time()-at,free=free,ram=ram,result=proc.returncode,**j.measure())
        write(OUT.parent/'jobs'/f'{time.time_ns()}.json',rec)
        print('job',rec['result'],round(rec['elapsed'],2),rec['peak'],rec['active'],free)
        assert not rec['active']
        sys.exit(proc.returncode)
    finally:
        j.close()
        file.seek(0);msvcrt.locking(file.fileno(),msvcrt.LK_UNLCK,1)


