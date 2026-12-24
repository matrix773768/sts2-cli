"""Independent, offline replication from small positional data. Python 3 + NumPy. No engine."""
from pathlib import Path
import hashlib,json,gzip,math
from statistics import mean
import numpy as np
here=Path(__file__).resolve().parent
d=here.parents[1]/'docs/combat-por-2' if here.parent.name=='experiments'else here
def read(name):
 b=(d/name).read_bytes()
 if name.endswith('.gz'):b=gzip.decompress(b)
 return json.loads(b)
def check(a,b):assert math.isclose(a,b,rel_tol=1e-8,abs_tol=1e-9),(a,b)
def seed(obj):return int(hashlib.sha256(json.dumps(obj,separators=(',',':')).encode()).hexdigest()[:12],16)
def table(records):
 tables={};ids={}
 for pos,s,side,donor,row in records:
  assert ids.setdefault(pos,s)==s
  cur=tables.setdefault(pos,{})
  assert side not in cur;cur[side]=row
 assert len(set(ids.values()))==len(ids)
 return tables
def independent(source,name,r,k,ci):
 a=r['arm'];b=r['ref']
 dif=[];flip=save=n=0
 for j,x in sorted(source.items()):
  one=[]
  for u,v in zip(x[a],x[b],strict=True):
   if u is None or v is None:continue
   one.append(u[k]-v[k]);save+=u[0]>v[0];flip+=u[0]<v[0];n+=1
  if one:dif.append(mean(one))
 assert len(dif)==(r['ancestors'] if name=='AF'else r['paired'])
 assert save==r.get('recover',r.get('recovered')) and flip==r.get('drop',r.get('lost'))
 testlabel=['P2-paired',[name,'all',a,b]if name=='AF'else [name,a,b],20261224]
 z=np.random.Generator(np.random.PCG64(seed(testlabel)));size=len(dif)
 # Alternative implementation with counts instead of arrays of replicate observations.
 out=np.empty(10000);raw=np.array(dif,float)
 for cycle in range(100):
  ix=z.integers(0,size,(100,size),dtype=np.int32)
  j=np.arange(100,dtype=np.int64)*size
  hist=np.bincount((ix+j[:,None]).ravel(),minlength=size*100).reshape(100,-1)
  out[cycle*100:cycle*100+100]=hist@raw/size
 check(mean(dif),r[ci])
 lo,hi=np.percentile(out,[2.5,97.5])
 check(lo,r[ci+'95L']);check(hi,r[ci+'95H'])
 if name!='AF':
  q=np.percentile(out,[100/120,11900/120])
  check(q[0],r['lookLow']);check(q[1],r['lookHigh'])
 return n,save,flip
def main():
 z=read('paired.gz');r=read('results.json')
 assert z['lock']==hashlib.sha256((d/'protocol.json').read_bytes()).hexdigest()
 f=table(z['fights']['rows']);w=table(z['natural']['rows'])
 assert set(s for _,s,*_ in z['fights']['rows']).isdisjoint(s for _,s,*_ in z['natural']['rows'])
 for q in r['fight']:
  if q['panel']!='AF':continue
  cases=[[i for i in a[q['arm']]if i]for a in f.values()]
  check(mean(mean(x[1]for x in t)for t in cases if t),q['hp'])
  check(mean(mean(x[0]for x in t)for t in cases if t),q['victory'])
  assert sum(x[0]for t in cases for x in t)==q['won']
 for q in r['fpair']:
  if q['panel']=='AF'and q['subset']=='all':
   for k,stat in enumerate(['win','hp','drinks','cpu','turns','actions']):t=independent(f,'AF',q,k,stat)
   print('AF',q['arm'],q['ref'],t,round(q['hp'],7))
 for q in r['world']:
  if q['panel']not in z['used']:continue
  s=[a[q['arm']][0]for i,a in w.items()if i<q['n']and a[q['arm']][0]]
  assert len(s)==q['valid']and sum(a[0]for a in s)==q['wins']and sum(a[4]for a in s)==q['act1']and sum(a[5]for a in s)==q['boss']
 for q in r['wpair']:
  if q['panel']not in z['used']:continue
  t=independent({i:v for i,v in w.items()if i<q['n']},q['panel'],q,0,'win')
  print(q['panel'],q['arm'],q['ref'],t,round(q['win'],7))
 print('PASS',len(f),len(w))
if __name__=='__main__':main()
