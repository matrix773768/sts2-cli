"""Native traces of F11 N, tree after a public revelation. No online import."""
from lab12 import *
from functools import lru_cache
from source11 import entry
INDEX=read(old.H/'index.json')
@lru_cache(32)
def battle(k):
    return entry(INDEX[k])
class Probe:
    def __init__(self):
        ex=W/'build/probe.exe'
        assert digest(ex)==read(ex.parent/'manifest.json')['sha']
        self.p=subprocess.Popen([ex],stdin=-1,stdout=-1,env=dict(os.environ,RUST_MIN_STACK='16777216'))
        self.key=None
    def __call__(self,k,tape,depth=0,cap=512,fork=None,trace=False,fork2=None):
        q=dict(tape=tape,depth=depth,cap=cap,fork=fork,trace=trace,fork2=fork2)
        if self.key!=k:
            b=battle(k);q.update(seed=b['seed'],prefix=b['prefix']);self.key=k
        self.p.stdin.write(orjson.dumps(q)+b'\n');self.p.stdin.flush()
        raw=self.p.stdout.readline()
        if not raw:raise RuntimeError((k,tape,self.p.poll()))
        return orjson.loads(raw)
    def close(self):
        self.p.stdin.close()
        assert self.p.wait()==0
def moves(nodes,i):
    path=[]
    while i:
        path.append(nodes[i]['a']);i=nodes[i]['p']
    return path[::-1]
def stream(group):
    for p in sorted((old.W/'native').glob(f'[NS]/{group}/*.gz')):
        x=read(p)
        assert INDEX[x['id']]['split']==group
        z=x['rows'][0]
        assert z.get('key') is None
        yield x['id'],z
def run(group,limit='0'):
    guard()
    tot=Counter();t=time.perf_counter()
    with closing(Probe()) as pr:
        for j,(k,z) in enumerate(stream(group)):
            if int(limit) and j>=int(limit):break
            if j%16==0:guard(False)
            dst=W/'natural'/group/(k+'.gz')
            if dst.exists():continue
            seq=z['tape']
            full=pr(k,seq,trace=True)
            assert full['end']==z['end']
            cuts=[c[0]for f in full['trail']for c in f['cuts']]
            assert cuts==[a['c']for a in z['cuts']]
            records=[]
            for a in z['cuts']:
                if not a['d']:continue
                i=a['i']+1
                tree=pr(k,seq[:i],3,384)
                assert tree['nodes'][0]['b']==a['d']['board']
                records.append(dict(start=i,c=a['c'],nodes=tree['nodes'],trunc=tree['unresolved']))
                tot.update(roots=1,edges=len(tree['nodes'])-1,trunc=bool(tree['unresolved']))
                tot.update(n['stop'] for n in tree['nodes']if 'stop'in n)
            save(dst,dict(id=k,donor=INDEX[k]['donor'],tape=seq,full=full,records=records))
            tot.update(battles=1,bytes=dst.stat().st_size)
            if j%50==1:print(group,j,tot,flush=True)
    s=time.perf_counter()-t
    print(group,tot,s,guard(False))
    save(W/f'cost/trees_{group}_{time.time_ns()}.json',dict(count=tot,seconds=s))
if __name__=='__main__':run(*sys.argv[1:])

