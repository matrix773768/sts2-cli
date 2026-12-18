"""Reconstruct conditional public play, reveal and trigger traces, including actual revives."""
from observe import *
import observe
from cards import fast,play
def setup():
    gc.disable()
    ref=read(Z/'build/echo.json')['binary']
    observe.observer=subprocess.Popen([str(open_pin(ref))],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    Finalize(None,shutdown,exitpriority=30)
def echo(task):
    stage,ref=task;d0=fast(ref);r=d0['r'];j=d0['root']['job'];prefix=j['prefix']
    dest=Z/stage/'echo'/(r['id']+'.json.gz')
    if dest.exists():return pin(dest)
    safe();out=[]
    for batch in d0['results']:
        k=batch['key'];arms={}
        for name,run in batch['runs'].items():
            p=observe.observer;tape=prefix+run['tape']
            p.stdin.write(packed(dict(seed=j['seed'],key=k,at=len(prefix),tape=tape,detail=True))+b'\n')
            p.stdin.flush();ans=orjson.loads(p.stdout.readline())
            assert 'failure' not in ans and ans['steps']==len(tape)
            rs=ans['rows'];f=run['settlement']
            assert [[i,x['raw'],x['name']] for i,x in enumerate(rs)]==f['actions']
            assert rs[0]['menu']==d0['public']['menu']
            events=[[i-len(prefix),es] for i,es in ans['events'] if i>=len(prefix)]
            used=[(i,c) for i,x in enumerate(rs) if (c:=play(x)) is not None]
            tag=tuple(r['card']);m=len(r[name])
            assert any(c==tag and i<m for i,c in used)==(r['use_now'] if name=='current' else not r['use_now'])
            arms[name]=dict(rows=rs,events=events)
        out.append(dict(key=k,arms=arms))
    return put(dest,dict(source=ref,batches=out))
if __name__=='__main__':
    work=[(stage,ref) for stage in ('pilot','main','extra','confirm') for ref in read(Z/stage/'forks.json')['refs']]
    with ProcessPoolExecutor(4,initializer=setup) as pool:
        refs=list(pool.map(echo,work))
    print(put(Z/'echo.json',dict(refs=refs,source=pin(Z/'build/echo.json'))))
