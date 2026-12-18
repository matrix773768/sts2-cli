"""Seal the effective trajectories and all evidence, including superseded and failed attempts."""
from hub import *
from scratch_ce1 import verify_locked
import rp_seal12
DOC=REPO/'docs/combat-explore-1-results.md'
EXCLUDED=('closed.json','inventory.json.gz')
DESIGN=REPO/'docs/combat-exploration-design.md'
def source():
    for row in (D1/'SHA256SUMS').read_text('utf8').splitlines():
        h,name=row.split('  ')
        if name=='COMBAT-EXPLORATION-DESIGN.md':
            assert hashlib.sha256(DESIGN.read_bytes().replace(b'\r\n',b'\n')).hexdigest()==h
        else:assert sha(D1/name)==h
    code=[p for p in D1.iterdir() if p.is_file()]
    def digest(p):
        if p in (DOC,DESIGN) or p.name in ('README.md','.gitattributes'):
            return hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
        return sha(p)
    return {p.relative_to(REPO).as_posix():digest(p) for p in [DOC,DESIGN,*code]}
def collect():
    rp_seal12.JOB=Z;rp_seal12.START=BEGIN
    jobs=rp_seal12.jobs()
    assert len(jobs)==len(list((Z/'tasks').iterdir())) and all(t['free_min']>105000000000 for t in jobs)
    assert {t['module'] for t in jobs if t['exit']==0}>={p.stem for p in D1.glob('rp_*.py')}
    assert not any(t['forced'] or t['final'] for t in jobs)
    for raw in (Z/'tasks').glob('*/jobs/*.json'):
        assert all(r['power']['ac']==1 for r in read(raw)['samples'])
    assert not (Z/'stop.json').exists()
    return jobs
def guard():
    assert __debug__ and power() and free()>105000000000 and not (Z/'closed.json').exists()
    physical()
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip()==BASE
def prep():
    guard()
    jobs=collect()
    report=read(L/'review.json');assert report['verified']
    assert report['shared_sources']==verify_locked()
    aux=read(L/'decomposition.json')
    assert aux['score']==sha(L/'scores.json') and aux['raw']==pin(Z/'main/natural.json.gz')
    div=list(csv.DictReader((L/'divergence.csv').open(encoding='utf8')))
    for t in aux['transfer']:
        part=[x for x in div if x['pair']==t['pair']]
        assert len(part)==64
        for k in ('eligible','scored','changed_score','changed','same_end','outcome_diff'):
            assert sum(int(v[k]) for v in part)==t[k]
    for g in TIERS:
        v=aux['survival'][g]
        assert sum(r['n'] for r in v.values())==384
        assert abs(sum(r['hp'] for r in v.values())/384-read(L/'scores.json')['comparisons']['E-G']['rooms'][g]['mean'])<1e-12
    for k,h in report['hashes'].items():assert sha(L/k)==h
    p=Z/'main';start=read(Z/'start.json');assert start['head']==BASE and start['contract']==sha(SPEC)
    scores=read(L/'scores.json');train=read(p/'trained.json')
    assert read(L/'cold.json')['train']==pin(p/'trained.json') and len(train['models'])==9
    files=[p.relative_to(Z).as_posix() for mask in ('*.json','*.json.gz','pilot/*.json','pilot/*.json.gz','main/*.json','main/*.json.gz','main/*.npz') for p in sorted(Z.glob(mask))]
    ledger={k:pin(Z/k) for k in files if k not in EXCLUDED}
    cpu=sum(t['cpu'] for t in jobs)
    duty=Counter()
    for t in jobs:duty[t['module']]+=t['cpu']
    raw=load(read(p/'checked.json')['readout'])
    paid={};wall={}
    for a in ['N','G','E','shared','physical','GN','EN','all3']:
        def accept(x):
            natural=x['source']=='natural';kind=x['kind']
            if a in ('N','G','E'):
                return (natural and not kind.endswith('_E')) if a=='N' else (kind=='shared' or kind.endswith('_'+a))
            return {'shared':kind=='shared','physical':True,'GN':natural and not kind.endswith('_E') and kind!='extra',
                    'EN':natural and kind=='shared','all3':natural and kind=='shared'}[a]
        part=[r for r in raw if accept(r)]
        paid[a]=dict(n=len(part),cpu=sum(r['cpu'] for r in part),proof=sum(r['cold'] for r in part))
    for t in jobs:
        if not t['exit']:wall[t['module']+':'+t['args']]=t['wall']
    assert paid['physical']['n']==1792
    assert paid['physical']['n']==sum(paid[k]['n'] for k in 'NGE')-paid['shared']['n']-paid['GN']['n']
    cost=dict(jobs=len(jobs),failed=sum(t['exit']!=0 for t in jobs),core_seconds=cpu,core_hours=cpu/3600,
        active_after=max(t['final'] for t in jobs),by_module=duty,job_seconds=wall,core_by_arm=paid,
        train_seconds=train['wall'],train_init=train['init'],gpu_blocks=sum(load(x)['wall'] for x in train['blocks']),
        gpu_peak_bytes=max(load(x)['gpu_peak'] for x in train['blocks']),min_free=min(t['free_min'] for t in jobs),
        confirmation=read(p/'arena.json')['wall'],natural=obj(p/'natural.json.gz')['wall'],supply=obj(p/'donor.json.gz')['wall'],
        acquisition=read(p/'roll.json')['wall'],certification=read(p/'checked.json')['wall'])
    table('jobs.csv',jobs);emit('cost.json',cost)
    index=rp_seal12.entries(Z,EXCLUDED)
    inv=stable(Z/'inventory.json.gz',index)
    out=dict(base=BASE,branch=start['branch'],policy=sha(POLICY),release=start['catalog'],weight=start['weight'],
        study=sha(SPEC),design=sha(DESIGN),handoff='09a0e11b3edf694d740a39c12f0d87789472a5368e28a9b8429b63312d7c8342',
        salt=start['salt'],ledger=ledger,ac_start=start['ac'],ac_end=power(),from_time=start['start'],
        last_job=max(t['end'] for t in jobs),jobs=len(jobs),failed=cost['failed'],
        cpu=cpu,peak_mb=max(t['peak'] for t in jobs),free_start=start['free'],free_min=cost['min_free'],
        active_after=cost['active_after'],files=len(index),bytes=sum(v[0] for v in index.values()),index=inv,
        effective='main/rechecked.json.gz',changed_policy=False,trained=True,production=read(p/'checked.json')['summary'],
        pilot=read(Z/'pilot/checked.json')['summary'],arena=scores['solo'],worlds=scores['natural']['complete'],promoted=False)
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
