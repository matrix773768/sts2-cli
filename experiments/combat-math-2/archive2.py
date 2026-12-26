"""One-way closure. No overwrite and no cleanup."""
from cm2 import *
from init2 import parents
import stat,zipfile
sys.path.insert(0,str(R/'tools'))
import research_assets as assets
def paths(d):
    for p in d.rglob('*'):
        assert not p.lstat().st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT
        if p.is_file():
            assert not p.name.endswith(('.part','.partial','.pyc')) and p.resolve()==p
            yield p
def final():
    t=now();safe()
    assert Z2==assets.ROOT/'experiment-logs/combat-math-2/run01'and Z2==Z2.resolve()
    lock=unlock();assert parents()==lock["source_and_binary_sha256"]["parents"]
    assert not git('diff','--cached','--name-only')
    for p in ['REPORT.md','DESIGN.md','COVERAGE.md','EQUIV.md','REPRODUCE.md','PERF.md','CASES.md','MAIN.json','PLAN.csv','BATTLES.csv','REVIEW.json']:
        assert (D2/p).is_file()
    assert (H2/'README.md').exists()
    index=Z2/'assets.jsonl.gz';seal=Z2/'closed.json';manifest=H2/'manifest.json'
    target=W/'CombatLab25/COMBAT-MATH-2-results.zip';sig=target.with_suffix('.zip.sha256')
    sums=D2/'SHA256SUMS.txt'
    for p in [index,seal,manifest,target,sig,sums]:assert not p.exists(),p
    assert read(Z2/'review-final.json')['lock']==hashfile(Z2/'freeze.json')
    allfiles=sorted(paths(Z2));totals=Counter()
    lines=[]
    for p in allfiles:
        role='rebuild'if p.name=='code.rs'and (Z2/'build')in p.parents else'protected'
        item=assets.entry(p);lines.append(raw(dict(item,role=role))+b'\n')
        totals[role]+=item['size']
    assert allfiles==sorted(paths(Z2))
    save(index,b''.join(lines))
    light=sorted([*paths(H2),*paths(D2)])
    lh={p.relative_to(R).as_posix():assets.sha(p) for p in light}
    ref=assets.entry(index);assets.verify(ref)
    root=Z2.relative_to(assets.ROOT).as_posix()
    head=git('rev-parse','HEAD')
    info=dict(task='combat-math-2',base=head,at=t,complete=now(),files=len(lines),index=ref,
        protected=totals['protected'],rebuildable=totals['rebuild'],private_cache=0,light=lh,freed=0,free=safe(),
        purpose='Controlled and DEV-only public combat transfer audit. Local evidence, no training, no promotion.',
        keep='Protect logs, failures, original binary and locks. Generated Rust can be rebuilt. No cleanup authorized.')
    save(seal,info)
    data=dict(experiment=info['task'],root=root,version=1,training=0,files=dict(seal=assets.entry(seal),index=ref),
        protected=info['protected'],rebuildable=info['rebuildable'],cache=0,files_count=info['files'],
        total_bytes=sum(totals.values())+seal.stat().st_size+index.stat().st_size,release_bytes=0)
    for ref in data['files'].values():assets.verify(ref)
    with manifest.open('xb')as f:f.write(raw(data))
    light.append(manifest)
    with sums.open('x',encoding='utf8',newline='')as f:
        for p in sorted(light):f.write(assets.sha(p)+'  '+p.relative_to(R).as_posix()+'\n')
    light.append(sums)
    with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED)as z:
        for p in sorted(light):z.write(p,p.relative_to(R).as_posix())
    with sig.open('x',encoding='utf8',newline='')as f:f.write(assets.sha(target)+'  '+target.name+'\n')
    print(data,len(light),target,assets.sha(target),now())
if __name__=='__main__':final()
