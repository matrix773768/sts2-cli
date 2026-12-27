"""Local single-job dispatcher. Every child waits for Windows Job attachment."""
from pathlib import Path
import sys,os,subprocess,time,json,msvcrt,hashlib,datetime
here=Path(__file__).resolve().parent
repo=here.parents[1]
sys.path.append(str(here.parent/'storage-5'))
import guard5 as g
sys.path.pop()
base=repo.parent
storage=base/'storage-7/run01'
assets=base/'sts2-assets'
root=assets/'experiment-logs/combat-solve-8/run01'
kit=base/'CombatLab25/kit/COMBAT-SOLVE-8-NIGHT'
start=json.loads((storage/'start.json').read_bytes())
assert start['start']==1798300440 and start['mono']==1085583.78
assert assets==Path(os.getenv('STS2_ASSET_ROOT') or assets).resolve(strict=True)
bill=json.loads((repo/'experiments/storage-7/receipt.json').read_bytes())
assert bill['seal']==hashlib.sha256((storage/'closed.json').read_bytes()).hexdigest()
assert bill['net']==38728828248 and bill['decision']=='low-footprint'
roots=[root,assets,repo,kit,base/'infra3a-tools']
budget=g.plan({'C:':[420000000,280000000,250000000,850000000,200000000]},4*g.G,4*g.G)
def elapsed():return max(time.time()-start['start'],time.monotonic()-start['mono'])
def timestamp():return datetime.datetime.now().astimezone().isoformat(timespec='seconds')
def gate():
    v=g.sample(roots)
    if g.decide(v,budget)!='GO' or elapsed()>=35910:raise RuntimeError('hold')
    return v
class Tree(g.Job):
    def __init__(self):
        super().__init__(3*g.G)
        info=g.Extended();info.base.flags=0x2200;info.job=3*g.G
        g.ok(g.win('SetInformationJobObject',g.wt.BOOL,g.H,g.D,g.c.c_void_p,g.D)(self.handle,9,g.c.byref(info),g.c.sizeof(info)))
def run(seconds,args):
    assert __debug__ and not (root/'closed.json').exists() and root.resolve(strict=True)==root
    until=min(elapsed()+seconds,35800)
    assert seconds>0 and elapsed()+1<until and args[0].isidentifier()
    path=root/'monitor'/f'{time.time_ns()}-{args[0]}.jsonl'
    with (root/'control/busy').open('ab')as mutex,path.open('x',encoding='utf8')as log:
        mutex.seek(0);msvcrt.locking(mutex.fileno(),msvcrt.LK_NBLCK,1)
        print(json.dumps(dict(args=args,budget=budget,until=until,at=timestamp(),start=elapsed())),file=log)
        w=g.Watch(roots,budget,log);w.check('start');p=None
        job=Tree()
        try:
            p=subprocess.Popen([sys.executable,'-B','-u','-X','utf8',__file__,'worker',*args],stdin=-1)
            job.gated(p);w.check('dispatch',job,p);p.stdin.write(b'GO\n');p.stdin.close()
            checkpoint=time.monotonic()+20
            while True:
                if elapsed()>=until or (root/'control/hold').exists():
                    w.check('cancel',job,p)
                    raise TimeoutError(args)
                try:p.wait(timeout=.68);break
                except subprocess.TimeoutExpired:
                    if time.monotonic()>=checkpoint:
                        w.check('interval',job,p)
                        checkpoint=time.monotonic()+20
                    else:w.check('tick',job,p)
            v=w.check('end',job)
            print('exit',p.returncode,timestamp(),v['job']['peak'],min(v['volumes'].values()),flush=True)
            if p.returncode:sys.exit(p.returncode)
        finally:
            job.close()
            if p and not p.stdin.closed:p.stdin.close()
def launch(args):
    targets=dict(access='panel-access-1/access.py',test_access='panel-access-1/test_access.py',
                 review7='combat-solve-7/review7.py',sealed7='combat-solve-7/sealed7.py')
    f=here.parent/targets[args[0]] if args[0]in targets else kit/'history.py' if args[0]=='history' else here/(args[0]+'.py')
    if args[0]in targets:assert args[1:]==(['-v']if args[0]=='test_access'else [])
    assert f.is_file() and f.resolve()==f and args[0].isidentifier()
    sys.exit(subprocess.call([sys.executable,'-B','-u','-X','utf8',str(f),*args[1:]],cwd=repo))
if __name__=='__main__':
    if sys.argv[1]=='worker':
        assert sys.stdin.buffer.readline()==b'GO\n'
        launch(sys.argv[2:])
    else:run(int(sys.argv[1]),sys.argv[2:])
