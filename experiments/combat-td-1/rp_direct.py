from library import *
from rp_trace import Trace,same,AUD
from concurrent.futures import ProcessPoolExecutor
def batch(ix):
    gate()
    start=time.perf_counter()
    dest=X/'shards/act'/str(ix).zfill(3)
    if (dest/'ready.json').exists():return pin(dest/'ready.json')
    part=read(L1/'result.json')['parts'][ix]
    bound=read(AUD/'bound.json')['parts'][ix]
    raw=obj(open_pin(part['source']));aud=obj(open_pin(bound))['battles']
    labels={(r['seed'],r['arm'],r['step']):r for r in aud}
    pub=obj(open_pin(part['public']))
    start_read=time.perf_counter()
    tr=Trace();writer=Writer();repair=0
    for world in raw:
        s=world['seed']
        for k in ('Legacy-A2','OV1-A2','Growth-A2'):
            w=world['arms'][k]['world']
            t=time.perf_counter();trace=tr.run(s,w['tape']);same(w,trace);repair+=time.perf_counter()-t
            parent=len(writer.parent)
            writer.parent.append([s,k,digest(w['tape'])])
            for f in trace['fights']:
                r=labels.pop((s,k,f['entry_step']))
                # Extract the original observations. Only instance continuity/opening need a replay.
                u=pub['fights'][r['ordinal']]
                f['cs']=[[step,expand(b,pub['cards']),slot[2]] for (step,ok,b),slot in zip(u['points'],f['cs'],strict=True)]
                assert [x[0] for x in f['cs']]==[x[0] for x in r['rows']]
                writer.add(s,k,'train' if r['split']=='train' else 'retired-dev',f,parent)
    tr.close()
    assert not labels
    extra=dict(load=start_read-start,repair=repair,elapsed=time.perf_counter()-start,part=part,bound=bound)
    ref=writer.save(dest,'act',extra)
    v=Shard(ref)
    for r in v.fights:
        history=next(u for u in aud if [u['seed'],u['arm'],u['step']]==[r['seed'],r['route'],r['entry_step']])
        assert all(sha256(v.tokens(r['first']+j).tobytes()).hexdigest()==row[2] for j,row in enumerate(history['rows']))
    return ref
def main(n,workers):
    t=time.perf_counter();c=Counter()
    with ProcessPoolExecutor(workers) as pool:
        for i,r in enumerate(pool.map(batch,range(n)),1):
            c.update(read(open_pin(r))['counts'])
            if i%16==0 or i==n:print(i,c,round(time.perf_counter()-t,2),flush=True)
if __name__=='__main__':main(*map(int,sys.argv[1:]))
