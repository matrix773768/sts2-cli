"""Process the other locked IDs without substituting for an open action-limit key."""
from common_p2 import *
import run_p2
from concurrent.futures import ProcessPoolExecutor
OPEN=2020101232
def finish():
    with mutex('producer'):
        cfg=verify_lock()
        todo=[s for s in cfg['seeds'] if not (O/'confirm'/f'{s}-P2.gz').exists() and s!=OPEN]
        stamp=O/'pending.json'
        if not stamp.exists():
            put(stamp,dict(key=OPEN,seeds=todo,t=time.time(),kept={p.name:digest(p) for p in (O/'confirm').glob('*.gz')}))
        print('other missing keys',len(todo),flush=True)
        with ProcessPoolExecutor(8,initializer=run_p2.setup) as pool:
            for j in range(0,len(todo),32):
                z=list(pool.map(run_p2.play,todo[j:j+32]))
                put(O/'continued'/f'{time.time_ns()}.json',dict(rows=z,at=time.time()))
                print(j+len(z),time.strftime('%T'),flush=True)
if __name__=='__main__':
    if sys.argv[1:2]==['child']:
        assert sys.stdin.readline().strip()=='begin'
        finish()
    else:sys.exit(run_p2.bounded('remaining'))
