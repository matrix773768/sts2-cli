"""Serial paired K32 timing only. Redo the steps and stop, including selection and sorting."""
from solve import *
def accounting(controls):
 # Per-environment CPU blocks to amortize Windows process-clock granularity.
 out=[];t=time.monotonic()
 for deep in [False,True]:
  label='deep'if deep else 'test';arms=MULTI if deep else MAINS
  ids=names(label)[:4 if deep else 8]
  for pos,c in enumerate(ids):
   pub,net=public(c,'strong',label);ref=load(answer(c,'strong'))
   key=deep_ties(pub)if deep else ties(pub)
   if not deep:cls=classify(net['lib'])
   order=rng(52321+pos,'CPU').permutation(len(arms)+int(not deep))
   for j in order:
    start=time.process_time();begin=time.perf_counter()
    prefix=[]
    for i in range(12):
     x,y=pub['x'][i],pub['y'][i]
     if deep:
      data=deep_static(x,y,net)[0]
      top=deep_rank(*data[3:],net,arms[j],key)
      r,_=deep_act(data,top,32)
     elif j==len(arms):
      z=atom_values(x);r=call('full',quad,z,y)
     else:
      ctx=static(x,y,net,key,cls)[0];r=act(ctx,controls[j],buffer(32),32,False)
     prefix.append(r)
    cpu=time.process_time()-start;dt=time.perf_counter()-begin
    if j<len(arms):assert prefix==[int(x)if x<=32 else 0 for x in ref['rank'][:12,j]]
    else:assert min(prefix)>0
    out.append(dict(env=c,panel=label,method='full'if j==len(arms)else arms[j],wall=dt,cpu=cpu,n=12))
   progress('cpu-'+label,pos+1,len(ids),t,'bench.py')
 table('accounting',out)
def bench():
 assert js('submitted.json')['files']['freeze.json']==fh('freeze.json')
 codecheck('freeze')
 controls=controllers();stats=[];t=time.monotonic()
 clock=time.perf_counter_ns
 for deep in [False,True]:
  label='deep' if deep else 'test';ids=names(label)[:4 if deep else 8]
  arms=MULTI if deep else MAINS
  for pos,c in enumerate(ids):
   pub,net=public(c,'strong',label)
   # The controller is called with one question only. Expected answers are compared after timing.
   ref=load(answer(c,'strong'));key=deep_ties(pub)if deep else ties(pub)
   if not deep:cls=classify(net['lib'])
   order=rng(74312+pos,'paired timer')
   for i in range(12):
    x,y=pub['x'][i],pub['y'][i]
    for h in order.permutation(len(arms)+int(not deep)):
     row=dict(env=c,index=i,panel=label,arm='full'if h==len(arms)else arms[h])
     start=clock()
     if deep:
      data,parts=deep_static(x,y,net)
      tm=clock();select=deep_rank(*data[3:],net,arms[h],key)
      chosen=clock();r,res=deep_act(data,select,32);end=clock()
      parts.extend([(chosen-tm)*1e-9,0.]);selection=chosen
      ops=select[:r or 32];executions=end-chosen
     elif h==len(arms):
      z=atom_values(x);tm=clock()
      q=call('full',quad,z,y)
      end=clock();assert q>0
      stats.append(dict(**row,feature=(tm-start)*1e-9,network=0.,sort=0.,summary=0.,dispatch_ns=0,execution_ns=end-tm,kernel_ns=end-tm,total_ns=end-start,calls=26250))
      continue
     else:
      ctx,parts=static(x,y,net,key,cls);out=buffer(32)
      selection=clock();r=act(ctx,controls[h],out,32,False);end=clock()
      assert 0<=r<=32
      ops=out[0][:r or 32]
      # Time the very same paid stream as an imposed action list without tree inference.
      fixed=list(ctx);fixed[4]=out[2]
      dest=buffer(32);t0=clock();r0=act(fixed,(0,UNIT,EMPTY,0),dest,32);executions=clock()-t0
      assert r0==r and np.array_equal(out[0],dest[0])
     wanted=int(ref['rank'][i,h])
     assert r==(wanted if wanted<=32 else 0)
     assert np.array_equal(ref['ids'][i,h,:len(ops)],ops)
     stats.append(dict(**row,feature=parts[0],network=parts[1],sort=parts[2],summary=parts[3],dispatch_ns=end-selection-executions,execution_ns=executions,kernel_ns=end-selection,total_ns=end-start,calls=r or 32))
   progress('benchmark-'+label,pos+1,len(ids),t,'bench.py')
 table('timing',stats);accounting(controls)
if __name__=='__main__':
 with job('single-thread-timing'):bench()
