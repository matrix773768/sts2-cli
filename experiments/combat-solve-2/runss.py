"""One active Windows job tree. Inherit job and wait for admission before imports."""
import sys,time,runpy,subprocess
from pathlib import Path
home=Path(__file__).resolve().parent
sys.path.append(str(home.parent/'storage-5'))
from guard5 import *
sys.path.pop()
root=home.parents[2]/'sts2-assets/experiment-logs/combat-solve-2/run01'
budget=plan({'C:':[300,200,100,300,200]},4*G,4*G)
budget['volumes']['C:']=[v*1000000 for v in budget['volumes']['C:']]
class Tree(Job):
    def __init__(self):
        self.handle=ok(win('CreateJobObjectW',H,c.c_void_p,wt.LPCWSTR)(None,None))
        info=Extended();info.base.flags=0x2200;info.job=3*G
        ok(win('SetInformationJobObject',wt.BOOL,H,D,c.c_void_p,D)(self.handle,9,c.byref(info),c.sizeof(info)))
def gate():
    v=sample([root,home])
    if decide(v,budget)!='GO':raise RuntimeError('hold')
    return v
def run(args):
    assert not (root/'closed.json').exists()
    directory=root/'monitor';directory.mkdir(parents=True,exist_ok=True)
    with (directory/f'{time.time_ns()}-{args[0]}.jsonl').open('x')as log:
        print(json.dumps(dict(args=args,budget=budget)),file=log)
        w=Watch([root,home],budget,log);w.check('start')
        job=Tree();p=None
        try:
            p=subprocess.Popen([sys.executable,'-B','-u','-X','utf8',__file__,'worker',*args],stdin=-1)
            job.gated(p);w.check('dispatch',job,p);p.stdin.write(b'GO\n');p.stdin.close()
            while True:
                try:p.wait(timeout=.9);break
                except subprocess.TimeoutExpired:w.check('tick',job)
            end=w.check('end',job)
            print('end',p.returncode,end['job']['peak'],min(end['volumes'].values()))
            if p.returncode:sys.exit(p.returncode)
        finally:
            job.close()
            if p and not p.stdin.closed:p.stdin.close()
if __name__=='__main__':
    if sys.argv[1]=='worker':
        assert sys.stdin.buffer.readline()==b'GO\n'
        sys.argv=sys.argv[2:];script=home/(sys.argv[0]+'.py')
        assert script.resolve().parent==home
        runpy.run_path(str(script),run_name='__main__')
    else:run(sys.argv[1:])
