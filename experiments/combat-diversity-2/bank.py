from cd import *
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.util import Finalize
import gc
B=Z/'build'
BOSSES=('KAISER_CRAB_BOSS','KNOWLEDGE_DEMON_BOSS','THE_INSATIABLE_BOSS')
ARMS=('A','B','C','D','E')
CODES={'C':'plain','D':'persistent','E':'open','F':'open'}
def binary(name):
    if name=='witness':return open_pin(read(B/'witness.json')['binary'])
    group='rep22_act2_proof' if name=='rep22_act2_proof' else 'rep22_act2_1'
    return open_pin(read(B/(group+'.json'))['bins'][name])
class Pipe:
    def __init__(self,name):
        self.p=subprocess.Popen([str(binary(name))],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        Finalize(None,self.close,exitpriority=22)
    def ask(self,msg):
        self.p.stdin.write(packed(msg)+b'\n');self.p.stdin.flush()
        line=self.p.stdout.readline()
        if not line:raise RuntimeError(('dead child',self.p.poll()))
        return orjson.loads(line)
    def close(self):
        self.p.stdin.close();self.p.stdout.close();assert self.p.wait(timeout=15)==0
@lru_cache(maxsize=1)
def stock():return read(Z/'stock.json')
@lru_cache(maxsize=2)
def part(j):return load(stock()['refs'][j])
def source(loc):
    j,i=loc
    return part(j)[i]
def origin(x):
    return dict(origin=x['seed'],prefix=x['prefix'],floor=x['floor'])
def locator(x):return x[1:3]
def codekey(k):return str(k[0])+'-'+str(k[1])
def summaries():return load(read(Z/'census.json')['usable'])
def get_cards(vals):
    return [[c['kind'],c['level'],','.join(e+'='+str(v) for e,v in c['enchantments']),c['cost'],c['base_cost'],catalog()[c['kind']]] for c in vals]
@lru_cache(maxsize=1)
def catalog():return {v['name']:int(v['x']) for v in read(U/'bank.json')['cards']}
def verify_time(floor,where):
    assert 16<=where<floor<=31
    return floor-where
