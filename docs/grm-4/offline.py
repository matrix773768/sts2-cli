"""Portable standard-library audit. Run inside either the repository report or the sealed experiment."""
from pathlib import Path
import csv,hashlib,json,sys,zipfile
root=Path(__file__).resolve().parent
def read(p):return json.loads((root/p).read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest=read('MANIFEST.json');seal=read('SEAL.json')
assert __debug__ and sha(root/'MANIFEST.json')==seal['manifest']
def validate(base,files,omit=()):
 for k,(n,h)in files.items():
  if k in omit:continue
  p=(base/k).resolve();assert base in p.parents and p.stat().st_size==n and sha(p)==h,k
repo=root.name=='grm-4'and root.parent.name=='docs'
validate(root,manifest['local'],['start.json']if repo else [])
if '--external'in sys.argv:
 assets=Path(sys.argv[sys.argv.index('--external')+1]).resolve()
 validate(assets,manifest['external'])
if '--zip'in sys.argv:
 z=root/'GRM-4-light.zip'
 assert sha(z)==(root/'GRM-4-light.zip.sha256').read_text().split()[0]
 with zipfile.ZipFile(z)as f:
  entries=list(manifest['local'])+['SEAL.json','MANIFEST.json']
  assert len(f.namelist())==len(entries)and f.testzip()==None
  for key in entries:assert f.read('GRM-4/'+key)==(root/key).read_bytes()
def rows(k):
 with (root/'tables'/f'{k}.csv').open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
a=rows('review');p=rows('metrics');assert len(a)==104
for m,(j,k)in zip(p,[(0,32),(32,36),(36,40),(40,104)]):
 assert int(m['correct'])==sum(int(v['paired'])for v in a[j:k])==(k-j)*256*7
 assert int(m['queries'])==sum(int(v['candidates'])for v in a[j:k])
assert sum(int(r['paired'])for r in a)==read('cross.json')['whole']==186368
assert all(float(t['brier'])==0 for t in rows('thresholds'))
assert all(int(t['wrong'])==0 for t in rows('broadcast'))
assert all(sha(root/k)==h for k,h in read('plan.json')['inputs'].items())
print('PASS',seal['manifest'],len(a),'groups',len(manifest['local'])-int(repo),'light files',len(manifest['external'])if '--external'in sys.argv else 0,'external files')
