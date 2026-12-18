from prefix import *
import rp_pairs
from concurrent.futures import ProcessPoolExecutor
def setup_small(ck,h):
    rp_pairs.ROOT=SMALL
    rp_pairs.check_now=check_small
    rp_pairs.setup(ck,h)
def main():
    check_small();q=obj(PLAN)
    rev=read(ROOT/'execution.json')
    assert rev['plan']==pin(PLAN) and rev['code']==version()
    assert not (ROOT/'exceptions').exists()
    for k in (ROOT/'tasks').iterdir():
        job,=k.glob('jobs/*.json');receipt=read(job)
        assert receipt['active_after']==0 and not receipt['forced']
    seq=q['roles']['confirmation'][:LIMIT]
    assert seq==read(ROOT/'stop.json')['prefix'] and len(set(seq))==LIMIT
    done={int(p.name.split('.')[0]):pin(p) for p in (ROOT/'confirmation').glob('*.json.gz')}
    assert done.keys()<=set(seq)
    missing=[s for s in seq if s not in done]
    lock=stable(SMALL/'allocation.json',dict(parent=pin(PLAN),amendment=pin(ROOT/'stop.json'),revision=pin(ROOT/'execution.json'),
          fixed=seq,source=done,missing=missing,reader=sha(Path(__file__)),supervisor=sha(HERE_N/'prefix.py')))
    print('retained',len(done),'remaining',len(missing),flush=True)
    ck=q['weight'];t=time.perf_counter()
    with ProcessPoolExecutor(q['workers'],initializer=setup_small,initargs=(ck['ckpt'],ck['hash'])) as pool:
        for i,v in enumerate(pool.map(rp_pairs.one,[('confirmation',s) for s in missing]),1):
            done[missing[i-1]]=v
            if i%32==0 or i==len(missing):print('confirmed',len(done),round(time.perf_counter()-t,1),free(),flush=True)
    assert len(done)==LIMIT
    print(put(SMALL/'confirmation.json',dict(plan=pin(PLAN),revision=pin(ROOT/'execution.json'),prefix=lock,
          raw=[done[s] for s in seq],wall=time.perf_counter()-t,at=now().isoformat())),flush=True)
if __name__=='__main__':main()
