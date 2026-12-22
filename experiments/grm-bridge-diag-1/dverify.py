"""Standalone re-count, works on the portable archive with Python 3.10+ and NumPy."""
from pathlib import Path
import sys,hashlib,gzip,json,csv,math
import numpy as np
HERE=Path(__file__).resolve().parent
ARC=HERE.parent.name=='experiments'
R=HERE.parents[1] if ARC else HERE.parent/'sts2-rep'
D=R/'docs/grm-bridge-diag-1' if ARC else HERE
def obj(p):
 x=p.read_bytes()
 if p.suffix=='.gz':x=gzip.decompress(x)
 return json.loads(x)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def table(name):
 with open(D/f'tables/{name}.csv',encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def seal():
 for line in (D/'handoff/SHA256SUMS').read_text('utf8').splitlines():
  h,k=line.split();assert sha(D/'handoff'/k)==h
 for f in D.glob('*.sha256'):
  if f.name.endswith('.zip.sha256'):continue
  h,k=f.read_text().split()
  assert sha(D/k)==h
 if (D/'SEAL.json').exists():
  z=obj(D/'SEAL.json')
  assert z['manifest']==sha(D/'MANIFEST.json') and z['closed']==sha(D/'closed.json')
  for k,h in obj(D/'MANIFEST.json').items():
   p=R/k if ARC else D/Path(*Path(k).parts[2:])
   assert sha(p)==h,k
 if '--assets'in sys.argv:
  z=obj(D/'closed.json');u=R.parent/'sts2-assets'/z['assets'];f=u/z['inventory']['path']
  assert sha(f)==z['inventory']['hash'] and sha(u/'closed.json')==sha(D/'closed.json')
  rows=obj(f);assert len(rows)==z['files']
  for k,n,h in rows:assert (u/k).stat().st_size==n and sha(u/k)==h,k
  print('external',len(rows))
def avg(x):return math.fsum(x)/len(x)
def check():
 seq=obj(D/'holdout.json')['order'];assert len(seq)==len(set(seq))==480
 assert not set(seq)&{int(x['seed'])for x in table('parents')}
 members=table('roster');assert [int(x['seed'])for x in members]==seq
 t=table('receipts');assert [int(x['seed'])for x in t]==seq
 assert sum(int(x['logical'])for x in t)==obj(D/'measured.json')['logical']
 rows=obj(D/'menu-evidence.gz');truth={};preds={};fixed={}
 for seed,i,j,name,y,p,b,base,kind,hp,enemy in rows:
  assert seq[i]==seed and i<352 and 0<=j<4 and hp==('full'if j%2 else 'actual')
  assert len(y)==len(p)==4 and all(map(math.isfinite,p))
  assert truth.setdefault((i,j),y)==y and fixed.setdefault((name,i),b)==b
  assert (i,j)not in preds.setdefault(name,{})
  preds[name][i,j]=p
 assert sorted(set(i for i,j in truth))==[i for i,x in enumerate(members[:352])if int(x['n'])]
 M={};details={r['model']:r for r in table('independent')};out={}
 for m,ps in preds.items():
  assert set(ps)==set(truth)
  err={};z={}
  for (i,j),y in sorted(truth.items()):
   if None in y:continue
   q=ps[i,j];v=avg([abs((y[a]-y[-1])-(q[a]-q[-1]))for a in [0,1,2]])
   err.setdefault(i,[]).append(v);z.setdefault(i,[]).append(y[fixed[m,i]])
  M[m]=np.array([avg(x)for x in err.values()])
  assert abs(avg(M[m])-float(details[m]['mae']))<1e-10,m
  assert abs(avg([avg(x)for x in z.values()])-float(details[m]['fixedNet']))<1e-10
  assert len(M[m])==int(details[m]['n'])
 for a,b in [('X','X+H0_8'),('X+O_8','X+S_8')]:
  q=next(x for x in table('paired_scores')if x['reference']==a and x['alternative']==b and x['primary']=='1')
  v=M[a]-M[b];r=np.random.default_rng(12222026)
  boot=[]
  for _ in range(100):boot.extend(v[r.integers(len(v),size=(100,len(v)))].mean(1))
  boot.sort()
  def perc(f):
   x=f*9999;j=math.floor(x);return boot[j]+(boot[j+1]-boot[j])*(x-j)
  calc=[avg(v),*map(perc,[.025,.975,.0125,.9875])]
  np.testing.assert_allclose(calc,[float(q[x])for x in ['improvement','low95','high95','low975','high975']],atol=1e-10)
  out[a+' vs '+b]=[len(v),*calc]
 gv=obj(D/'growth-evidence.gz');g={}
 assert [r[1]for r in gv]==[i for i,x in enumerate(members[352:])if int(x['n'])]
 for seed,i,take,n,values,preds in gv:
  assert seq[i+352]==seed and take<3 and len(values)==8
  actual=dict(growth=avg([b-a for a,b,c in values]),opportunity=avg([c-a for a,b,c in values]),endpoint=avg([b for a,b,c in values]))
  for name,pr in preds.items():
   for key,v in pr.items():g.setdefault((name,key),[]).append(abs(actual[key]-v))
 for row in table('growth'):
  v=g.pop((row['model'],row['target']));assert len(v)==int(row['n'])and abs(avg(v)-float(row['mae']))<1e-9
 assert not g
 audit=table('fold_audit_final');assert len(audit)==48
 assert all(int(x['programs'])==8384 and float(x['baselineMax'])<1e-10 and (x['method']=='O'or float(x['incMax'])==0)for x in audit)
 print('verified',len(rows),len(gv),out)
if __name__=='__main__':seal();check()
