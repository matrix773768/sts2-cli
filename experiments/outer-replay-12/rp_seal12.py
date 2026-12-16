"""Single-use seal for this closed study. Does not invoke an experimental worker."""
from domain12 import *
from rp_table12 import RES,emit,table,fast
from rp_meter12 import measure
from rp_pool5 import put5
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import pairwise
import time,gc

def fileid(p):
    with p.open('rb') as f:
        h=sha256()
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def entries(base,exclude=()):
    todo=[]
    def visit(path):
        with os.scandir(path) as listing:
            for f in listing:
                assert not f.stat(follow_symlinks=False).st_file_attributes&1024
                if f.is_dir(follow_symlinks=False):visit(f.path)
                else:
                    p=Path(f.path)
                    if p.relative_to(base).as_posix() not in exclude:
                        assert p.suffix not in ('.stage','.tmp','.part'),p
                        todo.append(p)
    visit(base)
    def item(p):return p.relative_to(base).as_posix(),[p.stat().st_size,fileid(p)]
    with ThreadPoolExecutor(4) as pool:
        return dict(pool.map(item,sorted(todo)))

def jobs():
    rows=[]
    for root in sorted((JOB/'tasks').iterdir()):
        j,=root.glob('jobs/*.json')
        task=fast(j)
        assert task['active_after']==0 and not task['forced'] and not task['deadline_fired']
        obs=task['samples']
        assert all(t['power']['ac']==1 for t in obs)
        dt=[b['epoch']-a['epoch'] for a,b in pairwise(obs)]
        def current(k):
            return datetime.fromtimestamp(task[k],START.tzinfo).isoformat(timespec='seconds')
        rows.append(dict(name=root.name,module=task['module'],args=' '.join(task['args']),
            start=current('start'),end=current('stop'),wall=task['stop']-task['start'],cpu=task['cpu'],
            peak=task['peak_mb'],gap=max(dt,default=0),free_min=min(t['free_bytes'] for t in obs),
            commit_min=min(t['mem']['commit_free'] for t in obs),ram_min=min(t['mem']['free'] for t in obs),
            samples=len(obs),exit=task['exit'],final=task['active_after'],forced=int(task['forced']),
            evidence=fileid(j),log=fileid(root/task['log']),version=fileid(root/'code.json')))
    return sorted(rows,key=lambda v:v['start'])

def ledger():
    rows=jobs()
    versions={x['module'] for x in rows if not x['exit']}
    for k in ['rp_native12','rp_predict12','rp_learn12','rp_second12','rp_cross12','rp_report12',
              'rp_learning_results12','rp_transfer_results12','rp_meter12','rp_archive12']:
        assert k in versions,k
    table('jobs.csv',rows)
    cpu=sum(t['cpu'] for t in rows)
    by=Counter()
    for x in rows:by[x['module']]+=x['cpu']
    times=[orjson.loads(line) for p in sorted((JOB/'meters').glob('*.jsonl')) for line in p.read_bytes().splitlines()]
    assert all(t['ac'] for t in times)
    table('meters.csv',[dict(at=t['at'],allocated=t['allocated'],logical=t['logical'],free=t['free'],n=t['n'],
           active=[x.split('-')[0] for x in t['active']],external=t.get('external_net_Bps'),busy=t.get('busy',0)) for t in times])
    disk={}
    for t in times:
        for k,v in t['groups'].items():disk[k]=max(v,disk.get(k,0))
    for row in rows:
        snapshots=[t for t in times if row['name'] in t['active']]
        row['measured_peak']=max((t['allocated'] for t in snapshots),default=None)
    table('peaks.csv',[dict(job=v['name'],peak=v['measured_peak']) for v in rows])
    overview=dict(total_cpu=cpu,cpu_hours=cpu/3600,by_module=by,n=len(rows),
        failures=[t['name'] for t in rows if t['exit']],failed_cpu=sum(t['cpu'] for t in rows if t['exit']),
        power_ac=True,first=fast(JOB/'start.json')['sample']['free_bytes'],
        available_min=min(min(v['free_min'] for v in rows),min(t['free'] for t in times)),
        task_samples=sum(x['samples'] for x in rows),meter_samples=len(times),peak_allocated=max(t['allocated'] for t in times),
        peak_logical=max(t['logical'] for t in times),peaks=disk,commit_free_min=min(x['commit_min'] for x in rows),
        ram_free_min=min(x['ram_min'] for x in rows),max_job_gap=max(t['gap'] for t in rows),
        max_active_after=max(x['final'] for x in rows),final_meter=times[-1]['at'])
    assert overview['available_min']>FLOOR+SAFE+EXTERNAL and not (JOB/'fallback.json').exists()
    emit('cost.json',overview)
    return overview

def seal():
    assert not (JOB/'closed.json').exists() and not (JOB/'stop.json').exists()
    assert power() and (JOB/'finish-watch.json').exists() and now()<DRAIN
    assert sha(CONTRACT)==fast(JOB/'start.json')['contract'] and sha(POLICY)==fast(JOB/'start.json')['policy']
    assert not [p for p in (JOB/'tasks').iterdir() if not list(p.glob('jobs/*.json'))]
    sealed()
    a=REPO.parent/'storage-1a'
    meta=fast(a/'start.json')
    assert meta['start']==START.timestamp() and meta['close']==END.timestamp()
    for name,h in meta['files'].items():assert fileid(CONTRACT if name.endswith('.md') else HERE/'reference'/name)==h
    for name,h in fast(JOB/'design/rules.json')['scripts'].items():assert fileid(HERE/name)==h
    for name in ['primary.json','paired_worlds.csv','transfer.csv','models.csv','denominators.csv','questions.json.gz',
        'effects.csv','exploration.csv','coverage.json','lineages.csv','historical_recovery.csv','exposure.json.gz',
        'audit.json','curves.csv','noise.json','source_worlds.csv','panel.npz','frozen.json','sensitivity.csv']:
        assert (RES/name).is_file(),name
    cost=ledger()
    print('jobs',cost['n'],cost['cpu_hours'],cost['available_min'],cost['failures'],flush=True)
    manifest={name:r[1] for name,r in entries(RES,['manifest.json']).items()}
    emit('manifest.json',manifest)
    idx=entries(JOB,['closed.json','inventory.json.gz'])
    inv=JOB/'inventory.json.gz'
    if not inv.exists():put5(inv,idx)
    assert fast(inv)==idx
    print('inventory',len(idx),fileid(inv),flush=True)
    del idx
    gc.collect()
    _,alloc=measure({})
    assert not alloc.get('busy')
    assert now()<END and power() and shutil.disk_usage(JOB).free>FLOOR+SAFE
    info=dict(base=HEAD,start=START.isoformat(),end=now().isoformat(),elapsed_monotonic=time.monotonic()-meta['mono'],
        active_after=0,automatic_promotion=False,manifest=fileid(RES/'manifest.json'),inventory=fileid(inv),
        storage=sha(a/'closed.json'),contract=sha(CONTRACT),policy=sha(POLICY),rules=sha(JOB/'design/rules.json'),
        allocation_before_close=alloc,free=shutil.disk_usage(JOB).free,cost=cost,
        code={p.name:fileid(p) for p in sorted(HERE.glob('*.py'))})
    assert info['elapsed_monotonic']<36000
    put5(JOB/'closed.json',info)
    print('closed',info['end'],info['free'],alloc['allocated'],info['manifest'],sha(JOB/'closed.json'),flush=True)
if __name__=='__main__':seal()
