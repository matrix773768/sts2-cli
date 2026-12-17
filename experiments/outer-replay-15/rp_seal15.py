"""Local one-way archive after all supervised process trees report zero active children."""
from lab15 import *
from rp_seal12 import jobs,entries,fileid
from collections import Counter

def cost():
    rows=jobs()
    names={x['module'] for x in rows if x['exit']==0}
    assert {'rp_'+k+'15' for k in ('domains','roots','meter','score','fights','lock','review','novel','lineage','report','verify')}<=names
    assert all(not x['forced'] and x['final']==0 for x in rows)
    assert all(x['end']<CUTOFF.isoformat() for x in rows if x['module']=='rp_fights15')
    totals=Counter()
    for row in rows:totals[row['module']]+=row['cpu']
    table('jobs.csv',rows)
    scans=[orjson.loads(line) for p in sorted((JOB/'meters').glob('*.jsonl')) for line in p.read_bytes().splitlines()]
    assert scans and all(x['ac'] for x in scans)
    table('meters.csv',[dict(at=t['at'],allocated=t['allocated'],logical=t['logical'],free=t['free'],n=t['n'],
        active=[x.split('-')[0] for x in t['active']],external=t.get('external_net_Bps'),busy=t.get('busy',0)) for t in scans])
    low=min(min(x['free_min'] for x in rows),min(x['free'] for x in scans))
    summary=dict(cpu_hours=sum(totals.values())/3600,by_module=totals,n=len(rows),
        errors=[x['name'] for x in rows if x['exit']],failed_cpu=sum(t['cpu'] for t in rows if t['exit']),
        ac=True,initial_free=META['free'],min_free=low,measurements=len(scans),peak_batch_MiB=max(x['peak'] for x in rows),
        peak_allocation=max(t['allocated'] for t in scans),peak_logical=max(t['logical'] for t in scans),
        min_ram=min(x['ram_min'] for x in rows),max_gap=max(x['gap'] for x in rows),
        active_after=max(x['final'] for x in rows),final_scan=scans[-1]['at'])
    assert low>META['hard'] and summary['peak_allocation']<META['max_added']
    emit('cost.json',summary)
    return summary
def verify_links():
    fixed()
    s=read(RES/'summary.json');review=read(RES/'recalculation.json')
    assert review['summary']==sha(RES/'summary.json') and review['verifier']==sha(HERE/'verify15.py')
    assert review['script']==sha(HERE/'rp_verify15.py') and review['proof']['reader']==sha(HERE/'check15.py')
    assert review['verified_battles']==s['measurements']['total']['battles']
    assert review['proof']['sha']==s['batch']==sha(JOB/'batches/confirm.json.gz')
    assert s['prereg']==sha(RULE)==read(DOSE)['rules'] and s['dose']==sha(DOSE)
    assert s['prediction_lock']==sha(JOB/'design/confirm-questions.json.gz')
    assert sha(PLAN)==read(RULE)['partition'] and sha(RES/'weights.csv')==read(RULE)['weights']==review['weights']
    for g in ('PT','PF','T','F'):
        lineage=read(RES/f'origin-{g}.json')
        assert lineage['code']==sha(HERE/'rp_lineage15.py') and lineage['roster']==sha(JOB/'library'/f'{g}.json.gz')
    for manifest in [read(RULE)['scripts'],s['reduction']]:
        for k,v in manifest.items():assert sha(HOME/k)==v,k
    return review['verified_battles']
def seal():
    gate(0,False)
    assert (JOB/'finish-watch.json').exists() and not (JOB/'closed.json').exists()
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=HOME,text=True).strip()==HEAD
    n=verify_links()
    summary=cost()
    code={p.name:fileid(p) for p in sorted(HOME.glob('*.py'))}
    emit('sources.json',code)
    emit('manifest.json',{k:v[1] for k,v in entries(RES,['manifest.json']).items()})
    listing=entries(JOB,['inventory.json.gz','closed.json'])
    idx=JOB/'inventory.json.gz'
    if not idx.exists():put5(idx,listing)
    assert listing==fast(idx)
    _,alloc=measure({})
    assert not alloc.get('busy') and alloc['allocated']<META['max_added']
    gate(0,False)
    assert elapsed()<META['budget']
    info=dict(base=HEAD,start=START.isoformat(),end=now().isoformat(),elapsed_monotonic=elapsed(),
        contract=sha(CONTRACT),policy=sha(POLICY),active_after=0,automatic_promotion=False,
        manifest=fileid(RES/'manifest.json'),inventory=fileid(idx),protocol=sha(RULE),code=code,
        free=shutil.disk_usage(JOB).free,allocation_before_close=alloc,files=len(listing),cost=summary,
        pilot=fast(JOB/'batches/pilot.json.gz')['metrics']['total']['battles'],confirmed_sample_battles=n)
    put5(JOB/'closed.json',info)
    print('sealed',info['end'],info['free'],alloc['allocated'],n,info['manifest'],fileid(JOB/'closed.json'),flush=True)
def deep():
    a=read(JOB/'closed.json')
    assert a['inventory']==fileid(JOB/'inventory.json.gz')
    assert fast(JOB/'inventory.json.gz')==entries(JOB,['inventory.json.gz','closed.json'])
    assert a['manifest']==fileid(RES/'manifest.json')
    assert read(RES/'manifest.json')=={k:v[1] for k,v in entries(RES,['manifest.json']).items()}
    assert all(sha(HOME/k)==v for k,v in a['code'].items())
    n=verify_links()
    print('deep verified',a['files'],n,fileid(JOB/'closed.json'))
if __name__=='__main__':deep() if '--deep' in sys.argv else seal()
