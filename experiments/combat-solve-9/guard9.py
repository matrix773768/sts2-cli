"""One local, offline Windows job. Separate output and clock from the sealed run."""
import sys, time, subprocess, msvcrt, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT.parent/'sts2-assets/experiment-logs/combat-solve-9/run01'
sys.path.insert(0, str(HERE.parent/'combat-solve-8'))
from guard8 import Tree, g, budget

def launch(name, args):
    if not __debug__ or name not in ('setup9','build9','series9','battle9','audit9','analyse9','probe9','snapshot9',
                                    'independent9','report9','diagnose9','once9','reprice9'):
        raise ValueError(name)
    assert not (OUT/'receipt.json').exists()
    assert OUT.resolve() == OUT
    logpath = OUT/f'watch-{time.time_ns()}-{name}.jsonl'
    with (OUT/'local.lock').open('ab') as lock, logpath.open('x') as log:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        print(json.dumps([name,*args]), file=log,flush=True)
        watch = g.Watch([OUT, ROOT, ROOT.parent/'infra3a-tools'],budget,log)
        watch.check('start')
        job = Tree()
        try:
            with subprocess.Popen([sys.executable,'-B','-u','-X','utf8',__file__,'child',name,*args],
                                  cwd=ROOT, stdin=subprocess.PIPE) as p:
                job.gated(p)
                watch.check('dispatch',job,p)
                p.stdin.write(b'GO\n')
                p.stdin.close()
                checkpoint = time.monotonic()
                try:
                    while p.poll() is None:
                        try:
                            p.wait(.68)
                        except subprocess.TimeoutExpired:
                            record = time.monotonic() >= checkpoint + 20
                            watch.check('interval' if record else 'tick',job,p)
                            if record:
                                checkpoint = time.monotonic()
                            if (OUT/'hold').exists():
                                raise RuntimeError('hold')
                    v = watch.check('end',job)
                    print(json.dumps(dict(exit=p.returncode)),file=log)
                    print('job',p.returncode,v['job']['peak'],min(v['volumes'].values()))
                finally:
                    job.close()
                sys.exit(p.returncode)
        finally:
            job.close()

if __name__ == '__main__':
    if sys.argv[1] == 'child':
        assert __debug__ and sys.stdin.buffer.readline()==b'GO\n'
        sys.exit(subprocess.call([sys.executable,'-B','-u','-X','utf8',str(HERE/(sys.argv[2]+'.py')),*sys.argv[3:]]))
    launch(sys.argv[1],sys.argv[2:])
