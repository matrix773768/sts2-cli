"""Standard library. No imports from the parent and no bulk scan of historical assets."""
from check_tables import *
import zipfile
def verify(base,entries):
 base=base.resolve()
 for k,(size,h)in entries.items():
  p=(base/k).resolve()
  assert base in p.parents and p.stat().st_size==size and sha(p)==h,k
def offline():
 seal=js('SEAL.json');m=js('MANIFEST.json')
 assert sha(X/'MANIFEST.json')==seal['manifest']
 assert seal['workers']==0 and seal['plan']==sha(X/'plan.json')
 assert seal['counts']==[len(m['local']),len(m['external'])]
 verify(X,m['local']);assert check()==seal['checked']
 home=X.parent if X.name=='GRM-5-DIAG-1'else X.parents[2]
 if '--external'in sys.argv:
  verify(home/'sts2-assets/experiment-logs/grm-5-diag-1/run01',m['external'])
 if '--inputs'in sys.argv:
  u=js('inputs.json')
  for d,items in [(home/'sts2-rep/docs/grm-5',u['source']),(home/'sts2-assets/experiment-logs/grm-5/main',u['external'])]:
   for k,h in items.items():
    assert 'l6'not in k.lower() and 'challenge'not in k.lower() and 'private'not in k.lower()
    assert d.resolve()in (d/k).resolve().parents and sha(d/k)==h,k
  assert sha(home/'sts2-rep/docs/grm-5/MANIFEST.json')==js('plan.json')['manifest']
 if '--zip'in sys.argv:
  f=X/'GRM-5-DIAG-1-light.zip'
  assert sha(f)==(X/(f.name+'.sha256')).read_text().split()[0]
  with zipfile.ZipFile(f)as z:
   assert z.testzip()is None and len(z.infolist())==len(m['local'])+2
   for k in list(m['local'])+['MANIFEST.json','SEAL.json']:assert z.read('GRM-5-DIAG-1/'+k)==(X/k).read_bytes()
 print('verified',seal['manifest'],seal['counts'],sys.argv[1:])
if __name__=='__main__':offline()
