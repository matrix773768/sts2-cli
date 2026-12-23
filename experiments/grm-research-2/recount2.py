"""Portable, stdlib-only replay of the paired estimand and archive verification."""
import math,sys,io,hashlib,gzip,json,csv
from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
here=Path(__file__).resolve().parent
arch=here.parent.name=='experiments'
repo=here.parents[1]if arch else here.parent/'sts2-rep'
docs=repo/'docs/grm-research-2'if arch else here
def sha(path):
 a=hashlib.sha256()
 with path.open('rb')as f:
  for v in iter(lambda:f.read(1048576),b''):a.update(v)
 return a.hexdigest()
def read(path):
 with (gzip.open if path.suffix=='.gz'else open)(path,'rt',encoding='utf8')as f:return json.load(f)
def readtable(name):
 p=docs/'tables'/(name+'.csv')
 with (p.open('rt',encoding='utf-8-sig')if p.is_file()else gzip.open(str(p)+'.gz','rt',encoding='utf-8-sig'))as f:return list(csv.DictReader(f))
def tail(s,f):
 n=s+f;k=min(s,f);a=m=1
 for i in range(k):
  a=a*(n-i)//(i+1);m+=a
 return min(1.,(2*m)/(2**n))
def study(key):
 path=docs/(key+'.json');cfg=read(path)
 assert sha(path)==(docs/(key+'.sha256')).read_text().split()[0]
 for k,h in cfg['files'].items():assert sha((here if k.endswith('.py')else docs)/k)==h
 rows=readtable('worlds-'+key)
 ids=[int(x['seed'])for x in rows]
 assert len(ids)==len(set(ids))==cfg['n']and hashlib.sha256(json.dumps(ids,separators=(',',':')).encode()).hexdigest()==cfg['order']
 summary=read(docs/(key+'-summary.json'));check=read(docs/('audit-'+key+'.json'))
 print(key,cfg['n'],dict(Counter((t['statusL'],t['statusC'])for t in rows)))
 for outcome,expected in summary.items():
  vals=[(x[outcome+'L'],x[outcome+'C'])for x in rows]
  c=Counter((int(a),int(b))for a,b in vals if '?'not in (a,b));n=sum(c.values())
  s=c[0,1];f=c[1,0];d=s-f
  assert (s,f,d,n,c[1,1]+f,c[1,1]+s)==tuple(expected[x]for x in ('saved','lost','net','n','knownL','knownC'))
  assert d/n==expected['delta']and abs(tail(s,f)-check['recalc'][outcome]['exact'])<1.e-8
  for j,label in enumerate(['lower','upper']):
   m=sum((j if b=='?'else int(b))-(1-j if a=='?'else int(a))for a,b in vals)
   assert m/len(rows)==expected[label]
  print(outcome,dict(pairs=n,saved=s,lost=f,net=d,pp=round(100*d/n,5),sign_p=tail(s,f),unknown=len(rows)-n))
 assert sum(t['hashL']==t['hashC']for t in rows)==check['cost'].get('shared',0)
 print('Shared',check['cost'].get('shared',0),'changed',sum(int(v['changed'])>0 for v in rows),'physical fights',check['cost']['full_fights'])
def verify(heavy):
 manifest=docs/'MANIFEST.json';seal=read(docs/'SEAL.json')
 assert sha(manifest)==seal['manifest']
 items=read(manifest)
 assert len(items)==seal['files'] and sha(docs/'closed.json')==seal['closed']
 for name,h in items.items():
  p=repo/name
  assert p.resolve().is_relative_to(repo)and sha(p)==h,name
 print('Light files',len(items))
 if not heavy:return
 c=read(docs/'closed.json');root=repo.parent/'sts2-assets'/c['assets']
 assert sha(root/'closed.json')==seal['closed']
 inventory=root/c['inventory']['path'];assert sha(inventory)==c['inventory']['hash']
 rows=read(inventory);assert len(rows)==c['files']and sum(r[1]for r in rows)==c['bytes']
 def one(row):
  k,n,h=row;p=root/k
  assert p.resolve().is_relative_to(root)and p.stat().st_size==n and sha(p)==h,k
 with ThreadPoolExecutor(4)as pool:list(pool.map(one,rows))
 print('External files',len(rows),c['bytes'])
if __name__=='__main__':
 assert __debug__
 if arch:verify('--heavy'in sys.argv)
 study(next((k for k in sys.argv[1:]if not k.startswith('--')),'confirm'))
