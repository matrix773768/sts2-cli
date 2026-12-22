"""Independent numeric label and dispatch reconstruction. No online scorer or analyzer imported."""
from base import *
parent()
from reference import evaluate, matrix, check_lesson, canonical, A,T, L, full

def independent(v,p,z,tag):
 arms=z['arms'].tolist()
 n=len(z['id']);m=len(arms)
 answer=np.zeros((n,m,5),'i4');counts=np.zeros((n,m,4),'i4')
 assert np.array_equal(z['id'],p['id']) and np.array_equal(z['id'],v['id'])
 for i,(gold,r)in enumerate(zip(v['gold'],z['rank'])):
  assert np.array_equal(evaluate(p['x'][i],'L',gold),p['y'][i])
  u=evaluate(v['vx'][i],'L',gold);assert np.array_equal(u,v['vy'][i])
  assert (r>=0).all()and (r<=128).all()
  code=z['ids'][i];step=np.arange(128)[None,:]
  valid=step<np.where(r>0,r,128)[:,None]
  assert np.all(code[~valid]==-1)and np.all(z['route'][i][~valid]==-1)
  active=code[valid];distinct,inverse=np.unique(active,return_inverse=True)
  assert distinct.min()>=0 and distinct.max()<1050000
  values=matrix(p['x'][i],distinct)
  hit=(values==p['y'][i]).all(1)
  assert np.array_equal(hit[inverse],(step==r[:,None]-1)[valid])
  ordered=np.sort(code,axis=1)
  assert not np.any((ordered[:,1:]==ordered[:,:-1])&(ordered[:,1:]>=0))
  candidates=code[np.arange(m),np.maximum(0,r-1)].copy();candidates[r==0]=-1
  matches=np.zeros(m,'i4')
  for item in np.unique(candidates[r>0]):
   matches[candidates==item]=int((evaluate(v['vx'][i],'L',item)==u).sum())
  answer[i]=np.stack([r,candidates,matches,candidates==gold,r<0],1)
  for k in K:
   paid=np.minimum(k,np.where(r>0,r,128))
   selected=step<paid[:,None]
   assert not np.any(selected&~valid)
   first=(r>0)&(r<=k)
   assert np.array_equal(first,np.logical_or.reduceat(hit[inverse] & (np.broadcast_to(step,code.shape)[valid]<k),np.r_[0,np.cumsum(valid.sum(1))[:-1]]))
   if k==128:
    for j in range(4):counts[i,:,j]=(selected&(z['route'][i]==j)).sum(1)
    assert (counts[i].sum(1)==paid).all()
 return answer,counts

def schedule(arm,queues,prices,limit):
 # Explicitly drop previous full blocks and compare scores for each legal prefix.
 pos=[0,0,0,0];drop=pos.copy();chosen=[];history=set();prior=0
 c=arm[0]
 for turn in range((limit+4)//5):
  if c in 'BH':lane=0 if c=='B'else 3
  else:
   valid=[]
   for j in ([1,0]if c=='D'else [1,2,0]):
    while pos[j]<len(queues[j])and queues[j][pos[j]]in history:pos[j]+=1;drop[j]+=1
    if pos[j]<len(queues[j]):valid.append(j)
   if c=='R':
    lane=next(q for q in ((prior+1)%3,(prior+2)%3,prior)if q in valid);prior=lane
   else:
    best=-1;lane=-1
    for j in valid:
     mass=0.;h=0
     for item in range(pos[j],len(queues[j])):
      if queues[j][item]in history:continue
      h+=1;mass+=prices[j][item]
      if mass/h>best:best=mass/h;lane=j
      if h==4:break
    assert lane>=0
  i=pos[lane];index=queues[lane][i];pos[lane]+=1
  assert index not in history
  history.add(index);chosen.append((lane,i,index))
 return chosen,drop
def verify_dispatch(p,z):
 order=np.random.default_rng(int(hashlib.sha256((str(int(p['nonce'][1]))+'/B').encode()).hexdigest()[:16],16))
 order.permutation(210000);ops=order.random((210000,5)).argsort(1).tolist()
 n=len(z['id']);m=len(z['arms'])
 total=0;charged=0
 assert np.all(z['short'][:,:,0]==z['short'][:,:1,0])
 for i in range(n):
  for j in range(m):
   nums=z['length'][i,j]
   assert nums.tolist()==[26,48,80]
   rank=int(z['rank'][i,j])or 128
   q=[r[:int(w)].tolist()for r,w in zip(z['ordered'][i,j],nums)]
   for k,v in enumerate(q):
    assert len(set(v))==len(v) and set(v)==set(z['short'][i,j,k,:len(v)].tolist())and min(v)>=0
    if k==0:assert v==z['short'][i,j,0,:len(v)].tolist()
    else:assert (np.diff(z['bids'][i,j,k,:len(v)])<=0).all()
   trace,drop=schedule('E',q,z['bids'][i,j].tolist(),rank)
   assert drop==z['dups'][i,j].tolist()
   codes=[];lanes=[];slots=[]
   for lane,slot,index in trace:
    codes.extend(5*index+op for op in ops[index]);lanes.extend([lane]*5);slots.extend([slot]*5)
   for key,data in [('ids',codes),('route',lanes),('slot',slots)]:assert data[:rank]==z[key][i,j,:rank].tolist()
   total+=len(trace);charged+=rank
 return total,charged
def exemplar(c,tag):
 t=time.perf_counter();p=load(path('public',c));v=load(path('private',c));z=load(path('pred/'+tag,c))
 a=load(path('scores/'+tag,c));m=load(path('model',c));s=load(path('support',c))
 assert block(path('scores/'+tag,c))['submission']==fh(path('pred/'+tag,c))
 assert np.array_equal(a['arms'],z['arms'])
 assert all(np.array_equal(v[k],a[k])for k in ['id','gold','parent','layer','origin','sub'])
 for x,y,sig,flag in [('lx','ly','teach',False),('mx','my','chainid',True)]:
  freq,pairs,counts=check_lesson(s[x],s[y],m,v[sig],flag)
  if flag:assert set(m['real'])=={k for k in freq if len(pairs[k])>=2}
  else:assert set(m['lib'])==set(freq)
 for par in set(v['parent'][v['layer']<3]):
  loc=v['parent']==par
  assert sorted(v['layer'][loc])==[0,1,2] and len(set(v['origin'][loc]))==1
  assert len(set(L[k//5][1]*5+k%5 for k in v['gold'][loc]))==1
 assert np.bincount(v['sub']).tolist()==[len(p['id'])//4]+[len(p['id'])//8]*4+[len(p['id'])//4]
 answer,cost=independent(v,p,z,tag)
 assert np.array_equal(answer,a['table'])
 blocks,charges=verify_dispatch(p,z)
 assert charges==cost.sum()
 h=save(path('verification/'+tag,c),dict(answers=answer,charged=cost),score=fh(path('scores/'+tag,c)),pred=fh(path('pred/'+tag,c)))['hash']
 return dict(env=c,tag=tag,seconds=time.perf_counter()-t,answers=answer.shape[0]*answer.shape[1],charged=charges,blocks=blocks,hash=h,
  differences=int(np.sum(z['owner']!=z['owner'][:,:1])),changed=int((z['short']!=z['short'][:,:1]).any((2,3)).sum()))
def run(tag,offset=0,step=1):
 if tag=='main':codecheck('submission')
 items=(names(tag)[1:]if tag=='pilot'else names(tag))[offset::step];out=[]
 t=time.monotonic()
 for i,c in enumerate(items):
  out.append(exemplar(c,tag));progress('audit-'+tag+str(offset),i+1,len(items),t)
 table('audit-'+tag+str(offset),out)
 print(now(),out[-1])
if __name__=='__main__':
 with job('audit-'+'-'.join(sys.argv[1:])):run(sys.argv[1],*map(int,sys.argv[2:]))
