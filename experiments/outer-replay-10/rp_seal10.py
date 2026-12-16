"""Final ledger and no-reopen seal. Run after all supervised production jobs drain."""
from domain10 import *
from metrics7 import write_csv
from concurrent.futures import ThreadPoolExecutor
OUT=HERE/'results'
def dump(name,data):
    path=OUT/name
    if name.endswith('.csv'):
        return write_csv(path,data)
    encoded=orjson.dumps(data,option=orjson.OPT_SORT_KEYS)+b'\n'
    if path.exists():assert path.read_bytes()==encoded
    else:
        t=path.with_suffix('.stage')
        t.write_bytes(encoded)
        t.rename(path)

from collections import Counter
from statistics import fmean
import gzip,json
from itertools import pairwise
from hashlib import sha256

def fileid(p):
    h=sha256()
    with p.open('rb') as f:
        for data in iter(lambda:f.read(2**20),b''):
            h.update(data)
    return h.hexdigest()

def jobs():
    rows=[]
    for root in sorted((JOB/'tasks').iterdir()):
        j,=root.glob('jobs/*.json')
        task=read(j)
        assert task['active_after']==0 and not task['forced'] and not task['deadline_fired']
        obs=task['samples']
        assert all(t['power']['ac']==1 for t in obs)
        dt=[b['epoch']-a['epoch'] for a,b in pairwise(obs)]
        def current(k):
            return datetime.fromtimestamp(task[k],START.tzinfo).isoformat(timespec='seconds')
        rows.append(dict(name=root.name,module=task['module'],args=' '.join(task['args']),
            start=current('start'),end=current('stop'),wall=task['stop']-task['start'],cpu=task['cpu'],
            peak=task['peak_mb'],gap=max(dt,default=0),free_min=min(t['free_bytes'] for t in obs),
            samples=len(obs),exit=task['exit'],final=task['active_after'],forced=int(task['forced']),
            evidence=sha(j),log=sha(root/task['log']),version=sha(root/'code.json')))
    return rows

def count():
    r=jobs()
    dump('jobs.csv',r)
    primary=sum(t['cpu'] for t in r)
    by=Counter()
    for x in r:
        by[x['module']]+=x['cpu']
    times=[orjson.loads(line) for p in (JOB/'meters').glob('*.jsonl') for line in p.read_bytes().splitlines()]
    assert all(t['ac'] for t in times)
    out=dict(total_cpu=primary,cpu_hours=primary/3600,by_module=dict(by),n=len(r),
        historical_failures=[t['name'] for t in r if t['exit']],failed_cpu=sum(t['cpu'] for t in r if t['exit']),
        power_ac=True,first=read(JOB/'start.json')['sample']['free_bytes'],
        available_min=min(min(v['free_min'] for v in r),min(t['free'] for t in times)),
        task_samples=sum(x['samples'] for x in r),meter_samples=len(times),measured_peak=max(t['logical'] for t in times),
        max_job_gap=max(t['gap'] for t in r),max_active_after=max(x['final'] for x in r),
        final_meter=times[-1]['at'])
    assert out['available_min']>110000000000 and out['measured_peak']<CAP
    dump('cost.json',out)
    print('cost',out,flush=True)
    return out

def before():
    assert not (JOB/'closed.json').exists()
    assert power() and not (JOB/'stop.json').exists()
    active=[p.name for p in (JOB/'tasks').iterdir() if not list(p.glob('jobs/*.json'))]
    print('still active',active,flush=True)
    assert len(active)==1 and active[0].startswith('rp_capacity10-')
    assert not list(OUT.glob('*.stage'))
    from rp_pack10 import PHASES,phasefile,observe
    include=read(OUT/'coverage.json')['five']
    for role,phases in PHASES.items():
        if role=='five' and not include:continue
        for g in phases:
            assert observe(g)['ref']==pin(phasefile(g))
            if role=='held':assert read(OUT/('choose-'+g+'.json.gz'))['evidence']==sha(OUT/('observations-'+g+'.json.gz'))
    for filename in ('config.json','pilot.json.gz','held.json.gz','five.json.gz','checks.json','keys.csv','nodes.csv',
                     'paired.csv','dose_summary.csv','costs.csv','cases.json.gz','noise_summary.csv','high_paired.csv'):
        assert (OUT/filename).is_file()
    assert any(v['exit']==0 and v['module']=='rp_verify10' and '--local' in v['args'] and '--setup' not in v['args'] for v in
               (read(p) for p in (JOB/'tasks').glob('*/jobs/*.json')))
    assert not list((JOB/'samples').rglob('*.stage'))
    save(JOB/'finish-watch.json',dict(at=now().isoformat(),reason='all production and evidence complete'))

def index():
    sealed()
    assert sha(CONTRACT)==read(JOB/'start.json')['contract']
    assert not (JOB/'closed.json').exists() and (JOB/'finish-watch.json').exists()
    cost=count()
    paths=[p for p in sorted(JOB.rglob('*')) if p.is_file() and p.relative_to(JOB).as_posix() not in ('inventory.json.gz','closed.json')]
    def item(p):
        return (p.relative_to(JOB).as_posix(),[p.stat().st_size,fileid(p)])
    with ThreadPoolExecutor(6) as pool:
        entries=dict(pool.map(item,paths))
    out=JOB/'inventory.json.gz'
    if out.exists():
        assert read(out)==entries
    else:
        save(out,entries)
    print('inventory',len(entries),sum(v[0] for v in entries.values()),sha(out),flush=True)

def finish():
    assert (JOB/'inventory.json.gz').is_file() and not (JOB/'closed.json').exists()
    assert not (JOB/'stop.json').exists() and power()
    cost=read(OUT/'cost.json')
    assert len(jobs())==cost['n']
    manifest={p.relative_to(OUT).as_posix():fileid(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='manifest.json'}
    dump('manifest.json',manifest)
    files=read(JOB/'inventory.json.gz')
    assert len(files)>1000
    entries=[p for p in HERE.iterdir() if p.suffix in ('.py','.rs')]
    used=sum(t[0] for t in files.values())+(JOB/'inventory.json.gz').stat().st_size
    repo=sum(p.stat().st_size for p in HERE.rglob('*') if p.is_file())
    assert used+repo<CAP and now()<END
    seal=dict(base=HEAD,start=START.isoformat(),end=now().isoformat(),active_after=0,automatic_promotion=False,
        manifest=sha(OUT/'manifest.json'),inventory=sha(JOB/'inventory.json.gz'),logical_before_close=used,
        repo_at_close=repo,free=shutil.disk_usage(JOB).free,cost=cost,code={p.name:sha(p) for p in entries})
    save(JOB/'closed.json',seal)
    print('closed',seal['end'],used,repo,seal['free'],seal['manifest'],sha(JOB/'closed.json'))

if __name__=='__main__':
    {'drain':before,'index':index,'close':finish}[sys.argv[1]]()
