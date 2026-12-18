"""Independent from the estimation code. Reconcile portable tables to the physical receipts."""
from service1 import *
from scratch_ce1 import verify_locked
import recompute
def verify():
    safe(True);gc.disable();physical()
    prev=verify_locked()
    p=Z/'main';actual=obj(p/'rechecked.json.gz')
    locked1=locked();assert read(L/'lock.json')['receipt']==pin(Z/'lock.json')
    frozen=read(p/'frozen.json');assert read(L/'cold.json')==frozen and read(L/'prior.json')==read(Z/'prior.json')
    assert read(L/'lineage.json')['reasons']==read(L/'events.json')['reasons']
    cascade=read(L/'full.json');tapes=load(cascade['readout'])
    assert not cascade['unsubmitted'] and len(tapes['rows'])==448
    assert [v['raw'] for v in tapes['rows']]==[r[1] for phase in ('donor','natural') for r in obj(p/(phase+'.json.gz'))['parents']]
    assert cascade['verified']['donor']==384 and cascade['verified']['natural']==192
    assert len(load(read(L/'sensitivity.json')['matched']))==448
    times=[Z/'lock.json',Z/'main-roster.json',p/'roll.json',p/'checked.json',p/'trained.json',p/'frozen.json',
           p/'test.json',p/'arena.json',p/'natural.json.gz',p/'reverse.json',p/'rechecked.json.gz']
    assert all(q.stat().st_mtime<t.stat().st_mtime for q,t in zip(times,times[1:]))
    assert set(frozen['models'])=={a+str(seed) for a in 'NGE' for seed in TRAIN}
    for t in [*locked1['preflight'],*registry()['engines']]:open_pin(t)
    x=load(read(p/'checked.json')['readout'])
    assert len(x)==1792 and [v['packet'] for v in x]==read(p/'roll.json')['raw']
    paid={r['arm']:r for r in recompute.table1('production.csv') if r['room']==r['source']=='all'}
    assert int(paid['physical']['usable'])==sum(v!='-' for r in x for v in r['mask'])==frozen['usable']
    assert int(paid['allowed']['fired'])==sum(r['trigger']!=None for r in x)
    assert int(paid['allowed']['opportunity'])==sum(bool(r['tries']) for r in x)
    assert all(int(paid[a]['battles'])==896 for a in 'NGE')
    stats=read(L/'events.json')
    assert stats['full']['nested']==sum(r['nested'] for r in x)
    assert stats['full']==read(p/'checked.json')['summary']
    assert sum(stats['full'][k] for k in ['barrier'])==sum(z['channel']=='barrier' for r in x for z in r['actions'])
    draw={r['model']:r for r in recompute.table1('sampling.csv') if r['room']==r['source']=='all'}
    meta=np.load(open_pin(read(p/'learning.json')['input']))['meta']
    for ref in read(p/'trained.json')['blocks']:
        b=load(ref);name=b['name']
        assert b['ref']==frozen['models'][name]['ref']
        with np.load(open_pin(b['data'])) as z:
            ids=z['draw'].ravel();r=draw[name];used=np.unique(ids)
            assert len(ids)==int(r['slots'])==40960 and len(used)==int(r['drawn'])
            assert int((meta[ids,6]==1).sum())==int(r['B']) and int((meta[ids,6]==2).sum())==int(r['Y'])
            assert max(Counter(meta[ids,0]).values())==int(r['peak'])
    a=read(L/'scores.json')
    assert a['source']==pin(p/'rechecked.json.gz')
    sr=recompute.table1('solo.csv');nr=recompute.table1('journeys.csv')
    by={(int(r['origin']),r['room'],r['name']):r for r in sr}
    keys=sorted({r['key'][0] for r in actual['solo']});visited=0;tot=Counter()
    for z in actual['solo']:
        raw=load(z['raw']);s,g=z['key'];assert raw['issues']==z['issues']
        for k,v in raw['answers'].items():
            if k in raw['issues']:continue
            visited+=1
            row=by[keys.index(s),g,k];w=v['world'];t=w['tape'];f=w['settled'][0]
            assert row['tape']==sig(t) and int(row['win'])==int(v['proof']['win'])
            assert int(row['hp'])==v['proof']['hp']==f['hp'] and int(row['drinks'])==f['potions']
            if t:assert int(row['first'])==t[0]
            assert v['tensor']==(WEIGHT['hash'] if k==W else frozen['models'][k]['hash'])
            tot.update(dict(inner=sum(len(r['samples']) for r in v['info']['b_receipts']),C=len(f['cs']),
                applied=sum(r['applied'] for r in v['info']['b_receipts']),det=sum('scores' in t for t in w['search_log'])))
    assert visited==len(by)==len(sr) and tot==a['coverage']
    acts={(int(r['origin']),r['name']):r for r in nr}
    for i,record in enumerate(sorted(actual['natural'],key=lambda r:r['seed'])):
        if record['seed'] in a['natural']['unknown']:continue
        data=load(record['raw'])
        assert len(set(data['stop']))==1 and len(data['arms'])==3
        for k,v in data['arms'].items():
            record1=acts[i,k];w=v['world'];m=w['act2_milestones']
            assert int(record1['clear'])==int(v['status']=='Boss2Clear')==int(bool(m['boss2']))
            assert int(record1['hp'])==w['ov_end']['hp']==v['proof']['boundary']['end']['hp']
            assert int(record1['boss'])==sum(r['entry']['act']==2 and r['room']=='Boss' for r in w['ov_fights'])
    r=recompute.main()
    report=dict(result=r,verified=True,shared_sources=prev,solo=visited,whole=len(nr),inputs=pin(p/'inputs.npz'),
       timeline={q.name:q.stat().st_mtime_ns for q in times},hashes={q.name:sha(q) for q in L.iterdir() if q.is_file() and q.name not in ('review.json','archive.json','manifest.json','jobs.csv','cost.json')})
    print(visited,len(nr),tot)
    emit('review.json',report)
if __name__=='__main__':verify()
