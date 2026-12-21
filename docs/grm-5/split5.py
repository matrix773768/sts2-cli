from world import *
from parent5 import cpp,query
TRAIN=[16384,24576,32768,24576,16384,16384]
TRANSFER=['ordinary','entity','relation','reverse','size','joint','identified','hidden','shift','native']
def transfer(rng,k,i):
 if k=='ordinary':return random_question(rng,2,i)
 if k=='entity':return random_question(rng,2,i,held=True)
 if k=='size':return random_question(rng,2,i,scale=True)
 n=rng.randint(5,8)if k in ('joint','shift')else rng.randint(2,4)
 w=draw(rng,n,k in ('joint','shift'))
 if k in ('relation','joint'):
  q=qbase(rng,[6,8,18][i%3],1+i//3%2,n)
 elif k=='reverse':
  q=qbase(rng,9,1,n);q[6]=1
  # inverse order challenge is separately measured on a relation completely withheld below
  q[0]=19;q[8]=rng.randint(2,16)
 elif k in ('identified','shift'):
  q=qbase(rng,1,0,n)
  if w[q[2]][1]==6:w[q[2]][1]=2
 else:q=qbase(rng,[0,2][i%2],0,n)
 return record(q,w)
def real_rows(i=1):
 # Use the actual powered amount before absorption, or the native change in block. High hp avoids censoring.
 raw,cmd=query();allc=[];items=[]
 for j in range(1024):
  bucket=j%4;ii=j//4;actor=(ii%7 if bucket<2 else 7+ii%8 if bucket==2 else 15+ii%5)
  k,index,scene=raw[actor*256+ii]
  ins=cmd[actor*256+ii][:];ins[5]=180;ins[6]=0
  e,block,h,m,cost,mag,drawn,num,hand,act,vs=scene
  g=next(v['grammar']for v in vs if v['slot']==1)
  # The chosen entity is the sole target. Other visible actors are fresh distractors.
  rng=random.Random(445110+j);w=draw(rng,3);slot=rng.randrange(3)
  w[slot]=[mag,g[1],num,cost,ins[9]or 1,int(bool(ins[9])),0,0,g[2]]
  q=qbase(rng,[7,7,0,6][bucket],0,3)
  q[2]=slot;q[3]=ins[7]
  if bucket==2:ins[8]=0
  allc.append(ins);items.append((k,index,q,w))
 trees=cpp(allc,i)if i else cpp(allc[::-1],0)[::-1]
 rows=[]
 for (k,ix,q,w),tree in zip(items,trees):
  a,b=tree
  y=b[15]if q[0]==7 else b[2]-a[2]
  assert y==exact(q,w),(k,ix,q,w,y,exact(q,w))
  rows.append([q,w,y])
 return rows,[allc,trees,[[k,ix]for k,ix,_,_ in items]]
def run():
 assert read('L6-boundary.json')and sum(TRAIN)==131072
 docs={};ancestry=set();exact_ids=set();counter=Counter();seen=set()
 def emit(key,rows,secret=False):
  assert key not in docs
  hh=[];gset=Counter()
  for q,w,y in rows:
   k=sig(sorted(w));d=canonical(q,w)
   if k in ancestry:raise AssertionError((key,'world collision'))
   hh.append(k);gset[f'{q[0]}_{q[1]}_{q[6]}']+=1
   if d in exact_ids:raise AssertionError((key,'identity collision'))
   exact_ids.add(d)
  if not key=='primary':assert len(set(hh))==len(hh)
  ancestry.update(hh)
  root=T if secret else OUT/'curriculum'
  docs[key]=dict(count=len(rows),worlds=len(set(hh)),file=put(root/(key+'.gz'),rows),ancestor=sig(hh),structure=dict(gset)if not key.startswith('L6')else {})
 def distinct(count,gen):
  a=[];pool=set()
  for j in range(count):
   item=gen(j);k=sig(sorted(item[1]))
   while k in pool or k in ancestry:item=gen(j);k=sig(sorted(item[1]))
   pool.add(k);a.append(item)
  return a
 for l,n in enumerate(TRAIN):
  for label,count in [('train',n),('dev',8192),('retro',256)]:
   name=label+str(l);rng=random.Random(351008+10000*l+['train','dev','retro'].index(label))
   rows=distinct(count,lambda i:random_question(rng,l,i))
   emit(name,rows,label=='retro')
  print(now(),l,flush=True);guard()
 rows=[];idx=[];exclusions=[];taken=set(ancestry)
 for i in range(2048):
  rng=random.Random(29710007+i)
  while True:
   pair,z=primary(i,rng);ks={sig(sorted(v[1]))for v in pair}
   if len(ks)==4 and not ks&taken:break
   exclusions.append(i)
  idx.append(z);rows.extend(pair);taken.update(ks)
 put('dedup.json',dict(cause='canonical world identity only before admission',ids=exclusions))
 emit('primary',rows,True);put(T/'keys.gz',idx)
 for j,key in enumerate(TRANSFER):
  if key=='native':
   rows,proof=real_rows();put(T/'native-raw.gz',proof)
  else:
   rng=random.Random(781590+j)
   rows=distinct(1024,lambda i:transfer(rng,key,i))
  emit(key,rows,True)
 for g in [15,16,17]:
  rng=random.Random(int.from_bytes(os.urandom(16),'big'))
  rows=distinct(512,lambda i:challenge(rng,g,i))
  emit('L6-'+str(g),rows,True)
 assert not set(docs['primary']['structure'])&set().union(*(set(docs[f'train{l}']['structure'])for l in range(6)))
 put('split.json',docs);print(now(),len(exact_ids))
 state('split',n=len(exact_ids),resume='split.json',worlds=len(ancestry),prospective=True)
if __name__=='__main__':
 with job('split'):run()
