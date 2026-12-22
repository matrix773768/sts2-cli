"""Weighted execution of the handoff, using ordered sufficient counts only."""
from local import *
def prompt(sig):
 g,r,o,d,f=sig
 return (g,r,0 if f else -1,0,0,0,o,d,0)
UNIVERSE=list(itertools.product(range(20),range(7),range(2),(0,2),range(2)))
def delivery(model,sig):
 if model is None:return (),'unknown'
 return model.predict(prompt(sig))
def build(freq,mode):
 if not freq:return None
 # This corpus has a unique canonical target for every signature, verified here at each fit.
 exact={s:c for s,c in freq}
 assert len(exact)==len(freq)
 if mode in ('BS','T'):
  return B.fit([(prompt(s),c) for s,c in exact.items()],mode)
 m=B.Binder.__new__(B.Binder)
 m.mode=mode;m.exceptions={}
 m.ids={k:i for i,k in enumerate(sorted({B.fields(s,mode)[0]for s in exact}))}
 counts=Counter();mentions=Counter();joint=defaultdict(Counter);samples=[]
 for (s,c),n in freq.items():
  name,ctrl=B.fields(s,mode);idx=m.ids[name];value=B.phrases(c)
  counts[idx]+=n
  for w in value:mentions[w]+=n;joint[idx][w]+=n
  samples.append(((idx,-1,-1)+ctrl,c,n))
 m.words={}
 for k,hist in joint.items():
  def key(w):
   p=hist[w]
   return (-2*p/(counts[k]+mentions[w]),-p/mentions[w],-p,-len(w),w)
  m.words[k]=min(hist,key=key)
 frames=defaultdict(Counter)
 for q,c,n in samples:frames[q[3:]][B.compress(m.words,q,c)]+=n
 m.conflicts=sum(len(ct)>1 for ct in frames.values())
 m.tree=B.best_table({k:B.majority(ct)for k,ct in frames.items()})[1]
 if mode=='BC':
  for s,c in exact.items():
   if m._generate(s)[0]!=c:m.exceptions[s]=c
 return m
def state(m,mode):
 if m is None:return None
 result={'exceptions':sorted(m.exceptions.items()),'conflicts':m.conflicts}
 if mode=='BS':result['trees']=sorted(m.trees.items())
 else:
  result['tree']=m.tree
  if mode!='T':result.update(ids=sorted(m.ids.items()),words=sorted(m.words.items()))
 return result
def tu(x):return tuple(map(tu,x)) if isinstance(x,(list,tuple))else x
def restore(z,mode):
 if z is None:return None
 m=(B.Split if mode=='BS'else B.Binder).__new__(B.Split if mode=='BS'else B.Binder)
 m.mode=mode;m.conflicts=z['conflicts']
 m.exceptions={tu(s):tuple(c)for s,c in z['exceptions']}
 if mode=='BS':m.trees={tu(k):v for k,v in z['trees']}
 else:
  m.tree=z['tree']
  if mode!='T':m.ids={tu(k):v for k,v in z['ids']};m.words={k:tuple(v)for k,v in z['words']}
 return m
def fingerprint(model):
 return sha(raw([delivery(model,s)[0]for s in UNIVERSE]))
def key(topic,dose):return str(topic)+'-'+str(dose)
def lesson(l):
 f=D/'learn'/f'teach{l}.gz'
 assert fh(f)==js(X/'teaching.json')['files'][f'teach{l}']
 return unpack(f)
def supports(g):
 f=D/'lessonX'/f'support{g}.gz'
 assert fh(f)==js(X/'issued.json')['support'][str(g)]
 return unpack(f)
def permutations(plan):
 for m,seed in enumerate(SEEDS):
  ix=[]
  for l,n in enumerate(TRAIN):
   ids=np.random.default_rng([seed,l]).permutation(n).astype('<i4')
   assert plan['streams'][m*6+l]['digest']==sha(ids.tobytes())
   ix.append(ids)
  yield seed,ix
def packed(rows):
 return [(B.signature(q),B.canon(c),tuple(c))for q,c in rows]
def doses(z,prior,l):
 new={};previous={s[0]for s,c in prior}
 for n,(s,c,rawc)in enumerate(z,1):
  if s[0] not in previous and s[0] not in new:new[s[0]]=n
 return sorted(set(DOSES+(TRAIN[l],)+tuple(new.values()))),new
def teach():
 code=codecheck('plan');t0=time.perf_counter()
 allrows=[packed(lesson(l))for l in range(6)]
 fn={};history=[];inventory={};special=[]
 for i,(seed,order)in enumerate(permutations(code)):
  idx={};models={};counts=Counter();texts=Counter()
  def save(topic,n,freq,original,standard):
   label=key(topic,n)
   entry={'prefix':[[s,c,n0]for (s,c),n0 in freq.items()],'ids':{},'standard':standard}
   idx[label]=entry
   for mode in SYM:
    t=time.perf_counter();m=build(freq,mode);dt=time.perf_counter()-t
    blob=state(m,mode);v=raw(blob);h=sha(v)
    if (mode,h)not in fn:
     m2=restore(json.loads(v),mode)
     assert raw(state(m2,mode))==v
     fn[mode,h]=fingerprint(m)
     assert fn[mode,h]==fingerprint(m2)
    models[h]=blob;entry['ids'][mode]=h
    ct=0 if m is None else m.conflicts;ex=0 if m is None else len(m.exceptions)
    rebuild=sum(num for (sig,c),num in freq.items()if delivery(m,sig)[0]==c)
    history.append(dict(arm=mode,seed=seed,topic=topic,dose=n,regular=int(standard),roots=sum(freq.values()),signatures=len(freq),programs=len(original),canonical=len({c for s,c in freq}),labels=sum(len(c)*v for (s,c),v in freq.items()),reconstructed=rebuild,conflicts=ct,exceptions=ex,stored=len(v),model=h,function=fn[mode,h],seconds=dt))
  for l in range(6):
   z=[allrows[l][j]for j in order[l]]
   points,first=doses(z,counts,l)
   for g,n in first.items():special.append(dict(seed=seed,level=l,g=g,n=n,row=int(order[l][n-1])))
   prev=0
   for n in points:
    for s,c,rc in z[prev:n]:counts[s,c]+=1;texts[rc]+=1
    save(l,n,counts,texts,n in DOSES or n==TRAIN[l]);prev=n
  for g in (15,16,17):
   z=packed(supports(g))
   for n in (1,4):
    f=counts.copy();t=texts.copy()
    for s,c,rc in z[:n]:f[s,c]+=1;t[rc]+=1
    save(g,n,f,t,False)
  f=D/'fit'/f'{seed}.gz'
  inventory[str(seed)]=put(f,dict(index=idx,models=models))
  progress('fit',i+1,7,time.perf_counter()-t0,'learn.py')
 put('fitted.json',dict(plan=fh('plan.json'),issuer=fh('teaching.json'),corpus=fh('issued.json'),fit=fh('learn.py'),models=inventory,training=table('training',history),new=table('first',special),universe=len(UNIVERSE)))
def readfit(seed):
 f=D/'fit'/f'{seed}.gz'
 assert fh(f)==js(X/'fitted.json')['models'][str(seed)]
 return unpack(f)
def loadmodel(archive,name,mode):
 k=archive['index'][name]['ids'][mode];image=archive['models'][k]
 assert sha(raw(image))==k
 return restore(image,mode)
if __name__=='__main__':
 with job('symbolic-training'):teach()
