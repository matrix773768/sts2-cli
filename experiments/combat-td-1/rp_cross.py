"""Instrument exact replays of already allocated questions. Earn zero additional labels."""
from paired import *
import paired
from concurrent.futures import ProcessPoolExecutor
from monitoring import own_account
def cpu():
    lab=nv.LAB;seen=set();t=time.process_time_ns()
    for w in (lab.bridge,lab.proof,lab.boundary_proof,lab.act_proof,lab.outer_proof,rr.LAYER,paired.TRACE.p):
        p=getattr(w,'proc',w)
        if p is None or p.pid in seen:continue
        t+=own_account(p._handle)[0];seen.add(p.pid)
    return t
def compare(subset):
    times=[]
    for mode,r in subset:
        gate(1000000000,True)
        raw=obj(open_pin(r))
        if mode=='entry':
            item=raw['item'];s=item['seed'];entry=obj(open_pin(item['parent']))['entries'][item['j']]
        else:
            item=raw['allocation'];s=item['seed']
            root=raw['root'];public,proved=prepare(root)
            assert public==raw['data']['public'] and proved==raw['data']['deterministic']
        for n in sorted(ARMS,key=lambda n:digest(['test-order',mode,s,n])):
            ct=Counter()
            started=cpu();tick=time.perf_counter()
            if mode=='entry':
                a,f=isolated(entry,n)
                source=raw['answers'][n]
                assert a['world']['settled']==source['world']['settled']
                assert nv.without_times(a['world']['search_log'])==nv.without_times(source['world']['search_log'])
                assert nv.without_times(a['info']['b_receipts'])==nv.without_times(source['info']['b_receipts'])
                assert source['lanes']==a['lanes']
                ct.update(physical=1,MC=len(f['cs']),inner=a['conditional']['submitted'])
            else:
                for g in raw['data']['observations']:
                    candidate=root['candidates'][0]
                    a,req,nested=one_c(root,candidate,g['key'],public,n)
                    rr.check([(a,req)],nested)
                    source,=[v for v in g['results'] if v['candidate']==candidate['id'] and v['version']==n]
                    assert source['lanes']==a['lanes']
                    assert all(source[k]==a[k] for k in ('settlement','labels','tape','proof','key'))
                    ct.update(physical=1,MC=1,inner=len(nested))
            wall=time.perf_counter()-tick
            times.append(dict(mode=mode,seed=s,room=item['room'],policy=n,wall=wall,
                      cpu_ns=cpu()-started,reference=r['sha256'],**ct))
    return times
def main():
    groups=defaultdict(list)
    for t in read(HOME/'triple.json')['refs']:
        v=read(open_pin(t));index=obj(open_pin(v['index']))
        for i,r in enumerate(index['parents']):
            f=next(b for b in index['fights'] if b['receipt']==i)
            groups['entry',f['room']].append([f['seed'],r])
    for it,ref in zip(obj(SELECTION)['roots'],read(HOME/'common.json')['refs'],strict=True):
        groups['common',it['room']].append([it['seed'],ref])
    items=[]
    for (k,room),pairs in sorted(groups.items()):
        for s,link in sorted(pairs,key=lambda q:digest(['cross-account',room,q[0]]))[:16 if k=='entry' else 8]:
            items.append((k,link))
    if not (HOME/'cross-plan.json').exists():put(HOME/'cross-plan.json',items)
    assert read(HOME/'cross-plan.json')==orjson.loads(packed(items))
    with ProcessPoolExecutor(1,initializer=setup) as pool:
        rows=pool.submit(compare,items).result()
    assert len(rows)==144
    table('repeat-cost.csv',rows)
    for mode in ('entry','common'):
        for name in ARMS:
            sel=[v for v in rows if v['mode']==mode and v['policy']==name]
            print(mode,name,sum(x['physical'] for x in sel),sum(x['MC'] for x in sel),sum(x['cpu_ns'] for x in sel)/1.e9,flush=True)
if __name__=='__main__':main()
