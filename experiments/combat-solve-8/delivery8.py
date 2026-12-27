"""Supervise the one-way seal separately. No logs written inside sealed roots."""
import guard8 as w
from pathlib import Path
import msvcrt,time,json,sys,subprocess
def run(which,seconds):
    assert __debug__ and which in {'dry','seal','read','staged'}
    assert (w.root/'closed.json').is_file()==(which in {'read','staged'})
    w.gate()
    limit=min(w.elapsed()+int(seconds),35900);assert limit>w.elapsed()+2
    logpath=w.base/'CombatLab25'/f'solve8-{which}-{time.time_ns()}.jsonl'
    with (w.root/'control/busy').open('r+b')as mutex,logpath.open('x',encoding='utf8')as log:
        mutex.seek(0);msvcrt.locking(mutex.fileno(),msvcrt.LK_NBLCK,1)
        print(json.dumps(dict(action=which,limit=limit,at=w.timestamp())),file=log)
        g=w.g.Watch(w.roots,w.budget,log);g.check('start')
        tree=w.Tree();p=None
        try:
            p=subprocess.Popen([sys.executable,'-B','-u','-X','utf8',__file__,'child',which],stdin=-1,cwd=w.repo)
            tree.gated(p);g.check('dispatch',tree,p);p.stdin.write(b'GO\n');p.stdin.close()
            due=w.elapsed()+20
            while True:
                if w.elapsed()>=limit or (w.root/'control/hold').exists():
                    g.check('cancel',tree,p)
                    raise TimeoutError(which)
                try:p.wait(timeout=.66);break
                except subprocess.TimeoutExpired:
                    regular=w.elapsed()>=due
                    g.check('interval'if regular else'tick',tree,p)
                    if regular:due=w.elapsed()+20
            v=g.check('end',tree);print('exit',p.returncode,w.timestamp(),v['job'],v['volumes'],logpath)
            if p.returncode:sys.exit(p.returncode)
            assert not v['job']['active']
        finally:tree.close()
if __name__=='__main__':
    if sys.argv[1]=='child':
        assert __debug__ and sys.stdin.buffer.readline()==b'GO\n'
        if sys.argv[2]in ('read','staged'):
            from sealed8 import audit
            audit(sys.argv[2]=='staged')
        else:
            from close8 import seal
            seal(sys.argv[2]=='dry')
    else:run(*sys.argv[1:])
