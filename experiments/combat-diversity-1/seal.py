"""Seal the effective trajectories and all evidence, including superseded and failed attempts."""
from cd import *
import rp_seal12
DOC=REPO/'docs/combat-diversity-1-results.md'
EXCLUDED=('closed.json','inventory.json.gz')
def source():
    code=[p for p in D1.iterdir() if p.is_file()]
    def digest(p):
        if p in (DOC,) or p.name in ('README.md','.gitattributes'):
            return hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
        return sha(p)
    return {p.relative_to(REPO).as_posix():digest(p) for p in [DOC,*code]}
def collect():
    rp_seal12.JOB=Z;rp_seal12.START=BEGIN
    jobs=rp_seal12.jobs()
    assert len(jobs)==len(list((Z/'tasks').iterdir())) and all(t['free_min']>105000000000 for t in jobs)
    assert {t['module'] for t in jobs if t['exit']==0}>={p.stem for p in D1.glob('rp_*.py')}
    assert not any(t['forced'] or t['final'] for t in jobs)
    assert not (Z/'stop.json').exists()
    return jobs
def guard():
    assert __debug__ and power() and free()>105000000000 and not (Z/'closed.json').exists()
    physical()
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip()==BASE
def prep():
    guard()
    jobs=collect()
    report=read(L/'review.json')
    assert report['verified'] and report['tables']==pin(Z/'tables.json')
    assert report['independent']==pin(Z/'checks.json.gz')
    extra=read(L/'extra.json')
    assert extra['verified'] and extra['review']==sha(L/'review.json') and extra['context']==pin(Z/'context.json.gz')
    for k in ('screened','unused','attribution'):assert extra[k]==sha(L/(k+'.csv'))
    assert extra['exposure']==sha(L/'contexts.csv')
    start=read(Z/'start.json');assert start['head']==BASE and start['contract']==sha(SPEC)
    files=[p.relative_to(Z).as_posix() for mask in ('*.json','*.json.gz','build/*.json','pilot/*.json','main/*.json') for p in sorted(Z.glob(mask))]
    ledger={k:pin(Z/k) for k in files if k not in EXCLUDED}
    stats=read(Z/'main/verified.json')['stats'];locked=read(Z/'lock.json')
    assert stats['full']==report['full'] and len(load(locked['dispatch']))==report['n']
    costs=report['cost'];cpu=sum(t['cpu'] for t in jobs)
    jt=sum(t['wall'] for t in jobs if t['module'] in ('rp_finish','rp_repair') or t['module']=='rp_fight' and t['args']=='main')
    cost=dict(core_seconds=cpu,core_hours=cpu/3600,production_job_wall=jt,assignments_per_s=report['n']/jt,
        metered_battles=costs,shared_and_startup=cpu-costs['verification_inclusive']-costs['rejections'],
        effective_unique_hr=3600*report['unique']/cpu,hit_hr=3600*report['hit']/cpu,C_hr=3600*report['C']/cpu,
        per_distinct=cpu/report['unique'],per_cardset=cpu/report['builds'])
    assert cost['shared_and_startup']>0
    table('jobs.csv',jobs);emit('cost.json',cost)
    index=rp_seal12.entries(Z,EXCLUDED)
    inv=stable(Z/'inventory.json.gz',index)
    out=dict(base=BASE,branch=start['branch'],policy=sha(POLICY),release=start['catalog'],weight=start['weight'],
        study=sha(SPEC),salt=start['salt'],ledger=ledger,ac_start=start['ac'],ac_end=power(),from_time=start['start'],
        last_job=max(t['end'] for t in jobs),jobs=len(jobs),failed=sum(t['exit']!=0 for t in jobs),
        cpu=cpu,peak_mb=max(t['peak'] for t in jobs),free_start=start['free'],free_min=min(t['free_min'] for t in jobs),
        active_after=max(t['final'] for t in jobs),files=len(index),bytes=sum(v[0] for v in index.values()),index=inv,
        effective='effective.json',changed_policy=False,trained=False,assigned=report['n'],verified=stats,
        pilot=read(Z/'pilot/verified.json')['stats'],promoted=False)
    emit('manifest.json',out)
    print({k:out[k] for k in ('files','bytes','cpu','jobs','failed','peak_mb','free_min','active_after','last_job')},flush=True)
def check_heavy(meta):
    assert rp_seal12.entries(Z,EXCLUDED)==obj(open_pin(meta['index']))
    for ref in meta['ledger'].values():open_pin(ref)
    assert len(collect())==meta['jobs']
def close():
    guard()
    meta=read(L/'manifest.json');check_heavy(meta)
    info=dict(index=meta['index'],source=source(),results=rp_seal12.entries(L,['archive.json']),base=BASE,
              closed=now().isoformat(),minutes=(now()-BEGIN).total_seconds()/60,free=free(),promoted=False)
    ref=put(Z/'closed.json',info)
    emit('archive.json',dict(closed=ref,meta=info))
def verify():
    physical()
    a=read(L/'archive.json');m=read(open_pin(a['closed']));assert m==a['meta']
    assert rp_seal12.entries(L,['archive.json'])==m['results'] and source()==m['source']
    meta=read(L/'manifest.json');assert m['index']==meta['index'];check_heavy(meta)
    print('verified',a['closed'],meta['jobs'],m['closed'],m['minutes'],free(),flush=True)
if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    if sys.argv[1:]==['--prepare']:prep()
    elif sys.argv[1:]==['--seal']:close();verify()
    else:assert sys.argv[1:]==['--verify'];verify()
