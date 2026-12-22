"""Portable reader for this sealed bundle. No access to a generator or to the original project."""
import json,hashlib,csv,sys,gzip
from pathlib import Path
X=Path(__file__).resolve().parent
def js(k):return json.loads((X/k).read_bytes())
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def tab(k):
 with open(X/'tables'/(k+'.csv'),encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def verify():
 a=js('SEAL.json')
 assert digest(X/'MANIFEST.json')==a['manifest']
 files=js('MANIFEST.json')['local']
 for k,(n,h)in files.items():
  p=(X/k).resolve();assert X in p.parents and p.stat().st_size==n and digest(p)==h,k
 assert len(files)==a['local_count']and sum(v[0]for v in files.values())==a['local_bytes']
 for k,h in js('baseline.json')['files'].items():assert digest(X/k)==h
 for f in X.glob('*.sha256'):assert digest(f.with_suffix('.json'))==f.read_text().split()[0]
 print('Light manifest PASS',len(files),'files')
def assets(root):
 root=Path(root).resolve();items=json.loads(gzip.decompress((X/'EXTERNAL.json.gz').read_bytes()))
 for k,(n,h)in items.items():
  p=(root/k).resolve();assert root in p.parents and p.stat().st_size==n and digest(p)==h,k
 print('External inventory PASS',len(items),'files')
def summary():
 import numpy as np
 main=['N','H','R','W']+[t+str(j)for j in range(5)for t in 'SAM']
 multi=['one','true','random','mask']
 counts=0
 for p in ('standard','weak','B'):
  names=multi if p=='B'else main
  f=X/(p+'.npz');assert digest(f)==js('unblind.json')['hashes'][p]
  with np.load(f,allow_pickle=False)as ar:a=ar['data']
  n,m,h,b=a.shape;assert (n,m,h,b)==((32,128,4,5)if p=='B'else (64,144,19,5))
  assert not a[...,4].any()
  weights=np.random.default_rng(820242).integers(n,size=(10000,n))
  assert np.all(a[...,2]==a[:,:,:1,2])and np.all(a[:,1:,0,2]<=a[:,:-1,0,2])
  def view(s,k):
   ids=[j for j,key in enumerate(names)if key==s or key[:-1]==s]
   z=a[:,:,ids]
   reached=(z[...,0]>=1)&(z[...,0]<=k)
   return z,reached,reached&(z[...,1]==1)
  for line in tab('rates'):
   if line['panel']!=p:continue
   k=int(line['k']);layer=line['layer'];z,r,w=view(line['arm'],k)
   mask=(z[...,2]==int(layer))if layer!='all'else np.ones_like(w)
   i=[int(line[x]) for x in ['n','hit','false_match','miss','calls','alternate']]
   assert i==[mask.sum(),w[mask].sum(),(r&~w)[mask].sum(),(~r)[mask].sum(),np.where(r,z[...,0],k)[mask].sum(),(w&(z[...,3]==0))[mask].sum()]
   counts+=1
  for t in tab('effects'):
   if t['panel']!=p:continue
   k=int(t['k'])
   left=view(t['arm'],k)[2];right=view(t['relative'],k)[2]
   d=left.astype(int)-right
   assert int(t['gain'])==(d==1).sum() and int(t['loss'])==(d==-1).sum()
   delta=d.mean(axis=(1,2))*100
   lo,hi=np.quantile(delta[weights].mean(1),[.025,.975])
   assert np.allclose([delta.mean(),lo,hi],[float(t[x]) for x in ('pp','low','high')],atol=1.e-10,rtol=0)
   if k==32:print('%-8s %s - %-6s %+7.3f  [%+7.3f, %+7.3f]'%(p,t['arm'],t['relative'],delta.mean(),lo,hi))
   counts+=1
  for t in tab('mixture'):
   if t['panel']!=p:continue
   vals=view(t['arm'],32)[2].reshape(n,3,48,-1).mean((0,2,3))
   assert abs(float(t['rate'])-sum(float(t['w'+str(2-i)])*x for i,x in enumerate(vals)))<1.e-12
   counts+=1
 print('verified rows',counts)
 return counts
if __name__=='__main__':
 verify()
 if '--assets'in sys.argv:assets(sys.argv[sys.argv.index('--assets')+1])
 if '--hash-only'not in sys.argv:
  summary()
  import check_examples
  print('Examples PASS',check_examples.check())
