"""Generator side only. Seeds stay here. No hidden formula, layer or validation row in public files."""
from syntax import *
import secrets
STRATA=(2,1,0)
PROFILE=dict(pA=(2,16),pB=(2,48),train=(96,32),dev=(24,32),test=(64,48),deep=(32,128))
def register():
 assert not Path('roster.json').exists()
 private={};ids={};commits={}
 avoid=set(range(20261222,20261238))|set(range(20261252,20261268))
 for label,(count,n)in PROFILE.items():
  ids[label]=[]
  for j in range(count):
   case=secrets.token_hex(10);s=secrets.randbits(126)+(1<<126)
   assert s not in avoid and case not in private
   avoid.add(s);private[case]=s;commits[case]=sha(raw(s));ids[label].append(case)
 signed('roster',dict(at=now(),shape=PROFILE,ids=ids,commit=commits,private=put(D/'private/seed.gz',private),files=filegroup('common.py generate.py syntax.py PROTOCOL.md baseline.json')))
@lru_cache(None)
def fingerbank():
 x=rng(192837,'syntax fingerprint').integers(10,size=(8,512),dtype='i4');f=atom_values(x);h=three_values(f,x)
 return x,f,h,[sig(r)for r in h]
def make_b(s,hidden,teach,n):
 x,f,h,fingers=fingerbank();r=rng(s,'inner')
 blocked={fingers[i] for i in teach};learned={expression(3,t) for t in teach}
 bank=[];decoys=[];chainids=[]
 init=set(blocked);issued=set()
 def teach_outer(pool,count,rep):
  for i in r.permutation(pool):
   i=int(i)
   if fingers[i] in init or expression(3,i)in learned:continue
   ops=r.permutation(5)
   extras=r.permutation(5)
   samples=[int(25*i+5*j+k)for j,k in zip(extras[:rep],ops[:rep])]
   prints=[sig(vector(x,6,t))for t in samples]
   if any(key in issued or key in init for key in prints)or len(set(prints))!=rep:continue
   init.add(fingers[i]);issued.update(prints);learned.update(expression(6,t)for t in samples)
   chainids.extend(samples)
   yield i
   count-=1
   if not count:return
  raise ValueError('B support pool')
 bank=list(teach_outer(np.flatnonzero(np.isin(trip[:,0],hidden)),12,5))
 decoys=list(teach_outer(np.arange(4200),36,1))
 assert len(chainids)==96
 r.shuffle(chainids)
 changed=[]
 for original in bank:
  for k in range(5):
   new=original//5*5+k
   if k!=original%5 and fingers[new] not in init and expression(3,new)not in learned:
    changed.append((new,original))
 assert changed
 targets=[];relation=[];base=[];joined=joins()
 for i in range(n):
  for _ in range(5000):
   if i%4:t=src=int(r.choice(bank));rel=1
   else:t,src=changed[int(r.integers(len(changed)))];rel=0
   ix=int(t*50+r.integers(50));cid=int(ix*5+r.integers(5))
   assert joined[ix,0]==t
   code=expression(5,cid);num=sig(vector(x,5,cid))
   if code not in learned and num not in init and num not in issued:break
  else:raise ValueError('B transfer pool')
  targets.append(cid);relation.append(rel);base.append(src);issued.add(num);learned.add(code)
 return np.array(targets,'i4'),np.array(relation,'i4'),dict(inside=np.array(bank),decoy=np.array(decoys),source=np.array(base),chainid=np.array(chainids))
def values(s,label,tree,ids,width):
 x=rng(s,label).integers(10,size=(len(ids),8,width),dtype=np.int32)
 y=np.stack([vector(a,tree,g)for a,g in zip(x,ids,strict=True)])
 return x,y
def create(label,case,s,n):
 deep=label in ('pB','deep');r=rng(s,'structure')
 while True:
  hidden=r.choice(140,10,replace=False)
  lvl=np.isin(quad[:,0],hidden).astype(int)+np.isin(quad[:,1],hidden)
  if min(np.bincount(lvl,minlength=3))>=max(48,n):break
 teaches=[];weak=[]
 for b in hidden:
  teaches.extend(r.choice(np.flatnonzero(trip[:,0]==b),20,replace=False))
  weak.extend([1,1]+[0]*18)
 shuffle=r.permutation(200);teach=np.array(teaches,dtype='i4')[shuffle]
 pub={};private=dict(hidden=hidden,teach=teach)
 pub['lx'],pub['ly']=values(s,'binary support',3,teach,56)
 if deep:
  gold,kind,extras=make_b(s,hidden,teach,n);private.update(extras)
  pub['mx'],pub['my']=values(s,'nested support',6,extras['chainid'],56)
 else:
  gold=np.concatenate([r.choice(np.flatnonzero(lvl==k),n,replace=False)for k in STRATA]).astype('i4')
  kind=lvl[gold];pub['weak']=np.array(weak,'i1')[shuffle]
 perm=rng(s,'order').permutation(len(gold))
 gold=gold[perm];kind=kind[perm]
 if deep:private['source']=private['source'][perm]
 assert len(set(map(int,gold)))==len(gold)
 pub['id']=rng(s,'id').integers(2**63-1,size=len(gold),dtype='i8')
 pub['nonce']=np.array([seed(s,'public local training')%2**31,seed(s,'ties')%2**31],'i8')
 pub['x'],pub['y']=values(s,'question',5 if deep else 4,gold,24)
 private['vx'],private['vy']=values(s,'holdout',5 if deep else 4,gold,128)
 private.update(id=pub['id'],gold=gold,kind=kind)
 return pub,private
def generate(label):
 reg=codecheck('roster');refs=unpack(D/'private/seed.gz')
 assert reg['private']==fh(D/'private/seed.gz')
 if label in ('test','deep'):codecheck('freeze')
 elif label not in ('pA','pB'):codecheck('plan')
 ids=reg['ids'][label];stats={};t=time.monotonic()
 for i,c in enumerate(ids):
  assert sha(raw(refs[c]))==reg['commit'][c]
  p,v=file('public',c),file('private',c)
  if not (block(p)and block(v)):
   z,y=create(label,c,refs[c],reg['shape'][label][1])
   save(p,z);save(v,y)
  stats[c]=[block(p)['hash'],block(v)['hash']]
  if i%12==0 or i+1==len(ids):progress('generate-'+label,i+1,len(ids),t,'generate.py '+label)
 signed('issued-'+label,dict(roster=fh('roster.json'),hashes=stats,files=filegroup('generate.py syntax.py')))
if __name__=='__main__':
 for label in sys.argv[1:]:
  with job('generate-'+label):
   if label=='register':register()
   else:generate(label)
