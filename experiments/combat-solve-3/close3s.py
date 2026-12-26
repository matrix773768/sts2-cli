"""One-way closure. No overwrite and no cleanup."""
from ctx3s import *
from runset3s import locked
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
    assert Z3s==assets.ROOT/'experiment-logs/combat-solve-3/run01'and Z3s==Z3s.resolve()
    locked()
    assert read(D3s/'REVIEW.json')['files']=={n:hashfile(H3s/n) for n in read(D3s/'REVIEW.json')['files']}
    assert git("rev-parse","HEAD")==BASE3s
    for k,h in read(D3s/"REVIEW.json")["csv"].items():assert hashfile(D3s/k)==h
    assert not git('diff','--cached','--name-only')
    for p in ['REPORT.md','DESIGN.md','REPRODUCE.md','REVIEW.json','RESOURCES.json','BATTLES.csv','SCOPE.csv','STAGES.csv','CARDS.csv','VARIANTS.csv','ORIGIN.csv','PIPELINE.csv','PROGRAMS.json','SENSITIVITY.csv','PILOT.csv','GAPS.csv','PACKS.csv','DIAG.csv','AXES.csv','COST.csv']:
        assert (D3s/p).is_file()
    assert (H3s/'README.md').exists()
    index=Z3s/'assets.jsonl.gz';seal=Z3s/'closed.json';manifest=H3s/'manifest.json'
    target=W/'CombatLab25/COMBAT-SOLVE-3-results.zip';sig=target.with_suffix('.zip.sha256')
    sums=D3s/'SHA256SUMS.txt'
    for p in [index,seal,manifest,target,sig,sums]:assert not p.exists(),p
    assert read(D3s/'REVIEW.json')['lock']==hashfile(Z3s/'lock.json')
    allfiles=sorted(paths(Z3s));totals=Counter()
    lines=[]
    for p in allfiles:
        role='rebuild'if p.name=='code.rs'and (Z3s/'build')in p.parents else'protected'
        item=assets.entry(p);lines.append(raw(dict(item,role=role))+b'\n')
        totals[role]+=item['size']
    assert allfiles==sorted(paths(Z3s))
    put3s(index,b''.join(lines))
    light=sorted([*paths(H3s),*paths(D3s)])
    lh={p.relative_to(R).as_posix():assets.sha(p) for p in light}
    ref=assets.entry(index);assets.verify(ref)
    root=Z3s.relative_to(assets.ROOT).as_posix()
    head=git('rev-parse','HEAD')
    info=dict(task='combat-solve-3',base=head,at=t,complete=now(),files=len(lines),index=ref,
        protected=totals['protected'],rebuildable=totals['rebuild'],private_cache=0,light=lh,freed=0,free=gate()['volumes']['C:'],
        purpose='Pinned rule extraction and public terminal beam, native DEV combat and independent replay. Local evidence, no training, no promotion.',
        keep='Protect logs, failures, original binary and locks. Generated Rust can be rebuilt. No cleanup authorized.')
    put3s(seal,info)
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
