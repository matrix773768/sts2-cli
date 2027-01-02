"""Cost at the parent clock. Charge every closed shard and attribute ancillary files exactly once."""
from contract2 import *
from bisect import bisect_left
def measured(tag,hold=1_500_000_000,tail=2100):
    root=W/'runs'/tag
    spec=read(root/'open.json')
    assert spec['spec']['publish']
    rows=[read(p)for p in sorted(root.glob('[0-9]*.json'))]
    ends=[r['end_s']for r in rows]
    assert rows and all(b['start_s']>=a['end_s']for a,b in zip(rows,rows[1:]))
    for p in (W/'meter').glob('produce2-*.jsonl'):
        with p.open('rb')as f:
            if orjson.loads(f.readline())['args'][1]==tag:log=p;break
    trace=[orjson.loads(s)for s in log.read_bytes().splitlines() if s.endswith(b'}')]
    assert trace[-1].get('drained')and not trace[-1]['active']
    t0=trace[0]['elapsed'];stop=trace[-1]['elapsed']
    add=[log]+list(root.glob('*.json'))+list(root.glob('*.gz'))
    for folder in [H/'hosts',W/'incidents',W/'transport']:
        add.extend(f for f in folder.rglob('*')if f.is_file() and t0<=f.stat().st_mtime-START['t0']<=stop+.1)
    for v in rows:v.update(charges=0)
    charged=set()
    for p in add:
        s=p.stat();q=(s.st_dev,s.st_ino)
        if q in charged:continue
        charged.add(q)
        i=min(bisect_left(ends,s.st_mtime-START['t0']),len(rows)-1)
        rows[i]['charges']+=alloc(p)
    for v in rows:
        v['persistent_B']+=v['charges']
    assert digest(W/'brief/meter.py')=='8a70de7ce438999dfc89789fcb9fbba6bdb17f0805eadc4ea5e400b2f76471a5'
    sys.path.insert(0,str(W/'brief'));import meter
    a=stamp();req=dict(config=rows[0]['config'],elapsed_s=a['elapsed'],tail_s=tail,free_B=a['free'],
        reserve_B=75*GB,other_peak_B=hold,batches=rows)
    result=meter.forecast(req)
    result.update(cpu=sum(x['cpu']for x in rows),cold_s=rows[0]['start_s']-t0,
        cold_C_per_s=result['totals']['train_c']/(stop-t0),job_s=stop-t0,job_cpu=trace[-1]['cpu'],
        active=sum(x['active']for x in rows),proof=sum(x['proof']for x in rows),p95_max=max(x['p95']for x in rows),
        peak=max(x['peak']for x in trace),min_free=min(x['free']for x in trace),min_ram=min(x['ram']for x in trace),
        first_s=rows[0]['end_s']-t0,drained=trace[-1].get('drained',False))
    return dict(spec=spec['spec'],input=req,estimate=result)
def run(*tags):
    for tag in tags:
        data=measured(tag)
        print(tag,data['estimate'])
        assert data['estimate']['drained']
        publish(W/'speed'/f'{tag}-{time.time_ns()}.json',data)
