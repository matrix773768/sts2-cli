"""Evidence-only observer, separate from the public evaluator."""
from lab121 import *
from native12 import battle,INDEX,moves
class Probe:
    def __init__(self,v='pr3'):
        ex=W/f'build/{v}.exe'
        assert digest(ex)==read(ex.with_suffix('.json'))['sha']
        self.p=subprocess.Popen([ex],stdin=-1,stdout=-1,env=dict(os.environ,RUST_MIN_STACK='16777216'))
        self.key=None
    def __call__(self,k,tape,depth=0,cap=2048,fork=None,trace=False,fork2=None,pay=False,**options):
        q=dict(tape=tape,depth=depth,cap=cap,fork=fork,trace=trace,fork2=fork2,pay=pay,**options)
        if self.key!=k:
            b=battle(k);q.update(seed=b['seed'],prefix=b['prefix']);self.key=k
        self.p.stdin.write(orjson.dumps(q)+b'\n');self.p.stdin.flush()
        raw=self.p.stdout.readline()
        if not raw:raise RuntimeError((k,tape,self.p.poll()))
        return orjson.loads(raw)
    def close(self):
        self.p.stdin.close()
        assert self.p.wait()==0
def flow(ev):
    writes=[e for e in ev if e[0]=='rep9d_hp']
    cost=sum(max(0,x[1]-x[2])for x in writes)
    heal=sum(max(0,x[2]-x[1])for x in writes)
    return cost,heal
def flatten(trail):
    for r in trail:
        for c in r['cuts']:yield from c[1]
        yield from r['events']
def books(full):
    events=[];starts=[]
    for r in full['trail']:
        for c in r['cuts']:
            events.extend(c[1]);starts.append((c[0],len(events),r['i']))
        events.extend(r['events'])
    for i,(b,j,a) in enumerate(starts):
        path=[]
        for h in (1,2,4):
            c,t,act=starts[i+h] if i+h<len(starts) else (None,len(events),None)
            end=c['hp']if c else full['end']
            paid,received=flow(events[j:t])
            hp=b['hp']
            for e in events[j:t]:
                if e[0]=='rep9d_hp':
                    assert hp==e[1],(a,e,hp)
                    hp=e[2]
            assert hp==end==b['hp']-paid+received
            path.append([paid,received,end,int(c is not None),full['end']-end])
        yield b,path
def natural(group):
    for ca in ('N','S'):
        for p in sorted((old.W/f'native/{ca}/{group}').glob('*.gz')):
            v=read(p);r=v['rows'][0]
            assert INDEX[v['id']]['split']==group and r.get('key') is None
            yield v['id'],r
def scan(group,limit='0',version='pr4'):
    guard();stats=Counter();effects=Counter();monsters=Counter();events=Counter();t=time.monotonic()
    with closing(Probe(version))as pr:
        for n,(k,r)in enumerate(natural(group)):
            if int(limit)and int(limit)<=n:break
            if n%24==0:guard(False)
            dst=W/('v4'if version=='pr4'else '.')/f'events/{group}/{k}.gz'
            full=pr(k,r['tape'],trace=True)
            assert full['end']==r['end']
            assert [x[0]for f in full['trail']for x in f['cuts']]==[x['c']for x in r['cuts']]
            for b,win in books(full):stats['windows']+=len(win)
            stats['fights']+=1
            for u in full['trail']:
                b=u['b']
                if b:
                    assert len(u['ids'])==len(b['enemies'])
                    effects.update(dict(b['powers']).keys());monsters.update(z['kind']for z in b['enemies'])
            for e in flatten(full['trail']):events[e[4]]+=1
            if version=='pr4':
                oldfull=read(W/f'events/{group}/{k}.gz')['full']
                assert full['end']==oldfull['end']
                # Only the owner tag on timer events may differ.
                assert orjson.dumps(full).replace(b'"enemy_tick121"',b'"tick121"')==orjson.dumps(oldfull)
            save(dst,dict(id=k,tape=r['tape'],full=full,donor=INDEX[k]['donor']))
    print(group,stats,time.monotonic()-t,events.most_common(10),flush=True)
    save(W/f'cost/native{group}{time.time_ns()}.json',dict(stats=stats,seconds=time.monotonic()-t,effects=effects,monsters=monsters,events=events))
if __name__=='__main__':scan(*sys.argv[1:])
