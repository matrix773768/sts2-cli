"""Recompute from anonymous records using NumPy only. No dependency on policy code or archive paths."""
from pathlib import Path
import numpy as np,json,gzip,sys
def read(p):
 b=p.read_bytes()
 if p.suffix=='.gz':b=gzip.decompress(b)
 return json.loads(b)
def compute(values,contrast,draws=10000):
 g=contrast['group'];arm=contrast['arm'];ref=contrast['base']
 rows=values[g.split('.')[0]]
 if g.startswith('fight.cell.'):
  rows=[y for y in rows if 'fight.cell.'+str(y.get('act'))+'.'+str(y.get('room'))==g]
 if g=='value.original':rows=rows[:384]
 if g=='value.extra':rows=rows[384:]
 if g.startswith('risk.'):
  _,target,stop=g.split('.')
  rows=[y for y in rows if y.get('arm')==target and y.get('first')==(stop=='first')]
 by={};records=0;units={}
 for entry in rows:
  a={};b={}
  for idx,labels,y in entry['data']:
   if arm in labels:a[idx]=y
   if ref in labels:b[idx]=y
  together=sorted(a.keys()&b.keys())
  if not together:continue
  records+=len(together)
  deltas=[(a[k][0]-b[k][0],a[k][1]-b[k][1],a[k][2]-b[k][2]) for k in together]
  source=entry.get('ancestor',entry['i'])
  units.setdefault((entry['stratum'],source),[]).extend(deltas)
 for (group,_),rows0 in units.items():by.setdefault(group,[]).append(np.average(rows0,axis=0))
 assert sum(map(len,by.values()))==contrast['n'] and records==contrast['pairs']
 rng=np.random.default_rng(contrast['seed']);av=[];sim=np.zeros((draws,2))
 for key in sorted(by):
  g=np.array(by[key]);avg=np.average(g,axis=0);av.append(avg)
  for left in range(0,draws,40):
   j=rng.integers(len(g),size=(min(40,draws-left),len(g)))
   sim[left:left+len(j)]+=np.average(g[j,:2],axis=1)/len(by)
 mean=np.average(av,axis=0)
 assert np.allclose(mean,[contrast[k]for k in ('hp','win','drinks')],atol=1e-10,rtol=1e-10)
 sim.sort(axis=0)
 for key,i,q in [('lo95',0,.025),('hi95',0,.975),('winLo95',1,.025),('winHi95',1,.975),('lo975',0,.0125),('hi975',0,.9875)]:
  if key not in contrast:continue
  t=q*(draws-1);j=int(t);f=t-j
  assert abs(sim[j,i]*(1-f)+sim[j+1,i]*f-contrast[key])<1.e-9,key
 return contrast['group'],arm,ref,len(rows),records,mean.tolist()
def verify(p):
 data=read(p/'paired.gz');z=read(p/'estimates.json')
 checks=[]
 for row in z['effects']:
  if row['group']in ('value','fight','value.original','value.extra') or row['group'].startswith(('risk.','fight.cell.')):
   checks.append(compute(data,row))
 for row in z['decomposition']:
  assert abs(row['omit']+row['estimate']-row['loss'])<1e-10
  if row.get('pre')!=None:assert abs(row['pre']+row['post']-row['omit'])<1e-10
 return checks
if __name__=='__main__':
 p=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).resolve().parents[2]/'docs/combat-deep-1'
 rows=verify(p)
 print('verified',len(rows))
 for row in rows:
  if row[0]in ('value','fight')and row[1:3] in (('Sync','D1'),('Carry','Width')):print(row)
