"""A nested Windows job, offline. Shared night deadline; volume and closure checks throughout."""
from tnenv import *
if sys.argv[1]=='worker':
    assert sys.stdin.buffer.readline()==b'GO\n'
    f=HOME/(sys.argv[2]+'.py')
    assert f.is_file() and sys.argv[2].isidentifier() and sys.argv[2]!='job'
    sys.exit(subprocess.call([sys.executable,'-B','-u','-X','utf8',f,*sys.argv[3:]],cwd=ROOT))
guard()
end=get("start.json")["end"]
assert time.time() < end-120 and not (OUT/"hold").exists()
sys.path.insert(1,str(HOME.parent/'storage-5'))
import guard5 as g
j=g.Job(8*g.G)
try:
    v=g.Extended()
    v.base.flags=0x2200
    v.job=8*g.G
    g.ok(g.win('SetInformationJobObject',g.wt.BOOL,g.H,g.D,g.c.c_void_p,g.D)(j.handle,9,g.c.byref(v),g.c.sizeof(v)))
    at=time.time()
    free=watch()
    proc=subprocess.Popen([sys.executable,'-B','-u','-X','utf8',__file__,'worker',*sys.argv[1:]],stdin=-1)
    j.gated(proc)
    proc.stdin.write(b'GO\n')
    proc.stdin.close()
    while proc.poll() is None:
        free=min(free,watch())
        if time.time()>end-90 or free<100e9 or (OUT/'hold').exists() or (OUT/'closed.json').exists(): raise RuntimeError('hold')
        try:proc.wait(.7)
        except subprocess.TimeoutExpired:pass
    rec=dict(args=sys.argv[1:],at=at,elapsed=time.time()-at,free=free,result=proc.returncode,**j.measure())
    save(f'jobs/{time.time_ns()}.json',rec)
    print('job',rec['active'],round(rec['elapsed'],2),rec['peak'],free)
    assert not rec['active']
    sys.exit(proc.returncode)
finally:j.close()
