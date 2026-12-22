"""Same-ancestor, same-act, ordered subset interventions. No shared donors between roots."""
from brbase import *
from brpanel import *
from brphysical import root
def draw(r,j):
 import bv,public8 as pub
 a=source(r);z=rng('opportunities',r['section'],j);acts=defaultdict(list)
 for x in pub.candidates(a):
  if not supported(public(query(a,x['step']))):acts[x['ov_pre']['act']].append(x['step'])
 anchors=[]
 for act,seq in acts.items():
  anchors.extend(seq[i:]for i in range(len(seq)-3))
 if not anchors:return
 # Prefer four distinct ordered subsequences. Keep any smaller opportunity count explicit.
 long=[v for v in anchors if len(v)>=5]
 opts=long or anchors
 seq=opts[int(z.integers(len(opts)))]
 shots=[]
 for h in range(2,6):
  if h>=len(seq):continue
  comb=list(itertools.combinations(seq[1:],h));z.shuffle(comb)
  shots.append([list(x)for x in comb])
 suffixes=[x for level in itertools.zip_longest(*shots)for x in level if x is not None][:4]
 t=seq[0];q=query(a,t);v=public(q)
 order=[suffixes[i%len(suffixes)]for i in range(4)]
 return dict(r,step=t,base=q['decision']['base'],query=sig(q),suffixes=order,distinct=len(suffixes),take=int(z.integers(3)),opportunity=[int(z.integers(3))for _ in order],act=v['pre']['act'])
def select(k,n,start=0):
 rr=read(U/f'design/{k}.gz')
 p=U/f'design/{k}Growth.gz'
 if p.exists():return read(p)
 chosen=[];na=[]
 for i,r in enumerate(rr[start:],start):
  if len(chosen)==n:break
  z=draw(r,i)
  if z:chosen.append(z)
  else:na.append(i)
 print('growth',k,len(chosen),len(na),Counter(x['distinct']for x in chosen))
 put(p,chosen);put(U/f'design/{k}NA.json',dict(skipped=na,requested=n))
 return chosen
def init(mode=None):
 global call,player
 call=helper();player=None
 if mode:
  from brpolicy import Player
  player=Player(mode)
def view_after(out,v):
 s=out['pre'];p=dict(v['pre'],deck=s['deck'],instances=s['instances'])
 check_source(p,s,True)
 cc=out['audit'][-1]['checks'];assert all(y['adjacent']for y in cc)
 assert cc[3]['stored']is None
 return dict(v,pre=p,states=[dict(p,deck=p['deck']+[y['stored']])for y in cc[:3]]+[p])
def draft(job):
 k,j,r,cont=job
 dest=root(k,j,'tasks')
 if dest.exists():return fh(dest)
 a=source(r);t=r['step'];q=query(a,t);assert sig(q)==r['query']
 v=public(q);assert supported(v)is None
 n=r['take'];moves={};cache={};series=[];off=[]
 def inspect(steps,ix):
  token=sig([steps,ix])
  if token not in cache:
   z=call(prefix(a,steps,[*ix,3]))
   if 'failure'in z:raise ValueError(z)
   u=view_after(z,v)
   cache[token]=(u,sig(z['audit']))
  return cache[token]
 def pick(u,tag):
  key=sig([u,tag])
  if key not in moves:
   if tag=='L':out=scorer()(u,a,t);ch=out['pick']
   else:
    out=player.eval(u,tag);ch=out['choice']
   moves[key]=dict(tag=tag,view=u,scores=out['scores'],choice=ch)
  return moves[key]['choice'],key
 def path(name,steps,first=None,policy='L',second=None):
  ix=[];evidence=[];state=None
  for b in range(len(steps)):
   if b==0:u=v;audit=None
   else:
    u,audit=inspect(steps[:b+1],ix)
    check_source(state,u['pre'])
   force=first if b==0 else second if b==1 else None
   ch,key=(force,None)if force is not None else pick(u,policy)
   ix.append(ch);evidence.append([audit,key]);state=u['states'][ch]
  return dict(name=name,state=state,base=prefix(a,steps,ix),evidence=evidence)
 z=call(prefix(a,[t],[3]));assert 'failure'not in z
 check_source(v['pre'],z['pre'],True)
 assert pick(v,'L')[0]==r['base']
 for m,tail in enumerate(r['suffixes']):
  steps=[t,*tail]
  styles=[path('A0',[t],n),path('S0',[t],3),path('Ah',steps,n),path('Sh',steps,3),path('Ar',steps[:2],n,second=r['opportunity'][m]),path('Sr',steps[:2],3,second=r['opportunity'][m])]
  if m==0 and cont:styles.extend(path(policy,steps,policy=policy)for policy in ARMS)
  for z in styles:
   if len(z['evidence'])>1 and z['base']['rp6']['items'][1]['pick']!=3:
    assert len(z['state']['deck'])>len(v['pre']['deck'])
  ts=[target(v,r['section'],j,m*2+i,True)for i in range(2)]
  series.append(dict(styles=styles,targets=ts))
 put(dest,dict(summary=dict(source=r,view=v),groups=series,moves=moves))
 return fh(dest)
def plan(k,n,mode=None,start=0,nw=2):
 rr=select(k,n,start);external=k+'Growth';t=time.monotonic()
 with ProcessPoolExecutor(nw,initializer=init,initargs=(mode,))as pool:
  hashes=[]
  for i,h in enumerate(pool.map(draft,[(external,j,r,bool(mode))for j,r in enumerate(rr)]),1):
   hashes.append(h)
   if i%16==0 or i==len(rr):update(external+'-design',i,len(rr),t)
 put(U/f'design/{external}.json',dict(mode=mode,count=len(hashes),hashes=hashes))
if __name__=='__main__':
 with job():plan(sys.argv[1],int(sys.argv[2]),None if sys.argv[3]=='none'else sys.argv[3],int(sys.argv[4]),int(sys.argv[5]))
