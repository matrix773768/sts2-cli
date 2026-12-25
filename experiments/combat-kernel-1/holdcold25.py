"""Parallel independent FULL checks and profile extraction, one original donor per job."""
from cold25 import *
from concurrent.futures import ProcessPoolExecutor
def inspect(job):
    f,h,start,arms=job
    assert digest(f)==h
    data=load(f);assert data['start']==start
    for z in data['rows']:
        tickets=z.pop('tickets');i=z['i']
        order=arms[i%len(arms):]+arms[:i%len(arms)]
        if i//len(arms)%2:order=order[::-1]
        assert z['order']==order and set(arms)==set(tickets)==set(z['meter'])
        pending=0
        for k,a in tickets.items():
            y=z['meter'][k];verify(a,y)
            if k not in ('P','N'):eq(tickets['N'],a)
            pending+=int(a.get('status')=='ActionLimit')
            w=a['world'];r=a['result']
            y.update(w['profile1'],queries=r['queries'],inline_s=r.get('c_inline_proof_s',0),bcalls=r.get('b_conditional_samples',0))
        z['pending']=pending
    return f.stem,data['rows']
def read_all(tag):
    p=T/tag;start=time.perf_counter();s=load(p/'start.json');end=load(p/'done.json')
    assert end['start']==digest(p/'start.json') and s['mode']=='fight'
    arms=s['arms'];roster=load(T/(s['role']+'.gz'))[:s['n']]
    assert hashlib.sha256(orjson.dumps(roster,option=orjson.OPT_SORT_KEYS)).hexdigest()==s['roster']
    jobs=[(p/'parts'/(m+'.gz'),h,end['start'],arms)for m,h in end['files'].items()]
    by=collections.defaultdict(lambda:collections.defaultdict(list))
    seen=set();rows=[];details=[];unresolved=0
    with ProcessPoolExecutor(max_workers=7)as pool:
        for j,(m,group)in enumerate(pool.map(inspect,jobs)):
            for z in group:
                i=z['i'];r=z['row'];cell=r['act']+'/'+r['room']
                assert r==roster[i] and r['world_key']==m and i not in seen
                seen.add(i);unresolved+=z['pending'];rows.append((m,z['meter']))
                for k,y in z['meter'].items():
                    y.update(zip(('init','branch','advance','free','lookup','other','contest','queue'),y.pop('times')))
                    y.update(zip(('cwall','forward','calls'),y.pop('c_ns')));y.pop('lanes')
                    y['pack']=y['cwall']-y['forward']
                    details.append(dict(i=i,donor=m,cell=cell,arm=k,slot=z['order'].index(k),**y))
                    for item in (cell,'all'):
                        for name,num in y.items():
                            if num is not None:by[item+'/'+k][name].append(num)
            if (j+1)%100==0:print(tag,j+1,len(seen),round(time.perf_counter()-start,1),flush=True)
    assert sorted(seen)==list(range(len(roster)))
    out=io.StringIO();writer=csv.DictWriter(out,fieldnames=details[0].keys());writer.writeheader();writer.writerows(details)
    v=gzip.compress(out.getvalue().encode(),mtime=0)
    result=dict(groups=len(jobs),rows=len(seen),checks=0,unresolved=unresolved,digest=digest(p/'done.json'),reader=digest(Path(__file__)),
        cold=digest(H/'cold25.py'),stats={k:stats(v)for k,v in by.items()},ratios=boot(rows,arms),table=hashlib.sha256(v).hexdigest())
    for name,b in [('counts.gz',v),('review.json',orjson.dumps(result,option=orjson.OPT_SORT_KEYS|orjson.OPT_SERIALIZE_NUMPY))]:
        f=p/name
        if f.exists():assert f.read_bytes()==b
        else:f.write_bytes(b)
    print(tag,len(seen),unresolved,round(time.perf_counter()-start,2),result['ratios']['RC/N'],flush=True)
if __name__=='__main__':read_all(sys.argv[1])
