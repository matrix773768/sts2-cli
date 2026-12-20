"""Counters include every pilot/reverse witness. The second pass is not a new battle."""
from base import *
def costs():
    reg=load(RES/'production.json')
    totals=defaultdict(Counter)
    details=[];lanes=Counter();full=Counter();clocks=[]
    for name,h in sorted(reg['verified'].items()):
        path=W/'work'/name
        assert digest(path/'verified.gz')==h
        rec=load(path/'verified.gz')
        assert rec['lock']==digest(path/'lock.gz')
        lock=load(path/'lock.gz')
        cls=('pilot-reverse' if name.startswith('pilot1-reverse') else 'pilot' if name.startswith('pilot')
             else 'reverse' if name.startswith('replay') else 'regular')
        kind=name[0] if cls=='regular' else name[-1]
        group=cls+'-'+kind
        cnt=Counter(allocated=len(lock['ids']),sent=len(rec['rows']),blocks=1,wall=rec['wall'])
        for i,row in enumerate(rec['rows']):
            f=path/f'{i:04d}.gz'
            assert row['hash']==digest(f)
            z=load(f)
            assert lock['ids'][i]==[z['id'],z['request']]
            cnt['attempted']+=int(z['attempted'])
            cnt['finished']+=int('end' in z)
            cnt['full']+=int(z.get('proof')=='FULL')
            cnt['accepted']+=int(row['ok'])
            cnt['blocked']+=int(bool(row['blocked']))
            cnt['cpu_s']+=z['cpu']/1e9
            cnt['entry_cpu_s']+=z.get('prep_ns',0)/1e9
            cnt['battle_cpu_s']+=z.get('combat_ns',0)/1e9
            for lane in 'bc':
                for event in ('submitted','passed'):
                    tag=lane+'_'+event
                    cnt[tag]+=z.get('counts',{}).get(tag,0)
            lanes.update(z.get('lanes',{}))
        assert cnt['accepted']==rec['cost']['full']
        for lane in 'bc':assert cnt[lane+'_submitted']==cnt[lane+'_passed']
        cnt['cache']=cnt['retries']=0
        totals[group].update(cnt)
        full.update(cnt)
        details.append(dict(block=name,group=group,end=rec['elapsed'],**cnt))
    z=load(RES/'observations.gz')
    for tag in 'BG':
        totals['regular-'+tag]['analysis']=z['volume'][tag+'_analysis']
    full['analysis']=sum(totals['regular-'+tag]['analysis'] for tag in 'BG')
    full['duplicate']=sum(v['accepted'] for k,v in totals.items() if 'reverse' in k)
    telemetry={}
    for p in (W/'telemetry').glob('*.jsonl'):
        rows=list(map(orjson.loads,p.read_bytes().splitlines()))
        telemetry[p.name]=[rows[0][0],rows[-1][0],len(rows)]
        clocks.extend(rows)
    assert all(q[2]==1 and q[1]>100e9 for q in clocks)
    plans=[load(p) for p in (W/'plans/principal').glob('G*.gz')]
    s=sum(v['switch'] for v in plans)
    t=sum(v['prep'] for v in plans)
    return dict(stages=totals,totals=full,lanes=lanes,details=details,telemetry=telemetry,clock_samples=len(clocks),
        min_free=min(q[1] for q in clocks),min_ram=min(q[3] for q in clocks),ac=True,prep=load(RES/'lock.json')['prep'],
        growth_worker_seconds=dict(donor_load=s,construct_score_check=t-s,paths=len(plans)*8),
        production_elapsed=reg['finish']-reg['start'],end=reg['finish'],closing=digest(RES/'production.json'))
def validate():
    assert not (W/'closed.json').exists()
    assert not (W/'stop').exists()
    result=costs()
    assert result['totals']['finished']==result['totals']['accepted']
    assert result['totals']['analysis']==6144 and result['totals']['duplicate']==96+24+128
    if (RES/'resources.json').exists():assert result==load(RES/'resources.json')
    else:put(RES/'resources.json',result)
    print(dict(result['totals']),result['min_free'],stamp())
if __name__=='__main__':validate()
