"""Real K32 accounting in isolation. Fresh arm processes, paired warm cases and shared-cache replay."""
from solve import *
def measure(cases,tag,models):
 results=[]
 for idx,c in enumerate(cases):
  a,m=access(c);start=time.perf_counter_ns();key=ties(a);mem=memory(m)
  elapsed=time.perf_counter_ns()-start;z=load(path('pred/main',c));val=load(path('scores/main',c))
  for i in range(1 if tag in ARMS else 10):
   x,y=a['x'][i],a['y'][i]
   order=[tag]if tag in ARMS else rng(572+i+idx*10,'bench').permutation(list(ARMS))
   shared=tag=='share'
   def setup():
    ctx=static(m,mem,key,x,y,15)
    return ctx,ctx['costs']
   if shared:
    tt=time.perf_counter_ns();ctx,b=setup();shared_time=time.perf_counter_ns()-tt
   for arm in order:
    real=arm if arm in 'BH'else arm+'0'
    j=z['arms'].tolist().index(real);model=models[('E'if arm=='R'else arm)+'0']if arm not in 'BH'else None
    method=ARMS.index(arm)
    if not shared:
     t=time.perf_counter_ns()
     zz,cost=deploy(x,y,m,key,mem,arm,model,32)
     total=time.perf_counter_ns()-t
    else:
     t=time.perf_counter_ns()
     q,p=solver(arm,ctx,model);s=time.perf_counter_ns()
     zz=trace(1,1,32);act(ctx,method,q,p,zz,0,0)
     end=time.perf_counter_ns();cost=b+[s-t,end-s]
     total=end-t+shared_time/5
    assert np.array_equal(zz['ids'][0,0],z['ids'][i,j,:32])
    r=int(zz['rank'][0,0]);assert r==(z['rank'][i,j]if z['rank'][i,j]<=32 else 0)
    results.append(dict(tag='cold'if tag in ARMS else tag,env=c,arm=arm,i=i,init_ns=elapsed,first_hit=r,
      good=int(r>0 and val['table'][i,j,2]==128),paid=r or 32,subexpr=4340,rows=4340*24,
      feature=cost[0],neural=cost[1],prepare=cost[2],proposal=cost[3],utility=cost[4],execute=cost[5],
      shared=shared_time if shared else 0,total_ns=total))
 return results
def block_cpu(cases,models):
 out=[]
 for j,c in enumerate(cases):
  a,m=access(c);key=ties(a);mem=memory(m);ref=load(path('pred/main',c))
  for arm in rng(9813+j,'cpu').permutation(list(ARMS)):
   model=models[('E'if arm=='R'else arm)+'0']if arm not in 'BH'else None
   slot=ref['arms'].tolist().index(arm if arm in 'BH'else arm+'0')
   t=time.perf_counter();cpu=time.process_time()
   checks=[deploy(x,y,m,key,mem,arm,model,32)[0]['ids'][0,0]for x,y in zip(a['x'][:10],a['y'][:10])]
   out.append(dict(env=c,arm=arm,n=10,cpu=time.process_time()-cpu,wall=time.perf_counter()-t))
   assert np.array_equal(checks,ref['ids'][:10,slot,:32])
 return out
def test():
 codecheck('submission')
 cases=names('main')[:4];result=[]
 t=time.monotonic()
 for i,m in enumerate(ARMS):
  t0=time.perf_counter()
  p=subprocess.run([sys.executable,'-B','-X','utf8','timing.py',m],capture_output=True,text=True)
  if p.returncode:print(p.stderr);raise RuntimeError('child')
  row=json.loads(p.stdout)[0];row['with_launch_s']=time.perf_counter()-t0
  result.append(row);progress('cold-timing',i+1,5,t,'timing.py')
 models=locked(1)
 for tag in ['warm','share']:result+=measure(cases,tag,models)
 accounting=block_cpu(cases,models)
 table('timing',result);table('cpu',accounting)
 stats=[]
 for a in ARMS:
  cold=next(v for v in result if v['arm']==a and v['tag']=='cold')
  hot=[v for v in result if v['arm']==a and v['tag']=='warm']
  shared=[v for v in result if v['arm']==a and v['tag']=='share']
  assert len(hot)==40 and len(shared)==40
  seconds=sum(v['cpu']for v in accounting if v['arm']==a)
  won=sum(v['good']for v in hot)
  means={k+'_ms':np.mean([v[k]for v in hot])/1e6 for k in ('feature','neural','prepare','proposal','utility','execute')}
  w=[v['total_ns']/1e6 for v in hot]
  stats.append(dict(arm=a,cold_ms=cold['total_ns']/1e6,with_launch_s=cold['with_launch_s'],mean_ms=np.mean(w),median_ms=np.median(w),
   shared_ms=np.mean([v['total_ns']for v in shared])/1e6,cpu=seconds,solved=won,per_cpu=won/seconds,**means))
 table('runtime',stats)
if __name__=='__main__':
 if len(sys.argv)>1:print(raw(measure(names('main')[:1],sys.argv[1],locked(1))).decode())
 else:
  with job('single-timing'):test()
