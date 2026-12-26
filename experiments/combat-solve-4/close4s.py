"""One-way closure. No overwrite and no cleanup."""
from ctx4s import *
from freeze4s import locked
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
    assert Z4s==assets.ROOT/'experiment-logs/combat-solve-4/run01'and Z4s==Z4s.resolve()
    locked()
    assert read(D4s/'REVIEW.json')['files']=={n:hashfile(H4s/n) for n in read(D4s/'REVIEW.json')['files']}
    assert git("rev-parse","HEAD")==BASE4s
    for k,h in read(D4s/"REVIEW.json")["csv"].items():assert hashfile(D4s/k)==h
    assert not git('diff','--cached','--name-only')
    for p in ['REPORT.md','DESIGN.md','REPRODUCE.md','REVIEW.json','RESOURCES.json','BATTLES.csv','SCOPE.csv','RELEASE.csv','EVENTS.csv','GATES.csv','COST.csv','MICRO.csv','TRACES.csv','QUOTES.csv','LINEAGE.json','ENGINE.md']:
        assert (D4s/p).is_file()
    assert (H4s/'README.md').exists()
    index=Z4s/'assets.jsonl.gz';seal=Z4s/'closed.json';manifest=H4s/'manifest.json'
    target=W/'CombatLab25/COMBAT-SOLVE-4-results.zip';sig=target.with_suffix('.zip.sha256')
    sums=D4s/'SHA256SUMS.txt'
    for p in [index,seal,manifest,target,sig,sums]:assert not p.exists(),p
    assert read(D4s/'REVIEW.json')['lock']==hashfile(Z4s/'lock.json')
    allfiles=sorted(paths(Z4s));totals=Counter()
    lines=[]
    for p in allfiles:
        role='rebuild'if p.name=='code.rs'and (Z4s/'build')in p.parents else'protected'
        item=assets.entry(p);lines.append(raw(dict(item,role=role))+b'\n')
        totals[role]+=item['size']
    assert allfiles==sorted(paths(Z4s))
    put4s(index,b''.join(lines))
    light=sorted([*paths(H4s),*paths(D4s),*paths(LIB)])
    lh={p.relative_to(R).as_posix():assets.sha(p) for p in light}
    ref=assets.entry(index);assets.verify(ref)
    root=Z4s.relative_to(assets.ROOT).as_posix()
    head=git('rev-parse','HEAD')
    info=dict(task='combat-solve-4',base=head,at=t,complete=now(),files=len(lines),index=ref,
        protected=totals['protected'],rebuildable=totals['rebuild'],private_cache=0,light=lh,freed=read(Z4s/'cleanup.json')['logical'],free=gate()['volumes']['C:'],
        purpose='Standalone no_std combat math library and public terminal beam, native DEV combat and independent replay. Local evidence, no training, no promotion.',
        keep='Protect logs, failures, original binary and locks. Cargo scratch was removed before seal. No further cleanup authorized.')
    put4s(seal,info)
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
