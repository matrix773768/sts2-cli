"""Read-only review, Python standard library. Run from repository, zip extraction or staging."""
import csv,json,gzip,hashlib,itertools,sys,math,importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
STAGE=HERE.name=='GRM-BRIDGE-1'
R=HERE.parents[1]
D=HERE if STAGE else R/'docs/grm-bridge-1'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def doc(k):return json.loads((D/k).read_bytes())
def table(k):
 with (D/'tables'/f'{k}.csv').open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def run():
 assert __debug__
 for line in (D/'handoff/SHA256SUMS').read_text('utf8').splitlines():
  h,k=line.split();assert digest(D/'handoff'/k)==h
 if not STAGE:
  assert doc('SEAL.json')['manifest']==digest(D/'MANIFEST.json')
  for k,h in doc('MANIFEST.json').items():assert digest(R/k)==h,k
 rho=doc('interim.json')
 assert rho['n']==256 and digest(D/'confirm.json')==rho['prior']
 module=importlib.util.spec_from_file_location('bridge_reference',D/'handoff/reference/bridge_check.py')
 ref=importlib.util.module_from_spec(module);module.loader.exec_module(ref)
 f=D/'interim/natural.csv';rows=ref.panel(f)
 with f.open(encoding='utf8')as h:seq=list(csv.DictReader(h))
 assert len(rows)==256==len(set(x['world']for x in seq))
 assert hashlib.sha256(json.dumps([int(r['world'])for r in seq],separators=(',',':')).encode()).hexdigest()==rho['roster']
 auth=table('256-natural-receipts');assert len(auth)==1024
 s={(r['world'],r['arm']):r for r in auth}
 for v in seq:
  for name in ['L','X','Phi','M']:
   r=s[v['world'],name]
   assert v[name]==r['clear2']
   if r['evidence']=='FULL':assert int(v[name])==int(r['status']=='Boss2Clear')
   else:assert v[name]=='?'and r['evidence']in ['FULL-prefix','supplemental-v2']
 for key in doc('interim/independent.json')['reference']:
  a,b=key['arms'];check=ref.score(rows,a,b)
  for field in ('complete','rescued','lost','both_won','both_lost','unresolved','all_bounds_pp','diff_pp'):assert key[field]==check[field]
  r,=[r for r in table('256-natural-pairs')if r['field']=='clear2'and r['pair']==a+'-'+b]
  assert abs(float(r['mean'])*100-check['diff_pp'])<1e-8
  assert int(r['n'])==check['complete']and int(r['rescued'])==check['rescued']and int(r['lost'])==check['lost']
  print(a,b,check['complete'],round(check['diff_pp'],3),check['paired_bootstrap95_pp'])
 assert len(doc('programs.json')['deployed'])==96
 assert len(table('cold-fit'))==15 and len(table('curve-fit'))==600
 assert doc('matrix.json')['y']==8187
 if '--assets'in sys.argv:
  root=R.parent/'sts2-assets'/doc('closed.json')['assets']if not STAGE else HERE.parent/'sts2-assets'/doc('closed.json')['assets']
  assert digest(root/'closed.json')==digest(D/'closed.json')
  m=doc('closed.json')['inventory'];assert digest(root/m['path'])==m['hash']
  entries=json.loads(gzip.decompress((root/m['path']).read_bytes()))
  for p,n,h in entries:
   assert (root/p).stat().st_size==n and digest(root/p)==h,p
  print('assets',len(entries))
 print('PASS',len(rows),'worlds',len(auth),'assigned slots')
if __name__=='__main__':run()
