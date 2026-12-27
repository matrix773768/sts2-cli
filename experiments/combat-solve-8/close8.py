"""Append-only ledger of SOLVE-8 files. Run under delivery8.py."""
from ctx8 import *
from cohort8 import verify
from pulse8 import peaks
from collections import Counter
import stat,zipfile,os
sys.path.insert(0,str(R/'tools'))
import research_assets as assets

def walk(root):
    assert root.resolve(strict=True)==root
    for parent,dirs,files in os.walk(root):
        for name in dirs+files:
            p=Path(parent)/name
            assert not p.lstat().st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT,p
        for name in files:
            p=Path(parent)/name
            assert not name.endswith(('.part','.partial','.pyc')),p
            yield p
def entry(p):
    if p==Z/'control/busy':
        assert p.stat().st_size==0
        return dict(path=p.relative_to(assets.ROOT).as_posix(),size=0,sha256=sha(b''))
    return assets.entry(p)
def writable(f,data):
    with f.open('xb')as out:out.write(data)
def checks():
    assert Z==assets.ROOT/'experiment-logs/combat-solve-8/run01'
    v=verify()
    assert v['tag']=='end8'and v['arm']=='r'
    report=read(D/'CHECK.json');assert report['seal']==hashfile(Z/'freeze.json')
    assert report['total']['All']['board']==8192
    assert git('rev-parse','HEAD')==HEAD and not git('diff','--cached','--name-only')
    assert git('branch','--show-current')=='research/m1-rep-9d2a'
    assert not git('diff',HEAD,'--','experiments/storage-7','docs/storage-7-results.md','docs/storage-7-retention.md')
    with (D/'DECISIONS.csv').open(encoding='utf8')as f:
        rows=list(csv.reader(f))
        assert all(len(r)==13 and r[-1]for r in rows)
    for f in ['REPORT.md','CONTINUITY.md','DOMAIN.md','REPRODUCE.md','PILOT.md','ROLL.md','BOUNDS.md','GOLD.md','LOCK.json',
              'STRATA.csv','SCOPE.csv','BLOCKS.csv','ACTIONS.csv','STOP-PRICE.csv','STRICT.csv','COMPARE-r.csv','PAIRED.csv','EXTRA.csv',
              'CHECK.json','MEASUREMENTS.md','RESOURCES.json','EVIDENCE.md']:
        assert (D/f).stat().st_size,f
    for name in ['DOMAIN.json','ELIGIBILITY.csv','FINAL-STRATA.csv','LIMITS.csv','OPENINGS.csv','STRICT-OPEN.csv',
                 'COST-LADDER.csv','FORKS.csv','CERTIFICATES.csv','EXTRA-PRICE.csv','TARGETS.csv','HARD-PRICE.csv',
                 'FINAL-CERT.csv','RETORT.csv','BOW.csv','SENSITIVITY.csv','ACTIONS.csv','PAIRS-BY-GROUP.csv']:
        assert (D/name).is_file() and (D/name).stat().st_size,name
    meta=read(D/'DOMAIN.json')
    assert meta['lock']==report['seal'] and meta['final']['All']['menu']==6571
    assert all(meta[key]==hashfile(path)for key,path in [('api',H/'release8.py'),('addendum',H/'admission8.py'),('data',D/'SCOPE.csv')])
    assert hashfile(H/'opencheck8.py')==read(Z/'build/explain35/meta.json')['observer']
    assert hashfile(H/'retort8.py')==read(Z/'build/retort37/meta.json')['observer']
    assert not read(D/'RESOURCES.json')['extremes']['alerts']
    from auditlight8 import inspect
    inspect(lambda n:(R/n).read_bytes(),False)
    assert (H/'README.md').is_file()
    assert not (Z/'control/hold').exists()
    for name,h in read(Z/'parent.json')['inputs'].items():assert hashfile(W/name)==h
    source=read(Z/f"build/{v['tag']}/meta.json")
    assert source['source']==libs()and all(h==hashfile(H/n)for n,h in source['driver'].items())
    assert sha((W/'storage-7/run01/closed.json').read_bytes())==watch.bill['seal']
def seal(dry):
    t=timestamp();assert gate()['volumes']['C:']
    checks()
    index=Z/'assets.jsonl.gz';done=Z/'closed.json';manifest=H/'manifest.json'
    target=W/'CombatLab25/COMBAT-SOLVE-8-results.zip';sig=target.with_suffix('.zip.sha256')
    sums=D/'SHA256SUMS.txt'
    for p in (index,done,manifest,target,sig,sums):assert not p.exists(),p
    paths=sorted(walk(Z));totals=Counter();buf=io.BytesIO()
    for p in paths:
        role='rebuild'if Z/'target'in p.parents or Z/'target-tmp'in p.parents or (Z/'diagnostic'in p.parents and 'target'in p.parts)else'protected'
        item=entry(p)
        buf.write(raw(dict(item,role=role))+b'\n')
        totals[role]+=item['size']
    assert paths==sorted(walk(Z))
    light=sorted([*walk(H),*walk(D),*walk(LIB),R/'engine/combat-math-engine.md',
                  *walk(R/'experiments/storage-7'),R/'docs/storage-7-results.md',R/'docs/storage-7-retention.md'])
    lh={p.relative_to(R).as_posix():assets.sha(p) for p in light}
    assert len(lh)==len(light)
    status=peaks()
    assert not status['alerts']
    print('indexed',len(paths),dict(totals),len(light),sum(p.stat().st_size for p in light),status,timestamp(),flush=True)
    if dry:
        print('dry only',t,timestamp(),flush=True)
        return
    save(index,buf.getvalue())
    ref=entry(index);assets.verify(ref)
    root=Z.relative_to(assets.ROOT).as_posix()
    info=dict(task='combat-solve-8',base=HEAD,at=t,complete=timestamp(),files=len(paths),index=ref,
        protected=totals['protected'],rebuildable=totals['rebuild'],private_cache=0,light=lh,free=gate()['volumes']['C:'],
        safety=status,clock=watch.start,elapsed=elapsed(),storage=watch.bill['seal'],freeze=hashfile(Z/'freeze.json'),
        purpose='A10 NoSL. One frozen pure-math player. DEV only. No training, production, promotion or new independent confirmation.',
        keep='Preserve receipts, binaries, witnesses, compact logs, rules and negative cases. Rebuild classification is not deletion authorization.')
    save(done,info)
    data=dict(experiment=info['task'],root=root,version=1,training=0,files=dict(seal=entry(done),index=ref),
        protected=info['protected'],rebuildable=info['rebuildable'],cache=0,files_count=info['files'],
        total_bytes=sum(totals.values())+done.stat().st_size+index.stat().st_size,release_bytes=0)
    for item in data['files'].values():assets.verify(item)
    writable(manifest,raw(data));light.append(manifest)
    writable(sums,''.join(assets.sha(p)+'  '+p.relative_to(R).as_posix()+'\n' for p in sorted(light)).encode());light.append(sums)
    with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED)as z:
        for p in sorted(light):z.write(p,p.relative_to(R).as_posix())
    writable(sig,(assets.sha(target)+'  '+target.name+'\n').encode())
    print(data,len(light),target,assets.sha(target),timestamp(),flush=True)
