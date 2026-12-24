"""Independent aggregation from the lightweight archive only. Python >=3.10, NumPy.
No Windows, private assets, game, training, or project imports. All failures are retained.
"""
from pathlib import Path
from collections import defaultdict
import csv,gzip,hashlib,json,math
import numpy as np

base=Path(__file__).resolve().parent
root=base.parents[1]/'docs'/base.name if base.parent.name=='experiments' else base
def read(name):return json.loads((root/name).read_bytes())
def checksum(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def interval(clusters):
 # Integer cluster sums and exposure, deterministic ancestor order.
 a=np.array([clusters[s]for s in sorted(clusters)],np.int64);n=len(a)
 rng=np.random.default_rng(261224)
 stats=np.empty((9999,a.shape[1]-1),float)
 for j in range(len(stats)):
  k=np.bincount(rng.integers(n,size=n),minlength=n)
  sums=k@a
  stats[j]=sums[1:]/sums[0]
 total=a.sum(0);result=np.vstack([total[1:]/total[0],np.percentile(stats,[2.5,97.5],axis=0)])
 return result.T.round(6).tolist()
def main():
 assert __debug__
 if (root/'MANIFEST.json').exists():
  assert read('SEAL.json')['light']==checksum(root/'MANIFEST.json')
  for f,n,h in read('MANIFEST.json'):
   if f.startswith('docs/combat-por-1-night/'):
    p=root/Path(f).relative_to('docs/combat-por-1-night')
    assert p.stat().st_size==n and checksum(p)==h,f
 data=json.loads(gzip.decompress((root/'paired.gz').read_bytes()))
 spec=read('protocol.json');report=read('results.json')
 assert checksum(root/'protocol.json')==report['protocol']==data['protocol']
 arms=data['armOrder'];W=data['worlds'];B=data['fights']
 reg=json.loads(gzip.decompress((root/'roster.gz').read_bytes()))['worlds']
 assert len(W)==spec['n'] and arms==spec['armOrder']and arms[0]=='L' and len(B)==report['donors']['settled']
 assert all(i==j and s==reg['confirmWorld'][i]['seed']and len(a)==4 for j,(i,s,*a)in enumerate(W))
 assert all(row[1]==reg['confirmCombat'][row[0]]['seed'] and len(row)==11 for row in B)
 assert len({(t[1],t[2])for t in B})==len(B) and len({t[1]for t in B})==spec['m']
 assert not ({t[1]for t in B}&{t[1]for t in W})
 rows=list(csv.DictReader((root/'tables/timing-blocks.csv').read_text('utf-8-sig').splitlines()))
 speed={}
 for m,k in enumerate(arms):
  worlds=[r[2+m]for r in W];battles=[r[7+m]for r in B]
  for name,col,j in [('natural',worlds,1),('combat',battles,0)]:
   value=next(x for x in report['results']if x['panel']==name and x['arm']==k)
   good=[x for x in col if x is not None]
   assert len(good)==value['proved']and len(col)-len(good)==value['unresolved']
   assert sum(r[j]for r in good)==value['wins']
   if name=='combat':assert abs(sum(r[1]for r in good)/len(good)-value['hp'])<1e-8
   else:
    assert all((x[0]=='Boss2Clear')==bool(x[1])for x in good)
    assert sum(x[0]=='ActionLimit'for x in good)==value['cap']
    wall=sum(float(r['fullWall'])for r in rows if r['arm']==k)
    speed[k]=len(good)/wall
    assert math.isclose(speed[k],next(t['fullRate']for t in report['timing']if t['arm']==k))
    print(k,'proved wins',value['wins'],'/',len(col),'unresolved',value['unresolved'],'validated/s',round(speed[k],5))
 def compare(panel):
  return next(r for r in report['paired']if r['panel']==panel and r['arm']=='Wide'and r['reference']=='L'and r['part']=='all')
 nw=compare('natural');cb=compare('combat');tt=arms.index('Wide')
 generations={};changes=[0,0];extra=[0,0]
 for i,s,*a in W:
  l,w=a[0],a[tt];d=(w[1]if w else 0)-(l[1]if l else 0)
  generations[s]=[1,d]
  if l and w:
   changes[0]+=d>0;changes[1]+=d<0
  else:extra[0]+=l is None;extra[1]+=w is None
 primary=interval(generations)[0]
 assert primary==[round(nw['allRate'],6),nw['itt_lo'],nw['itt_hi']]and changes==[nw['added'],nw['lost']]
 assert math.isclose(nw['lower'],nw['allRate']-extra[0]/len(W))and math.isclose(nw['upper'],nw['allRate']+extra[1]/len(W))
 clusters=defaultdict(lambda:[0]*5)
 for i,s,j,act,room,enc,hp,*a in B:
  l,w=a[0],a[tt]
  if not l or not w:continue
  clusters[s][0]+=1
  for m in range(4):clusters[s][m+1]+=w[m]-l[m]
 control=interval(clusters)
 for m,field in enumerate(['win','hp','potions','turns']):
  assert control[m]==[cb[field],cb[field+'_lo'],cb[field+'_hi']]
 print('Wide - L, estimate / 95% CI')
 print('worlds',primary,'paired discordance',changes)
 print('fights',dict(zip(['win','hp','drinks','turns'],control)))
 print('PASS')
if __name__=='__main__':main()
