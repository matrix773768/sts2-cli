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
def panels():
 import numpy as np,stats
 def dataset(s):
  with np.load(X/(s+'.npz'),allow_pickle=False)as f:return dict(f)
 def same(row,**fields):
  for k,v in fields.items():assert abs(float(row[k])-v)<1.e-9,(row,k,v)
 def mask(z,t):
  return np.isin(z,[stats.WORLD.index(c)for c in t])
 a=dataset('active');s=dataset('stream');mat=stats.sample(16)
 assert a['win'].shape==(16,32,2,13) and not a['false_removal'].any()
 assert s['table'].shape==(16,416,2,4)and not s['table'][...,3].any()
 assert set(a['env']).isdisjoint(s['env'])
 for v in tab('active'):
  g=mask(a['layer'],v['stratum']);j=int(v['added']);h=int(v['method']=='disagreement')
  wins=a['win'][:,:,h,j][g];live=a['alive'][:,:,h,j][g]
  same(v,n=g.sum(),wins=wins.sum(),rate=wins.mean(),ambiguous=(live>1).sum(),empty=(live==0).sum(),
   wrong=((live>0)&~wins).sum(),mean_alive=live.mean(),no_valid=(~a['possible'][g]).sum(),
   gold_missing=(~a['exact'][g]).sum(),lost_valid=0,lost_gold=0)
 for v in tab('active-effects'):
  j=int(v['added']);g=mask(a['layer'],v['stratum'])
  same(v,**stats.pair(a['win'][:,:,1,j,None],a['win'][:,:,0,j,None],g,mat))
 for v in tab('stream'):
  m=v['stage'];sl=slice(32,None)if m=='later'else slice(32*int(m),32*int(m)+32)
  g=mask(s['layer'][:,sl],v['layer'])
  if v['latent']!='all':g&=s['late'][:,sl]==int(v['latent'])
  w=stats.hits(s['table'][:,sl],int(v['k']))
  same(v,**stats.pair(w[:,:,1,None],w[:,:,0,None],g,mat))
 for v in tab('stream-support'):
  m=v['stage'];sl=slice(32,None)if m=='later'else slice(32*int(m),32*int(m)+32)
  g=mask(s['layer'][:,sl],v['layer'])
  x,y=s['seen'][:,sl].transpose(2,0,1)
  g&={'known':x,'promoted':y&~x,'missing':~y}[v['source']]
  b,t=stats.hits(s['table'][:,sl],32)[g].T
  same(v,n=g.sum(),C0=b.sum(),C1=t.sum(),gain=(t&~b).sum(),loss=(b&~t).sum())
 print('Active and stream summaries PASS')
def summary():
 import subprocess
 panels()
 for name in ('stats.py','check_examples.py'):
  subprocess.run([sys.executable,'-B','-X','utf8',X/name],check=True)
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser()
 p.add_argument('--assets',type=Path)
 p.add_argument('--summary',action='store_true')
 args=p.parse_args()
 verify()
 if args.assets:assets(args.assets)
 if args.summary:summary()
