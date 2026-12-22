"""Reconstruct schedules from the stored utility tape. No calls to the online kernel."""
from reference import *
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
def audit_one(z,p,extra):
 order=np.random.default_rng(int(hashlib.sha256((str(int(p['nonce'][1]))+'/B').encode()).hexdigest()[:16],16))
 order.permutation(210000);ops=order.random((210000,5)).argsort(1).tolist()
 n=len(z['id']);m=len(z['arms']);arms=z['arms'].tolist();tags=z['tags'].tolist()
 saved=z['short'].tolist();length=z['length'].tolist();bids=z['bids'].tolist()
 cost=Counter();flags=np.zeros((n,7,4),'i4')
 # Compact verification by comparing the flattened planned and executed prefix.
 for i in range(n):
  sizes=length[i];q=[v[:h]for v,h in zip(saved[i],sizes)]
  assert all(len(v)==len(set(v))and min(v,default=0)>=0 for v in q)
  assert sizes==[26,48,80,26]
  for j,meth in enumerate(arms):
   if meth in 'BH':queues=q;values=None
   elif meth[0]!='R':
    queues=[q[0]];values=[bids[i][tags.index(meth)][:26]]
    row=bids[i][tags.index(meth)]
    for r,l,h in [(1,26,74),(2,74,154)]:
     if r==2 and meth[0]=='D':break
     weights=row[l:h];loc=sorted(range(h-l),key=lambda t:-weights[t])
     queues.append([q[r][k]for k in loc]);values.append([weights[k]for k in loc])
   else:assert arms[j-1]=='E'+meth[1:]
   rank=int(z['rank'][i,j])or 128
   trace,drop=schedule(meth,queues,values,rank)
   assert drop==z['dups'][i,j].tolist()
   codes=[];lanes=[];slots=[]
   for lane,slot,idx in trace:
    codes.extend(5*idx+op for op in ops[idx]);lanes.extend([lane]*5);slots.extend([slot]*5)
   assert codes[:rank]==z['ids'][i,j,:rank].tolist()
   assert lanes[:rank]==z['route'][i,j,:rank].tolist()
   assert slots[:rank]==z['slot'][i,j,:rank].tolist()
   if meth[0]=='E':
    paid=min(32,rank);seq=lanes[:paid]
    flags[i,int(meth[1:])]=[seq.count(t)for t in (1,2,0)]+[seq[0]]
   cost.update(dict(blocks=len(trace),calls=rank,skips=sum(drop)))
 return dict(cost),flags
def audit(first,step):
 codecheck('submission');t=time.monotonic();cases=ids('main')[first::step];out=[]
 for i,c in enumerate(cases):
  f=path('sched',c)
  if not block(f):
   data=load(path('pred/main',c));cost,flags=audit_one(data,load(path('public',c)),False)
   save(f,dict(flags=flags),**cost)
  out.append(dict(env=c,**block(f)))
  if i%3==0 or i+1==len(cases):progress('dispatch'+str(first),i+1,len(cases),t,'dispatch_audit.py '+' '.join(sys.argv[1:]))
 table('dispatch'+str(first),out)
if __name__=='__main__':
 with job('dispatch'+'-'.join(sys.argv[1:])):audit(*map(int,sys.argv[1:]))
