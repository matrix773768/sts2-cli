"""Read only. Independent ZIP, workspace and artifact ledger checker.
Run this matching version before replacing the library in a future release."""
from pathlib import Path
import sys,os,stat,hashlib,gzip,json,zipfile,subprocess
from collections import Counter
HERE=Path(__file__).resolve().parent
R=HERE.parents[1]
sys.path.insert(0,str(R/'tools'))
import research_assets as ra
def digest(b):return hashlib.sha256(b).hexdigest()
def verify(p):
    h=hashlib.sha256()
    if p.name=='busy'and not p.stat().st_size:return h.hexdigest()
    with p.open('rb')as f:
        for part in iter(lambda:f.read(524288),b''):h.update(part)
    return h.hexdigest()
def files(root):
    for parent,dirs,items in os.walk(root):
        for name in dirs+items:
            p=Path(parent)/name
            assert not p.lstat().st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT
        for name in items:yield Path(parent)/name
def audit(staged=False):
    assert __debug__
    meta=json.loads((HERE/'manifest.json').read_bytes())
    assert meta['root']=='experiment-logs/combat-solve-8/run01'and meta['training']==meta['release_bytes']==0
    root=ra.resolve(meta['root']);assert root==ra.ROOT/meta['root']
    seal=json.loads(ra.verify(meta['files']['seal']).read_bytes())
    assert seal['index']==meta['files']['index']and seal['freeze']==verify(root/'freeze.json')
    assert seal['storage']==verify(R.parent/'storage-7/run01/closed.json')
    names={};totals=Counter();size=0
    for p in files(root):
        size+=p.stat().st_size
        if p not in (root/'assets.jsonl.gz',root/'closed.json'):
            names[p.relative_to(ra.ROOT).as_posix()]=p
    assert size==meta['total_bytes']and len(names)==meta['files_count']==seal['files']
    checks={}
    with gzip.open(ra.verify(seal['index']),'rb')as f:
        for line in f:
            row=json.loads(line);p=names.pop(row['path'])
            assert row['size']==p.stat().st_size and row['role']in ('protected','rebuild')
            checks[p]=row['sha256'];totals[row['role']]+=row['size']
    assert not names and totals['protected']==meta['protected']==seal['protected']
    assert totals['rebuild']==meta['rebuildable']==seal['rebuildable']
    for p in sorted(checks,reverse=True):assert verify(p)==checks[p],p
    ref=dict(seal['light'])
    ref['experiments/combat-solve-8/manifest.json']=verify(HERE/'manifest.json')
    sums='docs/combat-solve-8/SHA256SUMS.txt'
    lines=(R/sums).read_text('utf8').splitlines()
    assert len(lines)==len(ref)and {x[66:]:x[:64]for x in lines}==ref
    ref[sums]=verify(R/sums)
    for d in (HERE,R/'engine/combat-math-engine',R/'docs/combat-solve-8',R/'experiments/storage-7'):
        prefix=d.relative_to(R).as_posix()+'/'
        assert {p.relative_to(R).as_posix()for p in files(d)}=={k for k in ref if k.startswith(prefix)}
    for k,h in ref.items():assert verify(R/k)==h,k
    package=R.parent/'CombatLab25/COMBAT-SOLVE-8-results.zip'
    assert package.with_suffix('.zip.sha256').read_text('utf8').strip()==verify(package)+'  '+package.name
    with zipfile.ZipFile(package)as z:
        assert sorted(z.namelist())==sorted(ref)and z.testzip()is None
        for k,h in ref.items():assert digest(z.read(k))==h,k
        import auditlight8
        auditlight8.inspect(z.read,True)
    if staged:
        def git(*args):return subprocess.check_output(['git',*args],cwd=R)
        assert git('rev-parse','HEAD').decode().strip()==seal['base']
        assert git('branch','--show-current').decode().strip()=='research/m1-rep-9d2a'
        names={k for k in ref if 'storage-7'not in k}
        scoped=git('ls-files','-z','--stage','--','experiments/combat-solve-8','docs/combat-solve-8','engine/combat-math-engine','engine/combat-math-engine.md')
        entries={n:idx.split()[1]for x in scoped.decode().strip('\0').split('\0')for idx,n in [x.split('\t',1)]}
        assert set(entries)==names,(set(entries)-names,names-set(entries))
        diff=git('diff','--cached','--name-only','-z').decode().strip('\0').split('\0')
        assert set(diff)<=names and sums in diff
        assert git('rev-parse','--show-object-format').strip()==b'sha1'
        for k,h in entries.items():
            body=(R/k).read_bytes()
            assert hashlib.sha1(b'blob '+str(len(body)).encode()+b'\0'+body).hexdigest()==h,k
        print('checked git index',len(names),len(diff))
    print('verified',len(checks),size,len(ref),package.stat().st_size,verify(package))
if __name__=='__main__':audit()
