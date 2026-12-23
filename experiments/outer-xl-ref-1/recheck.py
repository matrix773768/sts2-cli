"""Portable read-only reader. Standard Python 3.10+. No engine, torch, workspace assets or trusted pickle."""
import csv,json,gzip,math,sys,itertools,statistics,hashlib
from collections import Counter,defaultdict
from pathlib import Path
S=Path(__file__).resolve().parent;X=S.parents[1]/'docs/outer-xl-ref-1'if S.parent.name=='experiments'else S
sys.path.insert(0,str(X/'handoff'))
import compare
def read(p):
 return json.loads(gzip.decompress((X/p).read_bytes()))
def table(n):
 p=X/'tables'/(n+'.csv')
 f=p.open('rb')if p.exists()else gzip.open(str(p)+'.gz','rb')
 with f:return list(csv.DictReader(f.read().decode('utf-8-sig').splitlines()))
def equal(a,b):
 if a is None:assert b==''
 else:assert abs(float(a)-float(b))<2e-8,(a,b)
def scoring(rows,P,goal,full,tab):
 idx={(r['model'],r['group']):r for r in table(tab)}
 assert len({x['root']for x in rows})==len(rows)
 assert set(k for k,g in idx)==set(P)
 checks=0
 for model,prob in P.items():
  inp=[dict(root=r['root'],model=model,act=r['act'],L=r['L'],skip=3,y=r[goal],p=p)for r,p in zip(rows,prob,strict=True)]
  if full:compare.compare(inp,True)
  for name,group in [('all',inp),('act1',[r for r in inp if r['act']==1]),('act2',[r for r in inp if r['act']==2]),
    ('L_take',[r for r in inp if r['L']!=3]),('L_skip',[r for r in inp if r['L']==3])]+[('source_'+src,[a for a,r in zip(inp,rows)if r['source']==src])for src in ('BV8','BRIDGE')]:
   if (model,name)not in idx:
    assert len(group)in (0,len(rows));continue
   m=compare.metrics(group);g=idx[model,name]
   for k,v in m.items():equal(v,g[k]);checks+=1
 return checks
def bce(rows):
 d=defaultdict(list)
 for root,p,w,y in rows:
  t=max(1e-7,min(1-1e-7,p));d[root].append((w,-math.log(t if y else 1-t)))
 return statistics.fmean(sum(w*v for w,v in x)/sum(w for w,_ in x)for x in d.values())
def verify(which):
 raw=read('A8192-roots.gz');rows=raw['rows'];P=raw['models']
 base=next(k for k in P if k.startswith('B-XL'))
 assert len(rows)==592 and all(p.index(max(p))==v['L']==v['old']for p,v in zip(P[base],rows))
 assert len(set(r['root']for r in rows))==592
 sel=[i for i,r in enumerate(rows)if r['eligible']];common=[rows[i]for i in sel]
 assert len(common)==388 and all(r['act']==1 for r in common)
 checks=0
 if which!='B':
  checks+=scoring(rows,{k:v for k,v in P.items()if k==base or k.endswith(('h2','h2state'))},'y2',True,'A8192-whole')
  sub={k:[v[i]for i in sel]for k,v in P.items()}
  for g in (1,2):checks+=scoring(common,sub,'y'+str(g),False,'A8192-common'+str(g))
  t=read('A8192-natural.gz')
  for r in table('A8192-natural'):
   h=0 if r['target']=='h1'else 2
   v=bce((v['root'],p,v['id'][3],y[h])for v,p,(y,m)in zip(t['rows'],t['models'][r['model']],t['labels'],strict=True)if m[h]and(h or 'raw'in v))
   equal(v,r['BCE']);checks+=1
 if which!='A':
  data=read('B-roots.gz');assert data['order']==[x['root']for x in common]
  assert data['models'][base]==[P[base][i]for i in sel]
  for g in (1,2):checks+=scoring(common,data['models'],'y'+str(g),False,'B-common'+str(g))
  t=read('B-natural.gz')
  for r in table('B-natural'):
   v=bce((q[0],p,q[1],q[1+int(r['target'])])for q,p in zip(t['ids'],t['models'][r['model']],strict=True))
   equal(v,r['bce']);checks+=1
  ctrl=read('training-list.gz');assert len(ctrl)==len(set(x[0]for x in ctrl))==32768
  assert not {x[0]for x in ctrl}&({v['root']for v in rows}|{u[0]for u in t['ids']})
 print('replicated',which,checks,'score cells')
if __name__=='__main__':
 assert __debug__;verify(sys.argv[1]if len(sys.argv)>1 else 'all')
