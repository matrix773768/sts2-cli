from explore import *
from multiprocessing.util import Finalize
from concurrent.futures import ProcessPoolExecutor
import gc
def init(trace):
    global observer
    gc.disable()
    ref=read(Z/'build'/('blind.json' if trace else 'ready.json'))['binary']
    observer=subprocess.Popen([str(open_pin(ref))],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    Finalize(None,shutdown,exitpriority=30)
def shutdown():
    observer.stdin.close();observer.stdout.close();assert observer.wait(timeout=20)==0
def project(s,tape,paths=None):
    observer.stdin.write(packed(dict(seed=s,tape=tape,paths=paths,detail=paths is not None))+b'\n')
    observer.stdin.flush();r=orjson.loads(observer.stdout.readline())
    assert 'failure' not in r and r['steps']==len(tape),(s,r.get('failure'))
    return {x['i']:x for x in r['rows']}
def validate(r,tape):
    assert r['raw']==tape[r['i']]
    assert all(0<=slot<len(r['hand']) for k,slot in r['cards'])
def paths(log):
    return [e['actions'] for e in log['options']]+[v['prefix']+[v['reveal_action']] for v in log['prefixes'] if 'prefix' in v]
