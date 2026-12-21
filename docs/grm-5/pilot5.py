from driver import *
from parent5 import cpp,query
from world import random_question,primary
def check():
 z=np.array([[0,0,0,1,2,1,0,0,0]]);f=np.ones((1,5,8));n=np.array([2])
 def one(ops,b=8):
  v=VM(z,n,f,b)
  for k in ops.split():v.step(np.array([OP[k]]),np.array([0]),np.array([0.]))
  return v
 assert one('amount',0).fail[0]==1 and one('amount',0).ans[0]==MISSING
 assert one('dup').fail[0]==3 and one('amount return').fail[0]==4
 assert one('amount @amount + sum return').ans[0]==4
 assert one('amount <=energy not sum return').ans[0]==0
 assert one('amount amount <=energy not where max return').ans[0]==INF
 assert one('@act dup - dup /').fail[0]==6
 assert one('act act',2).cost[0,0]==2 and one('act act',2).fail[0]==1
 assert one('act act',8).cost[0,0]==4
 # two isolated worlds and shifted slot binding
 rows=[[[0,0,0,1,2,1,0,0,0],[[j,1,0,1,2,1,0,0,0],[4,3,1,1,3,1,0,0,1]],j]for j in [2,3]]
 b=Batch(rows);assert keybytes(b,0,0,True,64,128)==keybytes(b,1,0,True,64,128)
 v=VM(b.q,b.n,b.hidden,64)
 v.step(np.array([5,5]),np.zeros(2),np.zeros(2))
 assert v.st[0,1,0]==2 and v.st[1,1,0]==3
 b.keys[1,0,0]+=8;assert keybytes(b,0,0,True,64,128)!=keybytes(b,1,0,True,64,128)
 assert sorted(sum(DOMAIN,[]))==sorted(OP)
 return True
def run():
 assert read('L6-boundary.json')and check()
 ss=[8101,8102,8103,8104,8105,8106,8107]
 base=[random_question(random.Random(43101+i),2,i)for i in range(1536)]
 raw,cmd=query();pan=[random_question(random.Random(89012+i),0,i)for i in range(512)]
 # pilot uses only old functional families with a separate engineering identity, no primary template
 data=Batch(pan);trace=[];speeds=[];tick=[]
 for b in range(3):
  t=time.perf_counter()
  for l in range(6):material([random_question(random.Random(99171000+i),l,i)for i in range(512)])
  other=sum(sum(a)for _ in range(512)for a in itertools.combinations(range(7),3))
  time1=time.perf_counter()-t;t=time.perf_counter()
  r=cpp(cmd[:256],1);r2=cpp(cmd[:256][::-1],0)
  assert r==r2[::-1];native=time.perf_counter()-t
  tick.append(dict(block=b,ref=3072/time1,native=512/native,peak=rss()))
 print('reference',tick,flush=True)
 for arm in ARMS:
  net,opt=initnet(arm,ss);bank=pool(base,7,net.V,net.a)
  v=bank[0];x=bank[1]
  for b in range(3):
   specs=block(net,opt,bank,2,32*b,32*b+32,len(base),.25,.5,24)
   res,info=evaluate(net,v,x,64,20,trace=True)
   tt=time.perf_counter()
   y=io.BytesIO();np.savez_compressed(y,**res)
   f=np.load(io.BytesIO(y.getvalue()))
   assert all(np.array_equal(f[k],v0)for k,v0 in res.items())
   verify=time.perf_counter()-tt
   speeds.append(dict(arm=arm,part=b,**specs,**info,archive_time=verify,bytes=len(y.getvalue()),peak=rss()))
   if b==2:print(arm,round(specs['hz'],1),round(info['elapsed'],2),rss(),net.params(),flush=True)
  blob=serialize(checkpoint(net,opt,2,96,dict(rate=.5)))
  t=time.perf_counter();h=compare_resume(net,opt,bank,2,96,len(base),.25,.5,blob,24)
  ref,_,_=restore(blob);cold,_=evaluate(ref,v,x,64,20,shuffle=88,trace=True)
  assert all(np.array_equal(res[k],cold[k])for k in res)
  trace.append(dict(arm=arm,resume=h,size=len(blob),sec=time.perf_counter()-t))
  guard()
 tab('pilot',speeds);put('pilot.json',dict(reference=tick,resume=trace,clock=now()))
 state('pilot',2,96,1536,min(r['hz']for r in speeds if r['part']),resume='pilot.json',peak=rss())
if __name__=='__main__':
 with job('pilot'):run()
