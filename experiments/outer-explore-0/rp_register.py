"""Count assignments from the seven allocation receipts. Do not require any indexed fight."""
from outer import *
from library import split,digest
from concurrent.futures import ProcessPoolExecutor
import gc
def shard(task):
    i,refs,plan=task;safe();gc.disable()
    dest=Z/'starts'/f'{i:03}.json.gz'
    if dest.exists():return pin(dest)
    rows=[];totals=Counter()
    for ref in refs:
        raw=read(open_pin(ref));assert raw['kind']=='fresh'
        meta=raw['extra'];assert meta['plan']==plan and len(meta['seeds'])==16
        idx=fast(raw['index']);p=fast(meta['bundle'])
        assert idx['parents']==[[u['seed'],j,digest(u['tape'])] for j,u in enumerate(p)]
        slots={v['seed']:v for v in p};issues={s:(kind,q) for s,kind,q in meta['issues']}
        assert len(slots)+len(issues)==16 and set(slots).isdisjoint(issues)
        for s in meta['seeds']:
            part=split(s)
            if s in slots:
                v=slots[s];assert v['verification']=='FULL' and v['status'] in ('Death','Boss2Clear')
                rec=dict(seed=s,tape=v['tape'],end=v['end'],fp=v['hash'],status=v['status'],inner=len(v['issues']),
                     room=[(x['entry_step'],x['room'],x['C']) for x in idx['fights'] if x['seed']==s])
                assert all(x['route']=='Legacy-A2' and x['policy']=='P0' and x['partition']==part for x in idx['fights'] if x['seed']==s)
                tag='full'
            else:
                kind,q=issues[s];v=fast(q);assert s==v['seed']
                if kind=='failure':
                    rec=dict(seed=s,status='error',reason='planned_C' if 'planned C missing' in str(v) else 'other',issue=q,tape=[])
                    tag='error'
                else:
                    assert kind==v['status']=='ActionLimit'
                    w=v['world'];rec=dict(seed=s,tape=w['tape'],fp=w['hash'],end=w.get('ov_end'),status=kind,issue=q)
                    tag='limit'
            totals[part+'_'+tag]+=1
            if part=='train':rows.append(rec)
    return put(dest,dict(refs=refs,totals=totals,rows=rows))
def main():
    plan=read(PLAN);reg=fast(plan['reg']);seeds=reg['roles']['fresh'];seq=[]
    catalog=[r for r in read(RELEASE)['shards'] if '/fresh/' in r['path']]
    ledger=sorted([read(p) for p in (X/'ledger').glob('fresh-*.json')],key=lambda r:r['start'])
    refs=[]
    for x in ledger:
        assert x['start']==16*len(refs)
        refs.extend(x['parts']);assert x['stop']==16*len(refs)
    assert len(seeds)==len(set(seeds))==read(X/'production-end.json')['fresh']==64000
    assert refs==catalog and len(refs)==4000
    counts=Counter();groups=[];owner={};at=time.perf_counter()
    with ProcessPoolExecutor(4) as pool:
        for i,ref in enumerate(pool.map(shard,[(i//32,refs[i:i+32],pin(PLAN)) for i in range(0,len(refs),32)])):
            data=fast(ref);counts.update(data['totals']);groups.append(ref)
            for q in data['refs']:seq.extend(read(open_pin(q))['extra']['seeds'])
            for r in data['rows']:owner[r['seed']]=i
            if i%20==0:print(i,counts,round(time.perf_counter()-at,1),free(),flush=True)
    assert seeds==seq and set(owner)=={s for s in seeds if split(s)=='train'}
    ordered=sorted(owner,key=lambda s:(rank(s),s))
    assert len({anon(s) for s in ordered})==len(ordered)
    print(counts,len(ordered),flush=True)
    print(put(Z/'register.json.gz',dict(groups=groups,ordered=ordered,owner=owner,counts=counts,
          pilot=sorted(ordered,key=lambda s:sig(['OE0-pilot-v1',s]))[:64],declared=len(seeds),
          assigned=len(seq),distinct=len(set(seq)),plan=pin(PLAN),catalog=pin(RELEASE),manifest=sig(ordered),
          waves=[pin(p) for p in sorted((X/'ledger').glob('fresh-*.json'))])))
if __name__=='__main__':main()
