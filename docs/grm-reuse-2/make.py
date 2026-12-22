"""Private generator. No ranker or fit. One environment per key."""
from syntax import *
@lru_cache(None)
def basis():
 x=rng(559921,'collision').integers(10,size=(8,512),dtype='i4')
 f=atom_values(x);h=three_values(f,x)
 return x,f,h,[sig(v)for v in h],[expression(3,i)for i in range(4200)]
class Short(Exception):pass
def design(s,per,stages,active):
 r=rng(s,'structure')
 x,f,h,fp,form=basis()
 hidden=r.choice(140,10,replace=False)
 teaches=np.concatenate([r.choice(np.arange(b*30,b*30+30),20,replace=False)for b in hidden])
 r.shuffle(teaches)
 known={fp[j]for j in teaches};trees={form[j]for j in teaches};all_lesson=set()
 def pick(pool,n,rep):
  rows=[]
  for t in r.permutation(pool).tolist():
   if fp[t]in known or form[t]in trees:continue
   formulas=[25*t+5*int(j)+int(k)for j,k in zip(r.permutation(5)[:rep],r.permutation(5)[:rep])]
   val=[sig(vector(x,6,num))for num in formulas]
   if any(q in known for q in val)or len(set(val))<rep:continue
   rows.append((t,formulas));trees.add(form[t]);trees.update(expression(6,i)for i in formulas)
   known.add(fp[t]);known.update(val);all_lesson.add(t)
   if len(rows)==n:return rows
  raise Short('teaching')
 pool=np.flatnonzero(np.isin(trip[:,0],hidden))
 core=pick(pool,12,5)
 batch=core+pick(np.arange(4200),36,1)
 chainids=np.array([t for _,a in batch for t in a],'i4');r.shuffle(chainids)
 extra=[];potential=[]
 if stages:
  potential=pick(pool,12,5)
  # Five distinct outer contexts, staggered over the twelve blocks.
  other=pick(np.arange(4200),132,1)
  for step in range(12):
   add=[potential[(step-shift)%12][1][j]for j,shift in enumerate((0,1,3,6,9))]
   add.extend(a[0]for _,a in other[step*11:step*11+11]);r.shuffle(add)
   extra.extend(add)
 primary=[c for c,_ in core];future=[c for c,_ in potential];sources=primary+future
 leaves=set(trip[sources,0]);codes=set(map(typecode,sources))
 valid=[i for i in range(4200)if fp[i]not in known and form[i]not in trees]
 base=set(valid)
 remote=[i for i in valid if trip[i,0]not in leaves and typecode(i)not in codes]
 # Fixed columns + change in bottom op gives identical root and same third column.
 other_ops={(i//30//5,i%30)for i in sources}
 remote=[i for i in remote if (i//150,i%30)not in other_ops]
 if not remote:raise Short('U')
 choices={a:[np.array([q for q in z if q in base],dtype='i4')for z in possible(a)]for a in sources}
 right=joins();groups=Counter();gaps=0;tasks=[]
 for stage in range(stages+1):
  data=[];jobs=[]
  m=[1,2]*(per//2);v=[3,4]*(per//2)
  if stages:
   for idx in range(2):
    z=[(a,b,idx)for a in [1,2]for b in [3,4]];r.shuffle(z);jobs+=z
  else:
   r.shuffle(m);r.shuffle(v);jobs=list(zip(m,v,[0]*per))
  for a,b,late in jobs:
   offered=future if late else primary
   order=sorted(r.permutation(offered).tolist(),key=lambda k:groups[k])
   for src in order:
    if not len(choices[src][a])or not len(choices[src][b]):gaps+=1;continue
    done=False
    for _ in range(80):
     left=[src,int(r.choice(choices[src][a])),int(r.choice(choices[src][b]))]
     if len(set(fp[t]for t in left))<3:continue
     remaining=set(range(8))-set().union(*(uc[q]for q in left))
     if len(remaining)<2:continue
     l,y=sorted(r.choice(sorted(remaining),2,replace=False).tolist())
     rhs=5*list(combinations(range(8),2)).index((l,y))+int(r.integers(5))
     op=int(r.integers(5))
     candidate=[t*250+5*int(np.flatnonzero(right[t*50:t*50+50,1]==rhs)[0])+op for t in left]
     key=[expression(5,i)for i in candidate];num=[sig(run(h[q],f[rhs],op))for q in left]
     if len(set(num))!=3 or any(e in known for e in num)or any(e in trees for e in key):continue
     known.update(num);trees.update(key)
     par=int(r.integers(2**62))
     for layer,idx,sub in zip(range(3),candidate,[0,a,b]):data.append([idx,layer,sub,src,par,late,stage])
     groups[src]+=1;done=True;break
    if done:break
    gaps+=1
   else:raise Short('siblings')
  for i in range(per):
   for _ in range(1500):
    q=remote[int(r.integers(len(remote)))];cid=q*250+int(r.integers(250))
    key=expression(5,cid);val=sig(vector(x,5,cid))
    if val in known or key in trees:continue
    known.add(val);trees.add(key)
    data.append([cid,3,5,-1,int(r.integers(2**62)),0,stage]);break
   else:raise Short('U expansion')
  r.shuffle(data);tasks.extend(data)
 a=np.array(tasks,dtype='i8')
 return dict(hidden=hidden,teach=teaches,source0=np.array(primary),future=np.array(future,'i4'),chainid=chainids,
   add=np.array(extra[:16*stages],'i4'),gold=a[:,0],layer=a[:,1],sub=a[:,2],origin=a[:,3],parent=a[:,4],late=a[:,5],stage=a[:,6],remote=np.array([len(remote),gaps]))
def issue(s,n,blocks,take):
 reasons=[]
 for trial in range(100):
  try:v=design(seed(s,str(trial)),n,blocks,take);break
  except Short as err:reasons.append(str(err))
 else:raise AssertionError('no structure')
 p={};t={}
 t['lx'],t['ly']=values(s,'initial',3,v['teach'],56)
 t['mx'],t['my']=values(s,'nested',6,v['chainid'],56)
 t['local']=np.array(seed(s,'local fit')%2**31)
 if blocks:t['ax'],t['ay']=values(s,'teaching stream',6,v['add'],56)
 p['nonce']=np.array([0,seed(s,'order')%2**63],'i8')
 p['id']=rng(s,'identity').integers(2**63-1,size=len(v['gold']),dtype='i8')
 v['id']=p['id'];p['x'],p['y']=values(s,'given',5,v['gold'],4 if take else 24)
 v['vx'],v['vy']=values(s,'sealed',5,v['gold'],128)
 oracle={}
 if take:
  p['pool'],oracle['results']=values(s,'research pool',5,v['gold'],32)
  oracle['id']=p['id']
 return p,t,v,oracle,reasons
def shape(label,i):
 if label=='pilot':return [(16,0,0),(16,0,0),(16,0,0),(8,2,0)][i]
 if label=='active':return 8,0,1
 if label=='stream':return 8,12,0
 return (64 if label=='main'else 32),0,0
def produce(label,start,step):
 root=codecheck('roster');assert root['private']==fh(D/'private/seed.gz')
 if label!='pilot':codecheck('plan')
 if label in ['main','active','stream']:codecheck('freeze')
 keys=unpack(D/'private/seed.gz');clock=time.monotonic()
 cases=names(label);slice0=cases[start::step]
 for i,c in enumerate(slice0):
  ix=cases.index(c);s=keys[c];assert sha(raw(s))==root['commit'][c]
  for e,g,param in [(c,s,shape(label,ix))]+([(c+'-a',seed(s,'apilot'),(8,0,1))]if label=='pilot'and ix==2 else []):
   dest=path('private',e);fields=['public','support','private']+(['oracle']if param[2]else [])
   if not all(block(path(k,e))for k in fields):
    p,t,v,o,reasons=issue(g,*param)
    for k,a in zip(fields,[p,t,v,o]):save(path(k,e),a,reject=reasons if k=='private'else [])
  if i%4==0 or i+1==len(slice0):progress('issue-'+label+str(start),i+1,len(slice0),clock,'make.py '+' '.join(sys.argv[1:]))
if __name__=='__main__':
 with job('issue-'+'-'.join(sys.argv[1:])):produce(sys.argv[1],*map(int,sys.argv[2:]))
