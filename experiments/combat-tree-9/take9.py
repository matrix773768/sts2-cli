"""P2-only intake. Isolated work directories. No evaluation prefix inspection here."""
from local9 import *
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from p2_8 import complete
def registry(group):
    assert digest(OUT/'registry.json')==read(OUT.parent/'reserved.json')['sha']
    return get('registry.json')['worlds'][group]
def p2():
    sys.path.insert(1,str(ROOT/'engine'))
    from OuterRoute import session as ss
    work=OUT/'work'/f'{os.getpid()}-{time.time_ns()}';work.mkdir(parents=True)
    ss._start(get('start.json')['official'],work)
    return ss
def section(group,a,b):
    ws=registry(group);ss=p2()
    try:
        for i in range(a,b):
            guard();k=f'p2/{group}/{i:04}.gz'
            if (OUT/k).exists():
                assert get(k)['master']==ws[i]['master']
                continue
            x=complete(ss,i,ws[i])
            save(k,orjson.dumps(x))
            if (i-a)%24==0:info('P2 bound',group,a,i)
    finally:ss.lab.close()
def take(group,n,workers):
    verify()
    assert 1<=workers<=5 and 0<n<=len(registry(group))
    assert group in ('dev','fixed') or any(OUT.parent.glob('*-freeze.json'))
    with ProcessPoolExecutor(max_workers=workers,mp_context=get_context('spawn')) as pool:
        jobs=[pool.submit(section,group,n*i//workers,n*(i+1)//workers) for i in range(workers)]
        for t in jobs:t.result()
    info('complete',save(f'batches/{group}-{n}.json',[digest(OUT/f'p2/{group}/{j:04}.gz') for j in range(n)]))
if __name__=='__main__':take(sys.argv[1],*map(int,sys.argv[2:]))
