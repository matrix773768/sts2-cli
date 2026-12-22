"""Engineering controls, no tuning on pilot accuracy."""
from solve import *
import reference as ref
from teach import update
from aux import follow
from concurrent.futures import ProcessPoolExecutor
def parent():
 # Run sealed code from its own directory, on our new conditions only.
 code="""
from rank import *
import sys
root=Path(sys.argv[1]);c=sys.argv[2]
p=get_np(root/'public'/(c+'.npz'));s=get_np(root/'support'/(c+'.npz'));k=int(s['local'])
model,_=local_fit(s['lx'],s['ly'],k);nested_fit(s['mx'],s['my'],model,k)
ours=get_np(root/'model'/(c+'.npz'))
for a in ('lib','w0','w1','w2','b0','b1','b2','real','vote','big_vote','contexts'):
 assert np.array_equal(model[a],ours[a]),a
key=deep_ties(p);z=get_np(root/'trial'/(c+'.npz'))
for i in range(4):
 data=deep_static(p['x'][i],p['y'][i],model)[0]
 for j,name in enumerate(['one','true']):
  v=deep_rank(*data[3:],model,name,key,full=True)
  assert np.array_equal(z['short'][i,j*3,:26],v[:130:5]//5)
  stop=z['rank'][i,j]or 128
  assert np.array_equal(z['ids'][i,j,:stop],v[:stop])
print('parent MLP, memory, B/H order for 8 prefixes')
"""
 out=subprocess.run([sys.executable,'-B','-X','utf8','-c',code,str(D),names('pilot')[2]],cwd=P,capture_output=True,text=True)
 if out.returncode:print(out.stderr);raise RuntimeError('parent')
 return out.stdout.strip()
def fragment_tests():
 # Exhaustive on first five columns, independently enumerate legal changes.
 ids=[j for j,(a,b,v)in enumerate(ref.T)if max(*ref.A[a][:2],b)<5]
 n=0
 for i in ids:
  a,z,k=ref.T[i];x,y,u=ref.A[a];l,r=(y,x)if u==4 else (x,y)
  gold=set()
  for j in ids:
   b,w,h=ref.T[j];g,f,v=ref.A[b]
   if a==b and z==w and k!=h:gold.add((j,1))
   if (x,y,z,k)==(g,f,w,h)and u!=v:gold.add((j,2))
   if {g,f,w}<={x,y,z}or k!=h or min(u,3)!=min(v,3):continue
   tuples=[(f,g)]if v==4 else [(g,f)]
   if v<3:tuples.append((f,g))
   swaps=min((l!=p)+(r!=q)+(w!=z)for p,q in tuples)
   gold.add((j,3 if swaps==1 else 4))
  actual={(j,k)for j,k in edits(i)if j in small_set(ids)}
  assert actual==gold
  n+=len(gold)
 return n
def small_set(ids):
 if not hasattr(small_set,'z'):small_set.z=set(ids)
 return small_set.z
def exercise():
 a=names('pilot')[2];p,net=access(a);tree=weights('pilot',dict(D=12,E=12),1);key=ties(p);mem=memory(net)
 # Narrow domain: 3750 pairs and 18750 formulas.
 pairs=np.flatnonzero([max(*uc[i],*used[j])<5 for i,j in joins()])
 assert len(pairs)==3750
 order=key[0][np.isin(key[0],pairs)]
 inv=key[0].argsort()
 x,y=p['x'][0],p['y'][0];ctx=static(net,mem,key,x,y,15,order)
 v=ref.matrix(x,(pairs[:,None]*5+np.arange(5)).ravel())
 assert all(np.array_equal(vector(x,5,int(k)),v[j])for j,k in enumerate((pairs[:,None]*5+np.arange(5)).ravel()))
 for lane in range(4):
  left,right=joins()[pairs].T
  score=[ctx['u'][left]+2.3*mem['left'][left]+(ctx['v'][right]+1.25*mem['leaf'][right]),
    ctx['u'][left]+mem['copy'][left]+ctx['v'][right],ctx['u'][left]+mem['rewrite'][left]+ctx['v'][right],
    ctx['u'][left]+2.3*mem['left'][left]+14.*mem['confirmed'][left]+(ctx['v'][right]+1.25*mem['leaf'][right])][lane]
  rank=np.lexsort((inv[pairs],-score));top=pairs[rank[score[rank]>-1e6]][:[26,48,80,26][lane]]
  assert np.array_equal(top,ctx['q'][lane,:ctx['n'][lane]])
 # D's features must be independent of the rewrite lane.
 d=describe(ctx,2)[0];fake=dict(ctx);fake['s']=ctx['s'].copy();fake['s'][2]=1e3
 assert np.array_equal(d,describe(fake,2)[0])
 q,prob=priority(ctx,describe(ctx,3),tree['E0'])
 for method in range(5):
  for k in [1,4,5,6,8,32,128]:
   buf=trace(1,1,k)
   j=act(ctx,method,ctx['q']if method<2 else q,prob,buf,0,0)
   ref.audit_row(x,y,buf['ids'][0,0],j,k)
 # Repeat proposal across all 3 routes, with empty special lanes separately.
 ctx=static(net,mem,key,x,y,7);ctx['y']=np.full(24,-123,'i4')
 orig=ctx['q'];a0=np.tile(orig[:1],(3,1));pp0=np.ones((3,80))
 for spans in ([26,26,26,0],[26,0,0,0]):
  ctx['n']=np.array(spans,'i4')
  for method in (2,3,4):
   b=trace(1,1,128)
   assert act(ctx,method,a0,pp0,b,0,0)==0
   assert len(set(b['ids'][0,0]))==128
   if spans[1]:assert b['dups'].sum()>0
 # Guaranteed observational alias on public zeros, early stop and hidden disagreement.
 ctx=static(net,mem,key,np.zeros((8,24),'i4'),np.zeros(24,'i4'))
 z=trace(1,1,128)
 assert act(ctx,0,ctx['q'],EMPTY,z,0,0)==1
 assert (z['ids'][0,0,1:]==-1).all()
 cand=z['ids'][0,0,0]
 assert any(not np.array_equal(vector(x,5,cand),vector(x,5,j))for j in range(10))
 state,_=update({},[x],[y]);state,diff=update(state,[x],[y+1])
 assert diff==[0]and len(state['quarantine'])==1 and len(state['claim'])==1
 # Private poison never enters the callable. Reversing questions preserves all outcomes.
 pub={k:p[k][:3]for k in ('x','y','id')};pub['nonce']=p['nonce']
 z=run(pub['x'],pub['y'],net,key,tree,128)
 pub.update(id=np.arange(3),layer=np.full(3,9),gold=None,vy=np.zeros((3,128)))
 cold=run(pub['x'],pub['y'],net,ties(pub),tree,128,True)
 equivalent(z,cold)
 # Only an already requested outcome can enter active selection.
 mat=np.zeros((32,32),'i4');initial=np.ones(32,bool);order=np.arange(32)
 for h in (0,1):
  indices=[]
  def ask(i,arm,j):
   assert j not in indices and j==len(indices)
   indices.append(j);return 1
  out,_,_=follow(0,h,ask,order,initial,mat,h)
  assert out[0]==(0,32)and out[1:]==[(-1,0)]*12
 return dict(rewrite=fragment_tests(),trees=len(v),route_prefixes=35,conflict=True,alias=True,empty=True,dups=True,ties=True,late=True,poison=True,reverse=True)
def profile(n):
 c=names('pilot')[2];a,model=access(c);key=ties(a);mem=memory(model);weights0=weights('pilot',dict(D=12,E=12),1)
 start=time.monotonic();rows=[]
 for i in range(n):
  x,y=a['x'][i%64],a['y'][i%64]
  ctx=static(model,mem,key,x,y);z=trace(1,5,128)
  t=time.perf_counter_ns()
  for j,arm in enumerate(ARMS):
   q,p=solver(arm,ctx,weights0.get(arm+'0',weights0['E0']))
   act(ctx,j,q,p,z,0,j)
  end=time.perf_counter_ns()
  for j in range(5):ref.audit_row(x,y,z['ids'][0,j],z['rank'][0,j],128)
  rows.append([*ctx['costs'],end-t,time.perf_counter_ns()-end])
 return time.monotonic()-start,rows
def main():
 codecheck('roster')
 t=time.monotonic();proof=exercise()
 print(proof,flush=True)
 baseline=parent()
 stats=dict(at=now(),controls=proof,parent=baseline)
 for label in ('active','stream'):
  c=names('pilot')[2]+'-a'if label=='active'else names('pilot')[3]
  a=load(path('pred/'+label,c));v=load(path('private',c))
  selected=a['ids'][:,0];ok=0;ct=0
  if label=='active':
   for i,w in enumerate(selected):
    estimates=ref.full(v['vx'][i],w)
    idx=a['out'][i,:,:,0]
    ct+=idx.size;ok+=int(((estimates==v['vy'][i]).all(1)[idx]&(idx>=0)).sum())
  else:
   for i,w in enumerate(a['rank']):
    for j,k in enumerate(w):
     ct+=1;ok+=int(k>0 and np.array_equal(ref.evaluate(v['vx'][i],'L',a['ids'][i,j,k-1]),v['vy'][i]))
  stats[label]=dict(scored=ct,answers=fh(path('pred/'+label,c)))
 c=names('pilot')[2];p=load(pp(c));z=load(path('trial',c));v=load(path('private',c))
 for i,w in enumerate(z['rank']):
  for j,r in enumerate(w):
   id0=ref.audit_row(p['x'][i],p['y'][i],z['ids'][i,j],r,128)
   if r:np.array_equal(ref.evaluate(v['vx'][i],'L',id0),v['vy'][i])
 stats.update(audited=int(z['rank'].size),cold=fh(path('trial',c)),check=time.monotonic()-t)
 progress('trial',1,3,t)
 with ProcessPoolExecutor(max_workers=3)as pool:
  cold=list(pool.map(profile,[2]*3))
  progress('trial',2,3,t)
  tick=time.perf_counter()
  warm=list(pool.map(profile,[24]*3))
  stats.update(parallel_s=time.perf_counter()-tick,parallel_n=72,cold_ms=[q[1][0] for q in cold])
 elapsed,solo=profile(32)
 stats.update(single_s=elapsed,single_n=32,mean_ns=np.mean(solo,axis=0),parallel_ns=np.mean([r for q in warm for r in q[1]],axis=0),
  storage=sum(f.stat().st_size for f in D.rglob('*')if f.is_file()),health=safety())
 stats['mean_ns']=stats['mean_ns'].tolist();stats['parallel_ns']=stats['parallel_ns'].tolist()
 put('pilot.json',stats);progress('trial',3,3,t)
 print(stats)
if __name__=='__main__':
 with job('engineering'):main()
