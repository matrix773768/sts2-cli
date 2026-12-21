"""Expert paths for the currently reached level or isolated reference checks."""
from machine import *
from world import *
def expression(q):
 g,r,slot,s,t,e,o,d,b=q
 atom=['amount','act','respond','cost','level']
 damage='amount act *'
 block='level respond *'
 powered='amount +power act *'
 if g<5:word=atom[g]
 elif g==5:word=damage
 elif g==6:word=block
 elif g==7:word=powered
 elif g==8:word=damage+' '+block+' +'
 elif g==18:word=block+' act *'
 elif g==19:word=damage+' loseArmor cap'
 elif g==9:
  if o:return powered+' max '+damage+' max -'
  word=powered+' '+damage+' -'
 elif g==10:return 'limit act / ceil amount - clamp0 dup <=15 where cost <=energy where min'
 elif g in (11,12,13,14):
  total=damage+' sumSubset'
  if g==12:total+=' '+block+' act precede +'
  total+=' cost sumSubset <=energy where maxGroup'
  if g==13:return total+' >=threshold mean'
  if g==14:return total+' dup >=threshold where mean'
  return total
 else:raise ValueError('no demonstration')
 if not r:return ' '.join('@'+w if w in atom else w for w in word.split())
 return word+' '+['','max','min','sum','>=threshold sum','>=threshold some','mean'][r]
def program(q,reverse=False):
 v=expression(q)
 if reverse:
  for label in ('','@'):
   for a,b in [('amount','act'),('level','respond')]:v=v.replace(label+a+' '+label+b+' *',label+b+' '+label+a+' *')
 return [OP[k]for k in v.split()]+[END]
def pathcheck(records,progs,wide=True,history=False):
 data=Batch(records);v=VM(data.q,data.n,data.hidden,64,wide)
 events=[];steps=max(map(len,progs));pad=np.full((steps,len(progs)),END)
 for j,k in enumerate(progs):pad[:len(k),j]=k
 for a in pad:
  if history:events.append(np.stack((v.last,v.prev,v.sp,v.context,a,1-v.done),1))
  v.step(a,np.zeros(v.N),np.zeros(v.N))
 y=v.finish();wrong=np.flatnonzero((abs(y-data.y)>1e-9)|(v.fail!=0))
 if len(wrong):
  j=wrong[0];raise AssertionError((j,records[j],data.y[j],v.ans[j],v.fail[j],[OPS[o]for o in progs[j]],v.st[j,:v.sp[j]+1,:6]))
 return v,events
def material(rows):
 progs=[program(z[0],j%2)for j,z in enumerate(rows)]
 v,events=pathcheck(rows,progs,any(z[0][0]in (11,12,13,14)for z in rows),True)
 return np.stack(events,1).astype(np.int8)
if __name__=='__main__':
 for l in range(6):
  rows=[random_question(random.Random(99171000+i),l,i) for i in range(512)]
  print(l,material(rows).shape)
