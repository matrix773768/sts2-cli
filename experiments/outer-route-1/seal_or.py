"""Single-use archival transaction. 'check' is read only, including after closure."""
from base_or import *
from collections import Counter
from datetime import datetime,timezone,timedelta
import csv
REPORT=R/'docs/outer-route-1-results.md'
UTC8=timezone(timedelta(hours=8))
def wall(t):return datetime.fromtimestamp(t,UTC8).isoformat(timespec='seconds')
def report_hash():
    # docs/ uses the repository's Git text settings, including CRLF checkouts.
    return hashlib.sha256(REPORT.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
def index(root,omit):
    out={}
    root=root.resolve()
    for f in sorted(root.rglob('*')):
        if not f.is_file():continue
        q=f.relative_to(root).as_posix()
        if q in omit or '__pycache__' in f.parts:continue
        assert not f.is_symlink() and f.resolve().is_relative_to(root)
        assert f.suffix not in ('.part','.tmp')
        out[q]=[f.stat().st_size,digest(f)]
    return out
def account():
    cfg=load(U/'lock.json')
    logs=[orjson.loads(l) for p in sorted((U/'telemetry').glob('*.jsonl')) for l in p.read_bytes().splitlines()]
    assert all(v[2]==1 and v[1]>100e9 for v in logs)
    sizes=Counter()
    for p in U.rglob('*'):
        if p.is_file():sizes[p.relative_to(U).parts[0]]+=p.stat().st_size
    runs={}
    for name in ['control','parity','pilot','checked','measure','confirm','reverse']:
        a=load(U/(name+'.json'))
        runs[name]=dict(n=len(a['rows']),cpu_s=sum(z[5] for z in a['rows'])/1e9,
            controller_s=sum(z[6] for z in a['rows'])/1e9,ledger_bytes=sum(z[3] for z in a['rows']),
            wall=a['wall'],stamps=a['stamps'],assigned=a['assigned'],workers=a['workers'])
    start=min(load(p)['at'] for p in (U/'sessions').glob('confirm-*.json'))
    end=T['start']+runs['confirm']['stamps'][-1][2]
    span=end-start
    assert 0<span<6300 and runs['reverse']['stamps'][-1][2]<6300
    import od_identity
    assert od_identity.verify()==load(U/'identity.json')['deploy']
    assert digest(R/'configs/rep-battle-official.json')==load(U/'identity.json')['deploy']['policy']
    assert not (U/'stop').exists() and not (U.parents[1]/'outer-learn-1').exists()
    info=dict(start=wall(T['start']),deadline=wall(T['deadline']),freeze=wall(T['start']+cfg['elapsed']),
              confirm_start=wall(start),last_block=wall(end),wall_incl_repair=span,
              q_incl_repair=len(cfg['seeds'])*9/span,free_initial=T['free'],free_min=min(l[1] for l in logs),
              samples=len(logs),min_available_ram=min(l[3] for l in logs),ac=True,
              free_at_account=shutil.disk_usage(U).free,runs=runs,
              min_free_delta=T['free']-min(l[1] for l in logs),sizes=dict(sizes),external_bytes=sum(sizes.values()),
              clock_elapsed=elapsed(),time=wall(time.time()))
    put(L/'costs.json',info)
    print({k:v for k,v in info.items() if k not in ('sizes','runs')})
def publish():
    guard(False)
    assert remaining()>60 and not (U/'closed.json').exists()
    assert (L/'costs.json').exists() and (L/'review.json').exists() and REPORT.exists()
    assert load(L/'review.json')['settled']==9*load(U/'lock.json')['assigned']
    assert digest(Y/'stop-after-deploy.json')==load(U/'identity.json')['stop']
    assert not (U.parents[1]/'outer-learn-1').exists()
    external=index(U,{'closed.json','inventory.json.gz'})
    light=index(D,{'results/closed.json','results/light.json'})
    save(U/'inventory.json.gz',external)
    put(L/'light.json',dict(report=report_hash(),index=light))
    total=sum(v[0] for v in external.values())+(U/'inventory.json.gz').stat().st_size
    size=sum(v[0] for v in light.values())+(L/'light.json').stat().st_size+REPORT.stat().st_size
    manifest=dict(status='complete',job=T['id'],base=T['head'],start=wall(T['start']),deadline=wall(T['deadline']),
                  inventory=digest(U/'inventory.json.gz'),light=digest(L/'light.json'),
                  external_before_receipt=total,repo_before_receipt=size,
                  external_files=len(external),repo_files=len(light),review=digest(L/'review.json'),
                  closed_at=wall(time.time()),elapsed=elapsed(),disk_free=shutil.disk_usage(U).free,
                  mode='research only',next=None,training=False,promotion=False,push=False)
    put(U/'closed.json',manifest)
    put(L/'closed.json',manifest)
    print(manifest)
def verify():
    seal=load(U/'closed.json')
    assert seal==load(L/'closed.json')
    assert digest(L/'light.json')==seal['light'] and digest(U/'inventory.json.gz')==seal['inventory']
    light=load(L/'light.json')
    assert report_hash()==light['report']
    assert light['index']==index(D,{'results/light.json','results/closed.json'})
    assert load(U/'inventory.json.gz')==index(U,{'closed.json','inventory.json.gz'})
    print('verified',seal['job'],seal['external_files'],seal['repo_files'])
if __name__=='__main__':
    {'account':account,'publish':publish,'check':verify}[sys.argv[1]]()
