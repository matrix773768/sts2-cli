"""Read each immutable evidence bundle after checking the V3 suffix against the independent proof."""
from evidence import *
from concurrent.futures import ProcessPoolExecutor
import gc
def raw(ref,check):
    x=load(ref)
    assert x['assignment']['unit']==check['id'] and check['status']==x['status']
    if check['full']:
        opening=x['trace']['first']
        assert opening[check['trimmed']:]==check['opening']
        x['trace']['first']=check['opening']
        assert sig(x['trace'])==check['trace']
    return x
def read_part(arg):
    safe(True);k,p,version=arg
    path=Z/'analysis'/version/f'{k:04}.json.gz'
    if path.exists():
        x=obj(path);assert x['checks']==p;return pin(path)
    bundle=load(p);rows=[]
    for ref,r in zip(bundle['refs'],bundle['rows'],strict=True):
        x=raw(ref,r);y=analyze(x)
        y.update(bundle=ref,checks=p,proof_cpu=r['cpu'],trim=r.get('trimmed',0))
        rows.append(y)
    return put(path,dict(checks=p,rows=rows))
def version():
    return sig([sha(D1/f) for f in ('effects.py','evidence.py','rp_read.py')])[:14]
def main():
    safe(True);start=time.perf_counter();v=version();check=Z/'main/verified.json'
    seq=read(check)['parts'];out=[];counts=Counter()
    with ProcessPoolExecutor(5,initializer=gc.disable) as workers:
        for i,p in enumerate(workers.map(read_part,[(k,p,v) for k,p in enumerate(seq)])):
            out.append(p)
            for row in load(p)['rows']:
                counts[row['status']]+=1
            if i%50==0:print(i,counts,round(time.perf_counter()-start,2),flush=True)
    print(put(Z/'evidence.json',dict(version=v,proof=pin(check),blocks=out,counts=counts,wall=time.perf_counter()-start)))
if __name__=='__main__':main()
