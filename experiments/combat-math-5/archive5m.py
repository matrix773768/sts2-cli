"""One-way closure. No overwrite and no cleanup."""
from ctx5 import *
from pairs5m import verify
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
    t=now();gate()['volumes']['C:']
    assert Z5==assets.ROOT/'experiment-logs/combat-math-5/run01'and Z5==Z5.resolve()
    verify()
    assert git("rev-parse","HEAD")==BASE5
    for k,h in read(D5/"REVIEW.json")["csv"].items():assert hashfile(D5/k)==h
    assert not git('diff','--cached','--name-only')
    for p in ['REPORT.md','DESIGN.md','REPRODUCE.md','COSTS.csv','ROOTS.csv','PAIRS.csv','WINDOWS.csv','HANDS.csv','OUTCOMES.csv','PILOT.csv','FORCED.csv','STATES.csv','NATIVE.csv','UNITS.csv','REUSE.csv','TIMING.csv','REVIEW.json','RESOURCES.json']:
        assert (D5/p).is_file()
    assert (H5/'README.md').exists()
    index=Z5/'assets.jsonl.gz';seal=Z5/'closed.json';manifest=H5/'manifest.json'
    target=W/'CombatLab25/COMBAT-MATH-5-results.zip';sig=target.with_suffix('.zip.sha256')
    sums=D5/'SHA256SUMS.txt'
    for p in [index,seal,manifest,target,sig,sums]:assert not p.exists(),p
    assert read(D5/'REVIEW.json')['lock']==hashfile(Z5/'lock.json')
    allfiles=sorted(paths(Z5));totals=Counter()
    lines=[]
    for p in allfiles:
        role='rebuild'if p.name=='code.rs'and (Z5/'build')in p.parents else'protected'
        item=assets.entry(p);lines.append(raw(dict(item,role=role))+b'\n')
        totals[role]+=item['size']
    assert allfiles==sorted(paths(Z5))
    put5(index,b''.join(lines))
    light=sorted([*paths(H5),*paths(D5)])
    lh={p.relative_to(R).as_posix():assets.sha(p) for p in light}
    ref=assets.entry(index);assets.verify(ref)
    root=Z5.relative_to(assets.ROOT).as_posix()
    head=git('rev-parse','HEAD')
    info=dict(task='combat-math-5',base=head,at=t,complete=now(),files=len(lines),index=ref,
        protected=totals['protected'],rebuildable=totals['rebuild'],private_cache=0,light=lh,freed=0,free=gate()['volumes']['C:'],
        purpose='Cost and successor study on two fixed decks with paired native review. Local evidence, no training, no promotion.',
        keep='Protect logs, failures, original binary and locks. Generated Rust can be rebuilt. No cleanup authorized.')
    put5(seal,info)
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
