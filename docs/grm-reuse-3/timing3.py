"""Fixed first two test environments, first eight cases, first seed. Only replay sealed choices."""
from routing import *
def measure(tag):
 from answer import entries
 cfg=codecheck('submission');t=time.perf_counter()
 cases=names('main')[:2];w=backend(0);rows=[]
 for c in cases:
  p,m=access('main',c)
  f=path('pred/main',c);assert cfg['main'][c]==fh(f)
  z=load(f);items=entries('main',c)[:4]
  key=engine.ties(p);mem=engine.memory(m)
  begin=time.perf_counter_ns();index=edges(m)if tag!='E'else None
  setup=time.perf_counter_ns()-begin
  def do(i,j):
   q,jj,a,b,g=items[j]
   assert q==z['arms'][j]and jj==0
   tic=time.perf_counter_ns()
   base=engine.static(m,mem,key,p['x'][i],p['y'][i],7 if j==0 else 1)
   ctx,extra=(base,[0,0,0])if j==0 else propose(base,index,a[i],b[i],key,g)
   pred=engine.trace(1,1,32)
   order,vals,times=run_one(ctx,w,pred,0,0)
   dt=time.perf_counter_ns()-tic
   assert np.array_equal(z['ids'][i,j,:32],pred['ids'][0,0])and np.array_equal(z['owner'][i,j],ctx['net']['owner'])
   assert np.array_equal(z['short'][i,j],ctx['q'][:3])and np.array_equal(z['ordered'][i,j],order)
   assert np.array_equal(vals,z['bids'][i,j])
   v=base['costs']
   return dict(arm=q[0],env=c,i=i,total_ms=dt/1e6,features_ms=v[0]/1e6,local_ms=v[1]/1e6,prepare_ms=v[2]/1e6,
     shortlist_ms=(v[3]+extra[2])/1e6,source_ms=(extra[0]+extra[1])/1e6,rank_ms=times[0]/1e6,
     dispatch_ms=times[1]/1e6,paid=int(pred['rank'][0,0])or 32,index_ms=setup/1e6)
  if tag in ARMS:
   d=do(0,ARMS.index(tag));d['load_and_first_s']=time.perf_counter()-t
   return [d]
  do(0,3)
  for i in range(8):
   for j in rng('alternate',i).permutation(4):rows.append(do(i,j))
 return rows
def run():
 results=[]
 for arm in ARMS:
  t=time.perf_counter();child=subprocess.run([sys.executable,'-B','-X','utf8',X/'timing3.py',arm],capture_output=True,check=True)
  elapsed=time.perf_counter()-t;d=json.loads(child.stdout)[0]
  results.append(dict(tag='cold',total_launch_s=elapsed,**d))
 results.extend(dict(tag='warm',**d) for d in measure('all'))
 table('latency',results)
 for arm in ARMS:print(arm,np.mean([v['total_ms']for v in results if v['arm']==arm and v['tag']=='warm']))
if __name__=='__main__':
 if len(sys.argv)>1:print(raw(measure(sys.argv[1])).decode())
 else:
  with job('cpu-latency'):run()
