from menus import *
from concurrent.futures import ProcessPoolExecutor
import gc
def setup():gc.disable()
def batch(arg):
    phase,i,ref,score=arg;safe()
    base=Z/phase/'inventory'/sha(CE/'menus.py')[:8]
    f=base/f'{i:03}.json.gz'
    if f.exists():return pin(f)
    s=fast(score);assert s['source']==ref and s['wrong']==0
    prices={(w,t):(ids,v,b) for w,t,ids,v,b in s['rows']}
    games=fast(ref)['rows'];c=Counter();data=[]
    for game in games:
        data.append(collect(game,prices,c))
    return put(f,dict(rows=data,stats=c,source=ref,scores=score))
def main(phase):
    refs=read(Z/phase/'tapes.json')['refs'];scores=read(Z/phase/'scores.json')['refs']
    start=time.perf_counter();parts=[];summ=Counter()
    with ProcessPoolExecutor(4,initializer=setup) as pool:
        for i,p in enumerate(pool.map(batch,[(phase,i,r,scores[i]) for i,r in enumerate(refs)]),1):
            parts.append(p);summ.update(fast(p)['stats'])
            if i==1 or i%25==0:print(phase,i,round(time.perf_counter()-start,2),free(),flush=True)
    print(summ,flush=True)
    print(put(Z/phase/('menus-'+sha(CE/'menus.py')[:8]+'.json'),dict(parts=parts,code=sha(CE/'menus.py'),counts=summ)))
if __name__=='__main__':main(sys.argv[1])
