"""Single-use private ledger and public manifest, with no active workers."""
from base14 import *
from rp_seal12 import entries,jobs,fileid
from rp_meter12 import measure
from collections import Counter

def ledger():
    rows=jobs()
    done={x['module'] for x in rows if x['exit']==0}
    required={'rp_'+k+'14' for k in ['meter','encode','evidence','balance','baseline','pilot','lock',
              'train','lookback','score','audit','context','report','read','charts','inspect','post']}
    assert done==required,(done-required,required-done)
    totals=Counter()
    for row in rows:
        totals[row['module']]+=row['cpu']
        assert not row['final'] and not row['forced']
        if row['module']=='rp_train14':assert row['end']<CUTOFF.isoformat()
    table('jobs.csv',rows)
    snapshots=[orjson.loads(line) for p in sorted((JOB/'meters').glob('*.jsonl')) for line in p.read_bytes().splitlines()]
    assert all(t['ac'] for t in snapshots)
    table('meters.csv',[dict(at=t['at'],allocated=t['allocated'],logical=t['logical'],free=t['free'],n=t['n'],
           active=[x.split('-')[0] for x in t['active']],external=t.get('external_net_Bps'),busy=t.get('busy',0)) for t in snapshots])
    peak=dict(pilot=read(RES/'pilot.json')['peak'],fit=read(JOB/'selection.json')['peak'],audit=read(RES/'cold.json')['peak'])
    summary=dict(cpu_hours=sum(totals.values())/3600,by_module=totals,n=len(rows),preflight_launcher_errors=3,
        failures=[t['name'] for t in rows if t['exit']],failed_cpu=sum(t['cpu'] for t in rows if t['exit']),
        power_ac=True,first=META['free'],peak_cuda_allocated=max(peak.values()),cuda_jobs=peak,
        available_min=min(min(v['free_min'] for v in rows),min(t['free'] for t in snapshots)),
        task_samples=sum(x['samples'] for x in rows),meter_samples=len(snapshots),peak_allocated=max(t['allocated'] for t in snapshots),
        peak_logical=max(t['logical'] for t in snapshots),commit_free_min=min(x['commit_min'] for x in rows),
        ram_free_min=min(x['ram_min'] for x in rows),max_job_gap=max(t['gap'] for t in rows),
        max_active_after=max(x['final'] for x in rows),final_meter=snapshots[-1]['at'])
    assert summary['available_min']>112000000000 and summary['peak_allocated']<4e9
    emit('cost.json',summary)
    return summary

def seal():
    fixed()
    safe(False)
    assert (JOB/'finish-watch.json').exists() and not (JOB/'fallback.json').exists()
    assert HEAD==subprocess.check_output(['git','rev-parse','HEAD'],cwd=HOME,text=True).strip()
    assert sha(LOCK14)==read(RES/'summary.json')['protocol']==read(JOB/'selection.json')['protocol']
    assert read(RES/'recalculation.json')['summary']==sha(RES/'summary.json')
    assert read(RES/'recalculation.json')['script']==sha(HOME/'verify14.py')
    assert read(RES/'cold.json')['weights']==432
    assert read(JOB/'scores.json')['selection']==sha(JOB/'selection.json')
    for k,h in read(LOCK14)['scripts'].items():assert sha(HOME/k)==h
    for k,h in read(LOCK14)['sources'].items():assert sha(RES/k)==h
    for k,h in read(JOB/'scores.json')['outputs'].items():assert sha(RES/k)==h
    for item in ['summary.json','held.npz','transfer.npz','choices.csv','metrics.csv','interactions.csv',
            'seeds.csv','paired_worlds.csv','stopping.csv','cross_root.csv','comparisons.csv',
            'trajectory.png','effects.png','lookback.csv','lookback_paired.csv','cold.csv','curve.csv',
            'updates.npz','pairs.json','protocol.json','held_worlds.npz','transfer_worlds.npz']:
        assert (RES/item).is_file(),item
    cost=ledger()
    code={p.name:fileid(p) for p in sorted(HOME.glob('*.py'))}
    emit('sources.json',code)
    emit('manifest.json',{n:x[1] for n,x in entries(RES,['manifest.json']).items()})
    print('ledger',cost['cpu_hours'],cost['available_min'],cost['failures'],flush=True)
    listing=entries(JOB,['inventory.json.gz','closed.json'])
    index=JOB/'inventory.json.gz'
    if not index.exists():put(index,listing)
    assert fast(index)==listing
    _,alloc=measure({})
    assert not alloc.get('busy') and alloc['allocated']<4e9
    fixed()
    safe(False)
    info=dict(base=HEAD,start=START.isoformat(),end=now().isoformat(),elapsed_monotonic=elapsed(),
         active_after=0,automatic_promotion=False,manifest=fileid(RES/'manifest.json'),inventory=fileid(index),
         contract=sha(CONTRACT),policy=sha(POLICY),protocol=sha(LOCK14),allocation_before_close=alloc,
         free=shutil.disk_usage(JOB).free,cost=cost,code=code,files=len(listing),new_battles=0)
    put(JOB/'closed.json',info)
    print('closed',info['end'],info['free'],len(listing),alloc['allocated'],info['manifest'],sha(JOB/'closed.json'),flush=True)
if __name__=='__main__':seal()
