"""Standard-library verification of the repository copy, light archive, or local external files."""
import csv,json,sys,hashlib,zipfile,math
from pathlib import Path
X=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def js(k):return json.loads((X/k).read_bytes())
def validate(d,book):
 for k,(n,h)in book.items():
  file=(d/k).resolve()
  assert d in file.parents and file.stat().st_size==n and sha(file)==h,k
def table(key):
 with (X/'tables'/f'{key}.csv').open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
assert __debug__
m=js('MANIFEST.json');receipt=js('SEAL.json');assert sha(X/'MANIFEST.json')==receipt['manifest']
validate(X,m['local'])
if '--external'in sys.argv:validate(Path(sys.argv[sys.argv.index('--external')+1]).resolve(),m['external'])
if '--zip'in sys.argv:
 p=X/'GRM-5-light.zip'
 assert sha(p)==(X/'GRM-5-light.zip.sha256').read_text().split()[0]
 with zipfile.ZipFile(p)as z:
  names=list(m['local'])+['MANIFEST.json','SEAL.json']
  assert len(z.infolist())==len(names) and z.testzip()is None
  for k in names:assert z.read('GRM-5/'+k)==(X/k).read_bytes()
main=table('main');by=table('by_group')
for a in js('plan.json')['arms']:
 for r in table('paircheck-'+a):
  k='K'+r['K'] if r['key'].startswith('main')else 'disabled'
  t=next(x for x in main if x['arm']==a and x['panel']==k)
  assert int(t['den4'])==2048*7 and float(r['all4_lo'])==float(r['all4_hi'])
  assert math.isclose(float(t['all4']),float(r['all4_lo']),abs_tol=1e-12)
  if k=='K0':assert float(t['both_change'])==0
  if k=='K64':assert int(t['good4'])==sum(int(g['correct'])for g in by if g['arm']==a)
assert all(sha(X/k)==v for k,v in js('plan.json')['inputs'].items())
assert sum(int(r['independent'])for r in table('reconstruction'))==sum(v['count']for v in js('split.json').values())
assert 'runs.jsonl' not in m['local'] and 'sealed/private-jobs.jsonl' in m['external']
assert all(r['identical']=='True'for r in table('resume'))and len(table('resume'))==12
assert js('powercheck.json')['cold_table']==sha(X/'tables/cold-CH.csv')
assert not js('resource.json')['active'] and receipt['workers']==0
for arm in js('plan.json')['arms']:
 checks=table('cold-'+arm)
 assert all(float(r['drift'])<1e-5 and int(r['exact_discrete'])==7*int(r['n']) for r in checks)
 assert len(checks)==(11 if arm.startswith('N')else 79)
 if arm.startswith('N'):continue
 for k in (0,2,4,8,16,32,64):
  u=next(r for r in main if r['arm']==arm and r['panel']=='K'+str(k))
  assert int(u['good4'])==sum(int(r['correct'])for r in table('seed')if r['arm']==arm and r['K']==str(k))
  v=next(r for r in table('audited-cost')if r['arm']==arm and r['budget']==str(k))
  assert int(u['correct'])==int(v['hit']) and int(u['good4'])==int(v['four'])
 for t in table('paired-retention'):
  if t['arm']!=arm or t['cell']!='all':continue
  u=next(r for r in table('primary-curve')if r['arm']==arm and r['K']=='64'and (r['level'],r['step'])==(t['level'],t['step']))
  assert int(u['good4'])==int(t['correct'])==int(t['old_and_new'])+int(t['gained'])
print('PASS',receipt['manifest'],len(m['local']),len(m['external'])if '--external'in sys.argv else 0)
