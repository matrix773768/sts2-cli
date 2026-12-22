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
def cases():
 import numpy as np
 items=json.loads(gzip.decompress((X/'cases.json.gz').read_bytes()))
 # Arithmetic enumeration by lexicographic blocks without importing the solver.
 pairs=[(i,j)for i in range(8)for j in range(i+1,8)]
 def op(a,b,s):
  return [a+b,a*b,np.minimum(a,b),np.maximum(a-b,0),np.maximum(b-a,0)][s]
 def val(rows,code):
  x=rows.T
  tri,k=divmod(code,250);pair,t=divmod(tri,30)
  (i,j),s=pairs[pair//5],pair%5
  third=[p for p in range(8)if p not in (i,j)][t//5]
  y=op(op(x[i],x[j],s),x[third],t%5)
  a,b=[(u,v)for u,v in pairs if len({i,j,third,u,v})==5][k//25]
  return op(y,op(x[a],x[b],k//5%5),k%5)
 for d in items:
  seen=np.asarray(d['given'],'i8');held=np.asarray(d['held'],'i8')
  for p in (seen,held):assert np.array_equal(val(p,d['gold']),p[:,-1])
  for k,h in d['arms'].items():
   assert len(h['ids'])==(h['rank']or 128)
   for u,num in enumerate(h['ids']):
    assert bool((val(seen,num)==seen[:,-1]).all())==(u+1==h['rank'])
    assert int(h['ordered'][h['routes'][u]][h['slots'][u]])==num//5
   if h['rank']:
    assert h['chosen']==h['ids'][-1]and (val(held,h['chosen'])==held[:,-1]).sum()==h['private']
   assert h['success']==int(0<h['rank']<=32 and h['private']==128)
 print('Numeric traces PASS',len(items))
def summary():
 import numpy as np,selectstats
 selectstats.verify()
 with np.load(X/'analysis24.npz',allow_pickle=False)as u:
  m=u['models'];y=u['family']
  for arm in 'FG':
   rec=[x for x in tab('analysis')if x['prefix']=='24'and x['mode']=='R'and x['arm']==arm]
   for g in rec:
    t=g['group'];sel=y==int(t)if t.isdigit()else (y<3 if t=='seen'else np.ones_like(y,bool))
    if '_'in t:
     a,b=t.split('_');sel=(y==int(a))&u[b]
    assert sel.sum()==int(g['n'])
    for src,dst in [('brier','brier'),('frequency','frequency'),('active','syntax_brier'),('amp','amplitude_mae'),('delta','delta_mae'),('joint','joint_mae')]:
     a=u[src][np.char.startswith(m,arm)][:,sel].mean()
     assert abs(a-float(g[dst]))<2.e-6,(src,t,arm)
   print('R24',arm,u['brier'][np.char.startswith(m,arm)].mean())
 cases()
def emit(dest=None):
 import numpy as np,selectstats,io
 d=dict(np.load(X/'main.npz',allow_pickle=False))
 info=js('exports.json')
 if dest:Path(dest).mkdir(exist_ok=False,parents=True)
 def output(k,s,h):
  b=s.getvalue().encode()
  assert hashlib.sha256(b).hexdigest()==h,k
  if dest:
   with open(Path(dest)/k,'xb')as f:f.write(b)
 s=io.StringIO(newline='');w=csv.writer(s,lineterminator='\n')
 w.writerow(['env','case','layer'])
 for c in js('issued-main.json')['world']:
  i=list(d['env']).index(c)
  w.writerows([c,j,selectstats.GROUPS[l]]for j,l in zip(d['id'][i],d['layer'][i]))
 output('roster.csv',s,info['roster'])
 for k,tab0 in selectstats.rates(d).items():
  s=io.StringIO(newline='');w=csv.writer(s,lineterminator='\n')
  w.writerow(['env','case','seed','arm','status'])
  for c,ids,out in zip(d['env'],d['id'],tab0):
   for key,z in zip(ids,out.tolist()):
    for seed,b in zip(d['seed'],z):
     w.writerows([c,key,seed,a,t if t>=0 else 'U']for a,t in zip(selectstats.ARMS,b))
  output('scores-K%d.csv'%k,s,info['files'][str(k)])
 print('Kit inputs match the original roster and three score files')
if __name__=='__main__':
 import argparse
 parser=argparse.ArgumentParser();parser.add_argument('--summary',action='store_true');parser.add_argument('--assets');parser.add_argument('--export')
 opt=parser.parse_args()
 assert __debug__
 verify()
 if opt.assets:assets(opt.assets)
 if opt.summary:summary()
 if opt.export or opt.summary:emit(opt.export)
