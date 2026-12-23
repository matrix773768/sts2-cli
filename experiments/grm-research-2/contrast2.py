"""Discovery only. Exploit four natural, one-action deviations from BRIDGE-1."""
from menus2 import *
def collect():
 import bv,brdata
 data=[]
 for k in ('fit','development','discovery'):
  for i,z in brdata.sourcebank(k):
   v=z['view'];r=z['r']
   p=v['pre'];cs=[a['deck'][-1]for a in v['states'][:3]]
   x=compact(p,cs,r['base'],r['step'])
   y=[u.get('win')if u else None for u in z['labels']]
   a=[u.get('act1')if u else None for u in z['labels']]
   z1=[u.get('first')if u else None for u in z['labels']]
   assert len(y)==4
   x.update(s=r['seed'],part=k,i=i,y=y,y1=a,first=z1)
   data.append(x)
 assert len({x['s'] for x in data})==len(data)
 put(U/'prior.gz',data)
 print(len(data),Counter(x['part']for x in data),sum(None in x['y']for x in data))
def win(a):
 w=np.array(a,float)
 if not len(a):return [0]
 return [len(a),round(100*w.mean(),3),round(100*w.std()/math.sqrt(len(w)),2),int(sum(w>0)),int(sum(w<0))]
def logit(v):
 p=np.clip(v,1e-7,1-1e-7);return np.log(p/(1-p))
def table(data,act=True):
 acc=defaultdict(list)
 for u in data:
  for x in u['offers']:
   a=x['a']if act else 0
   p=logit(np.array(x['prob']))
   for c,d in zip(x['card'],p-p[3]):acc[a,c].append(d)
 return {str(a):{c:float(np.median(acc[b,c]))for b,c in acc if a==b}for a in set(z[0]for z in acc)}
def fixed(x,p):
 d=p[str(x['a'])]if '0'not in p else p['0']
 return int(np.argmax([0]+[d.get(k,d.get(k.rstrip('+'),0))for k in x['card']])-1)%4
def explain(data):
 T=table(data);put(U/'allpref.json',T)
 allx={};oo=[]
 for k in range(5):
  part=data[k::5];train=[r for j,r in enumerate(data)if j%5!=k]
  stage=table(train);plain=table(train,False)
  for u in part:
   for x in u['offers']:
    x['plain']=fixed(x,plain);x['static']=fixed(x,stage)
    allx[u['s'],x['t']]=x;oo.append(x)
 ans=[]
 for a in [0,1,2]:
  z=[x for x in oo if not a or x['a']==a]
  b=[x for x in z if x['base']!=3]
  s=dict(act=a,n=len(z),taken=len(b),p50skip=round(float(np.median([x['prob'][3]for x in z])),6),plain=sum(x['base']==x['plain']for x in z),fixed=sum(x['base']==x['static']for x in z),argdiff=sum(np.argmax(x['prob'])!=x['base']for x in z))
  print(s);ans.append(s)
 tab('historical-reconstruction',ans)
 counts=defaultdict(Counter);out=defaultdict(list);sc=defaultdict(list)
 for x in oo:
  a=x['a'];p=logit(np.array(x['prob']))
  for j,c0 in enumerate(x['card']):
   c=c0.rstrip('+');dup=sum(k.rstrip('+')==c for k in x['deck'])
   for key in [(a,c,-1),(a,c,min(1,dup)),(a,'ALL',min(1,dup))]:
    counts[key].update(dict(n=1,base=int(j==x['base']),fixed=int(j==x['static']),extra=int(j==x['base']and j!=x['static'])))
    if c0==c:sc[key].append(p[j]-p[3])
 for x in read(U/'prior.gz'):
  if None in x['y']:continue
  a=x['a'];probe=allx.get((x['s'],x['t']))
  if probe:
   assert x['card']==probe['card']and x['base']==probe['base']
   x.update(static=probe['static'],plain=probe['plain'])
  for j,c0 in enumerate(x['card']):
   c=c0.rstrip('+');dup=int(any(k.rstrip('+')==c for k in x['deck']))
   y=x['y'];d=y[j]-y[3]
   for key in [(a,c,-1),(a,c,dup),(a,'ALL',dup)]:out[key].append(d)
  for stage in (0,a):
   b=x['base']
   if b<3:
    dup=int(any(k.rstrip('+')==x['card'][b].rstrip('+')for k in x['deck']))
    out[stage,'chosen',dup].append(x['y'][b]-x['y'][3])
   for label,t in [('vsSkip',3),('vsFixed',x.get('static')),('vsPlain',x.get('plain'))]:
    if t is None:continue
    for name in ['y','y1']:
     if None in x[name]:continue
     t0=x[name][b]-x[name][t]
     out[stage,label+name,2].append(t0)
     if t!=b:out[stage,label+name,3].append(t0)
 rows=[]
 for k in sorted(counts.keys()|out.keys()):
  a,c,d=k;z=win(out[k]);s=sc[k]
  if c in ('ALL','chosen')or d>=2 and a>0 and d==3:print(k,z)
  rows.append(dict(act=a,card=c,duplicate=d,**dict(counts[k]),med=float(np.median(s))if s else None,forks=z[0],diff=z[1]if z[0]else None,se=z[2]if z[0]else None,save=z[3]if z[0]else None,lost=z[4]if z[0]else None))
 tab('single-menus',rows)
if __name__=='__main__':
 with job():
  if sys.argv[1]=='collect':collect()
  else:explain(historic())
