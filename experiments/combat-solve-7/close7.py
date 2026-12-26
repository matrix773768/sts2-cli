"""One-way closure. No overwrite and no cleanup."""
from ctx7 import *
from lock7 import locked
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
    assert Z==assets.ROOT/'experiment-logs/combat-solve-7/run01'and Z==Z.resolve()
    locked()
    assert read(D/'REVIEW.json')['files']=={n:hashfile(H/n) for n in read(D/'REVIEW.json')['files']}
    assert read(D/'REVIEW.json')['domain']==hashfile(D/'DOMAIN.json')
    assert git("rev-parse","HEAD")==BASE
    for k,h in read(D/"REVIEW.json")["csv"].items():assert hashfile(D/k)==h
    assert not git('diff','--cached','--name-only')
    for p in ['REPORT.md','DESIGN.md','REPRODUCE.md','REVIEW.json','RESOURCES.json','BATTLES.csv','SCOPE.csv','MOVEMENT.csv','BLOCKS.csv','POOLS.md','POOLS.csv','COST.csv','MICRO.csv','INTEGRATION.csv','QUOTES.csv','RISK.csv','DOMAIN.json','LOCK.json']:
        assert (D/p).is_file()
    assert (H/'README.md').exists()
    index=Z/'assets.jsonl.gz';seal=Z/'closed.json';manifest=H/'manifest.json'
    target=W/'CombatLab25/COMBAT-SOLVE-7-results.zip';sig=target.with_suffix('.zip.sha256')
    sums=D/'SHA256SUMS.txt'
    for p in [index,seal,manifest,target,sig,sums]:assert not p.exists(),p
    assert read(D/'REVIEW.json')['lock']==hashfile(Z/'lock.json')
    allfiles=sorted(paths(Z));totals=Counter()
    lines=[]
    for p in allfiles:
        role='rebuild'if p.name=='code.rs'and (Z/'build')in p.parents else'protected'
        item=assets.entry(p);lines.append(raw(dict(item,role=role))+b'\n')
        totals[role]+=item['size']
    assert allfiles==sorted(paths(Z))
    save(index,b''.join(lines))
    light=sorted([*paths(H),*paths(D),*paths(LIB),R/'engine/combat-math-engine.md'])
    lh={p.relative_to(R).as_posix():assets.sha(p) for p in light}
    ref=assets.entry(index);assets.verify(ref)
    root=Z.relative_to(assets.ROOT).as_posix()
    head=git('rev-parse','HEAD')
    info=dict(task='combat-solve-7',base=head,at=t,complete=now(),files=len(lines),index=ref,
        protected=totals['protected'],rebuildable=totals['rebuild'],private_cache=0,light=lh,freed=read(Z/'cleanup.json')['logical'],free=gate()['volumes']['C:'],
        purpose='Ordered persistent powers and PowerPotion, choice and sampled planning, DEV-only native replay. Local evidence, no training, no promotion.',
        keep='Protect logs, failures, original binary and locks. Cargo scratch was removed before seal. No further cleanup authorized.')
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
