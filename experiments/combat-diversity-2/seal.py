"""Seal the effective trajectories and all evidence, including superseded and failed attempts."""
from cd import *
import rp_seal12
DOC=REPO/'docs/combat-diversity-2-results.md'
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
    details=read(L/'details.json')
    assert details['verified'] and details['review']==sha(L/'review.json')
    for name,h in details['assets'].items():assert sha(L/name)==h
    start=read(Z/'start.json');assert start['head']==BASE and start['contract']==sha(SPEC)
    assert all(sha(D1/k)==v for k,v in read(Z/'lock.json')['programs'].items())
    phases=('one','two','elite')
    files=[p.relative_to(Z).as_posix() for mask in ('*.json','*.json.gz','build/*.json','pilot/*.json',*(s+'/*.json' for s in phases)) for p in sorted(Z.glob(mask))]
    ledger={k:pin(Z/k) for k in files if k not in EXCLUDED}
    stats={s:read(Z/s/'verified.json')['stats'] for s in phases}
    raw=read(Z/'tables.json')
    for key in ('full','nested','cs'):assert sum(v[key] for v in stats.values())==report['counts'][key]
    assert sum(len(load(read(Z/(s+'.json'))['tasks'])) for s in phases)==report['n']==raw['payments']
    cpu=sum(t['cpu'] for t in jobs)
    jt=sum(t['wall'] for t in jobs if t['module']=='rp_fight' and t['args'] in phases)
    units=load(report['independent'])['units']
    cal=sum(x['paid'] for x in units if x['stage']=='one' and x['arm']=='E')
    paid2=sum(x['paid'] for x in units if x['stage']=='two')
    assert report['cpu']['two']==paid2
    lookup=sum(x['cpu'] for x in jobs if x['module']=='rp_allocate')
    r,t=raw['schemes'];n=report['pairs']
    assert r['arm']=='R' and t['arm']=='T' and r['n']==t['n']==n
    assert report['transactions']==read(Z/'two.json')['count']
    shared=r['cpu']+t['cpu']-paid2
    dif=t['hit']*r['cpu']-r['hit']*t['cpu']
    costs={}
    for k,c in [('E',cal),('E_lookup',cal+lookup),('panel_lookup',report['cpu']['one']+lookup)]:
        costs[k]=dict(upfront=c,per_entry=c/n,T_hit_hr=t['hit']*3600/(c+t['cpu']),
            comparison_cpu=c+paid2,break_even_entries=(c*n*r['hit']/dif if dif>0 and r['hit'] else None))
    cost=dict(core_seconds=cpu,core_hours=cpu/3600,production_job_wall=jt,assignments_per_s=report['n']/jt,
        verification_inclusive=report['paid'],by_phase=report['cpu'],native=report['native'],other=cpu-report['paid'],
        calibration=cal,lookup_job=lookup,amortization=costs,shared=shared,paid_panel_two=paid2,
        R=r['cpu'],T=t['cpu'],physical_savings=4*n-report['transactions'])
    assert cost['other']>0 and shared>=0
    rates=read(L/'efficiency.json')
    assert rates['evidence']==sha(L/'details.json') and rates['table']==sha(L/'uncertainty.csv')
    assert rates['calibrate']==cal and rates['lookup']==lookup and [rates[k][2] for k in ('R','T')]==[r['cpu'],t['cpu']]
    table('jobs.csv',jobs);emit('cost.json',cost)
    index=rp_seal12.entries(Z,EXCLUDED)
    inv=stable(Z/'inventory.json.gz',index)
    out=dict(base=BASE,branch=start['branch'],policy=sha(POLICY),release=start['catalog'],weight=start['weight'],
        study=sha(SPEC),salt=start['salt'],ledger=ledger,ac_start=start['ac'],ac_end=power(),from_time=start['start'],
        last_job=max(t['end'] for t in jobs),jobs=len(jobs),failed=sum(t['exit']!=0 for t in jobs),
        cpu=cpu,peak_mb=max(t['peak'] for t in jobs),free_start=start['free'],free_min=min(t['free_min'] for t in jobs),
        active_after=max(t['final'] for t in jobs),files=len(index),bytes=sum(v[0] for v in index.values()),index=inv,
        effective='tables.json',changed_policy=False,trained=False,assigned=report['n'],verified=stats,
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
