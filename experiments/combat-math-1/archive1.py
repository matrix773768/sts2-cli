"""One-way closure. No overwrite and no cleanup."""
from ctx import *
from freeze import checkdeps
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
    t=now();safe1()
    assert M==assets.ROOT/'experiment-logs/combat-math-1/run01'and M==M.resolve()
    lock=frozen();assert pinned(lock)
    deps=checkdeps()
    assert all(d==deps[k]for k,d in lock['code_and_cfg'].items()if k!='files')
    assert not git('diff','--cached','--name-only')
    for p in ['REPORT.md','ARCHITECTURE.md','COVERAGE.md','VERIFY.md','REPRODUCE.md','CONTROL.json','CELLS.csv']:
        assert (MD/p).is_file()
    assert (HERE/'README.md').exists()
    index=M/'assets.jsonl.gz';seal=M/'closed.json';manifest=HERE/'manifest.json'
    target=W/'CombatLab25/COMBAT-MATH-1-results.zip';sig=target.with_suffix('.zip.sha256')
    sums=MD/'SHA256SUMS.txt'
    for p in [index,seal,manifest,target,sig,sums]:assert not p.exists(),p
    assert read(M/'review-final.json')['lock']==hashfile(M/'freeze.json')
    allfiles=sorted(paths(M));totals=Counter()
    lines=[]
    for p in allfiles:
        role='rebuild'if p.name=='code.rs'and (M/'build')in p.parents else'protected'
        item=assets.entry(p);lines.append(raw(dict(item,role=role))+b'\n')
        totals[role]+=item['size']
    assert allfiles==sorted(paths(M))
    put1(index,b''.join(lines))
    light=sorted([*paths(HERE),*paths(MD)])
    lh={p.relative_to(R).as_posix():assets.sha(p) for p in light}
    ref=assets.entry(index);assets.verify(ref)
    root=M.relative_to(assets.ROOT).as_posix()
    head=git('rev-parse','HEAD')
    info=dict(task='combat-math-1',base=head,at=t,complete=now(),files=len(lines),index=ref,
        protected=totals['protected'],rebuildable=totals['rebuild'],private_cache=0,light=lh,freed=0,free=safe1(),
        purpose='Controlled and DEV-only public combat transfer audit. Local evidence, no training, no promotion.',
        keep='Protect logs, failures, original binary and locks. Generated Rust can be rebuilt. No cleanup authorized.')
    put1(seal,info)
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
