"""Separate read-only verifier. Does not import the writer or a combat policy."""
from pathlib import Path
import sys,os,stat,hashlib,gzip,json,zipfile
from collections import Counter
HERE=Path(__file__).resolve().parent
R=HERE.parents[1]
sys.path.insert(0,str(R/'tools'))
import research_assets as ra
def digest(b):return hashlib.sha256(b).hexdigest()
def verify(p):
    h=hashlib.sha256()
    with p.open('rb')as f:
        for part in iter(lambda:f.read(524288),b''):h.update(part)
    return h.hexdigest()
def audit():
    assert __debug__
    meta=json.loads((HERE/'manifest.json').read_bytes())
    assert meta['root']=='experiment-logs/combat-solve-5/run01'and meta['training']==0
    root=ra.resolve(meta['root']);assert root==ra.ROOT/meta['root']
    seal=json.loads(ra.verify(meta['files']['seal']).read_bytes())
    assert seal['index']==meta['files']['index']
    names={};totals=Counter();size=0
    for parent,dirs,files in os.walk(root):
        for n in dirs+files:
            p=Path(parent)/n
            assert not p.lstat().st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT
        for name in files:
            p=Path(parent)/name
            size+=p.stat().st_size
            if p not in (root/'assets.jsonl.gz',root/'closed.json'):
                names[p.relative_to(ra.ROOT).as_posix()]=p
    assert size==meta['total_bytes']and len(names)==meta['files_count']==seal['files']
    checks={}
    with gzip.open(ra.verify(seal['index']),'rb')as f:
        for line in f:
            row=json.loads(line);p=names.pop(row['path'])
            assert row['size']==p.stat().st_size
            checks[p]=row['sha256'];totals[row['role']]+=row['size']
    assert not names and totals['protected']==meta['protected']==seal['protected']
    assert totals['rebuild']==meta['rebuildable']==seal['rebuildable']
    for p in sorted(checks,reverse=True):assert verify(p)==checks[p],p
    ref=dict(seal['light'])
    ref['experiments/combat-solve-5/manifest.json']=verify(HERE/'manifest.json')
    lib=R/'engine/combat-math-engine'
    assert {p.relative_to(R).as_posix()for p in lib.rglob('*')if p.is_file()and 'target' not in p.parts}=={k for k in ref if k.startswith('engine/combat-math-engine/')}
    sums='docs/combat-solve-5/SHA256SUMS.txt'
    lines=(R/sums).read_text('utf8').splitlines()
    assert len(lines)==len(ref)and {x[66:]:x[:64]for x in lines}==ref
    ref[sums]=verify(R/sums)
    for k,h in ref.items():assert verify(R/k)==h,k
    package=R.parent/'CombatLab25/COMBAT-SOLVE-5-results.zip'
    assert package.with_suffix('.zip.sha256').read_text('utf8').strip()==verify(package)+'  '+package.name
    with zipfile.ZipFile(package)as z:
        assert sorted(z.namelist())==sorted(ref) and z.testzip()is None
        for k,h in ref.items():assert digest(z.read(k))==h,k
    print('verified',len(checks),size,len(ref),package.stat().st_size,verify(package))
if __name__=='__main__':audit()
