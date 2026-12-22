"""Post-submission evidence: parent path ranks, traffic, hits and short-list exhaustions."""
from base import *
parent()
from reference import A,T,L,matrix
import syntax as syn
def resolve(k):
 if k.startswith('E'):return 'E',int(k[1]),0,0
 arm,q,g=k.split('-');return arm[0],int(arm[1]),int(q),float(g)
def lists(q,small=False):
 s=np.stack([q[i,:v]for i,v in [(0,26)]])if small else q
 return set(map(int,s[s>=0]))
def evaluate_short(p,v,z,i,idx):
 # Enumerate the union of all invited pairs at this question, including the five complete operations.
 universe=sorted(set(int(k)for k in z['short'][i,idx].ravel()if k>=0))
 codes=(5*np.array(universe)[:,None]+np.arange(5)).ravel()
 pub=matrix(p['x'][i],codes)
 can=codes[(pub==p['y'][i]).all(1)]
 good=can[(matrix(v['vx'][i],can)==v['vy'][i]).all(1)]if len(can)else can
 return set(good.tolist()),len(codes),len(can)
def vector(a,b):
 r=np.tanh(.56*(a-a.mean()));p=np.tanh(.56*(b-b.sum((0,1))/56.))
 x,y,u=syn.atoms.T
 l=np.where(u==4,y,x);h=np.where(u==4,x,y)
 d=(p[l,h,0]+p[h,l,0])*.5+.4*np.where(u<3,0,p[l,h,1]-p[h,l,1])
 ix,third,g=syn.trip.T
 lo=l[ix];hi=h[ix]
 joined=(p[lo,third,2]+p[hi,third,2])*.5
 ch=.7*(r[l]+r[h])+.74*d
 tri=np.tanh((ch[ix]+.7*r[third]+.53*joined)/1.72)
 return np.stack([r[lo],r[hi],r[third],d[ix],joined,tri],1)
def geometry(m):
 rev=defaultdict(list)
 cols=[(*A[b][:2],j)for b,j,k in T]
 for s in np.flatnonzero(m['plausible']).tolist():
  x,h,g=T[s];l,r,op=A[x]
  order=(r,l,h)if op==4 else (l,r,h)
  for k,items in enumerate(syn.possible(s)):
   for t in items:
    # Public edges. Independent path scoring using only the kept pieces.
    rev[t].append((s,k,[.47*int(j in cols[t])for j in order]+[.7*int(x==T[t][0]),.4*int(k!=1),.32]))
 cache={}
 for k,rows in rev.items():
  rows.sort(key=lambda h:(h[1],h[0]))
  s,ed,keep=zip(*rows);s=np.asarray(s);ed=np.asarray(ed)
  val=m['confidence'][s]+np.choose(ed,[0.,2.4,2.4,1.45,0.])
  assert m['owner'][k]==s[val.argmax()]
  cache[k]=(s,ed,np.asarray(keep),val)
 return cache
def rank_path(m,edges,goal,source,owner,kind,a,b,scale):
 if goal not in edges:
  assert owner<0;return [0,0,0,0,0]
 src,op,weights,base=edges[goal];prev=np.argsort(-base,kind='stable')
 if a is not None:
  val=vector(a,b)[src];adj=np.tanh(.53*(val*weights).sum(1))
  score=base+scale*.84*adj
 else:score=base
 order=np.argsort(-score,kind='stable')
 assert owner==src[order[0]]and kind==op[order[0]],(goal,owner,src[order[0]])
 def position(arr,q):
  ix=np.flatnonzero(src[arr]==q)
  return int(ix[0]+1)if len(ix)else 0
 return [len(src),position(prev,source),position(order,source),position(order,src[prev[0]]),position(prev,owner)]
def process(tag,c):
 if tag=='main':
  lock=codecheck('submission');assert lock['main'][c]==fh(path('pred/main',c))
  scale=codecheck('freeze')['scale']
 elif tag=='dev':scale=codecheck('selection')['scale']
 else:scale=1.45
 p=load(path('public',c));m=load(path('model',c));v=load(path('scores/'+tag,c))
 hidden=load(path('private',c));y=load(path('roles/'+tag,c));z=load(path('pred/'+tag,c));labs=y['labels'].tolist()
 assert np.array_equal(v['id'],p['id'])and np.array_equal(z['id'],p['id'])
 ix=[];labels=[];loc=[];tags=[]
 for k,q in enumerate(z['arms'].tolist()):
  arm,j,dose,w=resolve(q)
  if arm=='E'or (dose==(16 if tag=='pilot'else 1024)and w==scale):
   ix.append(k);labels.append((arm,j));loc.append(None if arm=='E'else labs.index(f'{dose}/{j}/{arm}'));tags.append(q)
 assert labels==[(a,s)for s in range(len(ix)//4)for a in ARMS]
 n=len(p['id']);h=len(ix)
 edges=geometry(m);assert sum(len(g[0])for g in edges.values())==int(z['edgecount'])
 sample=set(i for a in range(4)for i in np.flatnonzero(v['layer']==a)[:2])
 # Flags are stored per question and physical arm; all positions are one-based except slot labels.
 pathinfo=np.zeros((n,h,5),'i4')
 flags={k:np.zeros((n,h),'i4')for k in 'admitted touched valid selected early_miss other in_original rederived lost_origin any_found ok_count used_route source_match'.split()}
 counts={k:np.zeros((n,h),'i4')for k in 'owner_changed touched_owner short_changed new_pairs ranked_pairs inspected'.split()}
 lane=np.empty((n,h,3,3),'i2')
 audit=np.zeros((n,3),'i4')
 for i in range(n):
  gold=int(v['gold'][i]);source=int(v['origin'][i]);goal=gold//250
  if i in sample:
   good,paid,compatible=evaluate_short(p,hidden,z,i,ix);audit[i]=[paid,compatible,len(good)]
  oldset=lists(z['short'][i,0]);truth=v['table'][i]
  for r,(pos,slot)in enumerate(zip(ix,loc)):
   rank,num,held,match,bad=truth[pos].tolist()
   paid=rank or 128;limit=min(paid,32)
   own=z['owner'][i,pos];kind=z['kind'][i,pos];chosen=z['ids'][i,pos,:limit];routes=z['route'][i,pos]
   viable=lists(z['short'][i,pos]);assert 0<=len(viable)<=154
   assert np.array_equal(z['short'][i,0,0],z['short'][i,pos,0])
   changed=own!=m['owner'];assert not (changed&(m['owner']<0)).any()
   counts['owner_changed'][i,r]=changed.sum()
   counts['touched_owner'][i,r]=sum(int(changed[k//50])for k in viable)
   counts['short_changed'][i,r]=int(viable!=oldset)
   counts['new_pairs'][i,r]=len(viable-oldset)
   counts['ranked_pairs'][i,r]=len(viable)
   counts['inspected'][i,r]=int(z['edgecount'])if slot is not None else 0
   attempted=(rank>0 and rank<=32);ok=attempted and held==128
   flags['admitted'][i,r]=gold//5 in viable
   flags['touched'][i,r]=gold in chosen
   flags['valid'][i,r]=ok
   flags['selected'][i,r]=attempted
   flags['early_miss'][i,r]=attempted and not ok
   flags['other'][i,r]=ok and not match
   flags['in_original'][i,r]=source in m['real']
   flags['rederived'][i,r]=int(own[goal])!=int(m['owner'][goal])
   flags['lost_origin'][i,r]=source>=0 and source==m['owner'][goal]and source!=own[goal]
   flags['used_route'][i,r]=int(routes[rank-1])if attempted else -1
   flags['source_match'][i,r]=source>=0 and source==own[goal]
   if i in sample:
    present=sum(int(k//5 in viable)for k in good)
    flags['any_found'][i,r]=present>0;flags['ok_count'][i,r]=present
    assert (not ok or num in good) and (gold//5 not in viable or gold in good)
   if v['layer'][i]in (1,2):
    a,b=(None,None)if slot is None else (y['active'][slot,i].astype('f8'),y['pair'][slot,i].astype('f8'))
    pathinfo[i,r]=rank_path(m,edges,goal,source,own[goal],kind[goal],a,b,scale)
   for j,k in enumerate(K):
    take=routes[:min(paid,k)]
    lane[i,r,j]=np.bincount(take,minlength=3)
 data=dict(labels=np.array(tags),pathinfo=pathinfo,lane=lane,layer=v['layer'],sub=v['sub'],id=p['id'],audit=audit,table=v['table'][:,ix],**flags,**counts)
 proof=save(path('trace/'+tag,c),data)
 return dict(env=c,hash=proof['hash'],n=n,arms=h,edges=z['edgecount'],routes=counts['inspected'].sum(),sample=len(sample),invitations=audit[:,0].sum(),valid=audit[:,2].sum())
def parts(tag,offset,step):
 cases=names(tag)[1:]if tag=='pilot'else names(tag);cases=cases[offset::step]
 t=time.monotonic();proof=[]
 for i,c in enumerate(cases):
  proof.append(process(tag,c));progress('trace-'+tag+str(offset),i+1,len(cases),t)
 table('trace-'+tag+str(offset),proof)
 print(now(),proof[-1])
if __name__=='__main__':
 with job('traces-'+'-'.join(sys.argv[1:])):parts(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))
