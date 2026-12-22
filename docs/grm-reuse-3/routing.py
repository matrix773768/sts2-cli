"""Solver inputs are public examples, support memory, frozen weights and soft evidence. No formula parameters."""
from base import *
parent()
import search as engine
import syntax as grammar
def backend(j):
 k='E'+str(j);p=path('native',k)
 assert fh(p)==js(X/'baseline.json')['trees'][k]
 return get_np(p)['tree96'],96
def access(tag,c):
 issued=codecheck('issued-'+tag)['world'][c]
 for k in ['model','public']:assert issued[k]==fh(path(k,c))
 x=load(path('public',c));assert set(x)=={'x','y','id','nonce'}and x['x'].shape[1:]==(8,24)
 return x,load(path('model',c))
A,B,OP=grammar.atoms.T
BASE,C,TOP=grammar.trip.T
U=np.where(OP==4,B,A);V=np.where(OP==4,A,B)
LU,LV=U[BASE],V[BASE]
LABEL=np.array([0.,2.4,2.4,1.45,0.])
MASK=(1<<LU)|(1<<LV)|(1<<C)
def edges(m):
 raw=np.array([(int(s),t,k)for s in np.flatnonzero(m['plausible'])for k,seq in enumerate(grammar.possible(int(s)))for t in seq],dtype='i4')
 assert len(raw)==int(m['edges'])and len(raw)
 ix=np.lexsort((raw[:,0],raw[:,2],raw[:,1]))
 s,t,k=raw[ix].T.copy()
 starts=np.r_[0,1+np.flatnonzero(np.diff(t))].astype('i4')
 target=t[starts];base=m['confidence'][s]+LABEL[k]
 # Layout of the retained node. Rebound names are never copied as target observations.
 common=MASK[s]&MASK[t]
 preserved=[((common>>c[s])&1).astype('f4') for c in (LU,LV,C)]
 atom_ok=(BASE[s]==BASE[t]).astype('f4')
 return dict(src=s,dst=t,kind=k,base=base,first=starts,eligible=target,tie=np.arange(len(t),dtype='i4'),
             keep=preserved,atom=atom_ok,dups=np.diff(np.r_[starts,len(t)]))
def features(a,b):
 # Center across the permutation orbit within one task. No target environment statistics.
 r=np.tanh((a-a.mean())*.56)
 p=np.tanh((b-b.sum((0,1),keepdims=True)/56.)*.56)
 same=(p[:,:,0]+p[:,:,0].T)*.5
 pair=same[U,V]+.40*np.where(OP>=3,p[U,V,1]-p[V,U,1],0.)
 binary=.70*(r[U]+r[V])+.74*pair
 joined=(p[LU,C,2]+p[LV,C,2])*.5
 triple=binary[BASE]+.70*r[C]+.53*joined
 return r,pair,joined,np.tanh(binary/1.55),np.tanh(triple/1.72)
def choose(idx,ft,scale):
 r,pair,joined,bi,tri=ft
 s,t,k=idx['src'],idx['dst'],idx['kind']
 first=idx['first'];q=idx['eligible'];ks=idx['keep']
 # Compatibility of preserved roles, bottom link, and directed child->third relationship.
 keep=ks[0]*r[LU[s]]+ks[1]*r[LV[s]]+ks[2]*r[C[s]]
 val=.47*keep+.70*idx['atom']*pair[BASE[s]]+.40*(k!=1)*joined[s]+.32*tri[s]
 add=np.tanh(val*.53)
 score=idx['base']+scale*.84*add
 hi=np.maximum.reduceat(score,first)
 hit=np.minimum.reduceat(np.where(score==np.repeat(hi,idx['dups']),idx['tie'],np.int32(len(s))),first)
 assert (hit<len(s)).all()
 own=np.full(4200,-1,'i4');kind=np.zeros(4200,'i4');delta=np.zeros(4200)
 own[q]=s[hit];kind[q]=k[hit];delta[q]=add[hit]
 return own,kind,delta
def propose(ctx,idx,a,b,key,scale):
 t=time.perf_counter_ns();ft=features(a,b);own,edit,ed=choose(idx,ft,scale)
 t1=time.perf_counter_ns()
 original=ctx['net'];mem=ctx['mem']
 updated=original|dict(owner=own,operation=edit)
 raw=np.where(own>=0,.62*original['confidence'][own.clip(0)]+LABEL[edit],-1.e9)
 # Only proposal routes 1 and 2 change. Parent rank scores of the free route remain untouched.
 u,v=ctx['u'],ctx['v'];q=ctx['q'].copy();s=ctx['s'].copy();n=ctx['n'].copy()
 q[1:3]=-1;s[1:3]=-1.e12;n[1:3]=0
 left=np.stack([u,u+mem['copy']+scale*ft[4],u+raw+scale*(ft[4]+.34*ed)])
 tail=v+scale*ft[3];right=np.stack([v,tail,tail])
 t2=time.perf_counter_ns()
 assert engine.call('propose',6,len(key[0]),key[0],grammar.joins(),left,right,q,s,n)==0
 t3=time.perf_counter_ns()
 return ctx|dict(net=updated,q=q,s=s,n=n),[t1-t,t2-t1,t3-t2]
def run_one(ctx,model,z,i,j):
 now0=time.perf_counter_ns()
 q,p=engine.solver('E',ctx,model)
 t=time.perf_counter_ns()
 v=engine.act(ctx,4,q,p,z,i,j)
 end=time.perf_counter_ns()
 assert 0<=v<=z['ids'].shape[-1]
 return q,p,[t-now0,end-t]
def evaluate(tag,c,inputs,k=128,rev=False,zero=False):
 p,m=access(tag,c)
 t=time.perf_counter_ns();key=engine.ties(p);mem=engine.memory(m);routes=edges(m)
 nh=len(m['plausible']);assert nh==4200
 assert all(len(a)==len(p['id'])and b.shape==(len(a),8,8,3)for _,_,a,b,h in inputs if a is not None)
 w={j:backend(j)for j in set(v[1]for v in inputs)}
 setup=time.perf_counter_ns()-t
 n=len(p['id']);l=len(inputs)
 z=engine.trace(n,l,k)
 z.update(id=p['id'],arms=np.array([v[0]for v in inputs]),owner=np.zeros((n,l,4200),'i2'),
   kind=np.zeros((n,l,4200),'i1'),short=np.zeros((n,l,3,80),'i4'),ordered=np.zeros((n,l,3,80),'i4'),
   bids=np.zeros((n,l,3,80)),length=np.zeros((n,l,3),'i4'),timing=np.zeros((n,l,5),'i8'),
   costs=np.zeros((n,4),'i8'),setup=np.array(setup),edgecount=np.array(len(routes['src'])))
 for i in (reversed(range(n))if rev else range(n)):
  ctx=engine.static(m,mem,key,p['x'][i],p['y'][i],7);z['costs'][i]=ctx['costs']
  for j,(_,h,a,b,scale)in enumerate(inputs):
   if a is None:cur=ctx
   else:
    cur,dt=propose(ctx,routes,a[i],b[i],key,scale)
    z['timing'][i,j,:3]=dt
    assert np.array_equal(cur['q'][0],ctx['q'][0])
    if not scale or zero:
     for s in ('q','s','n'):assert np.array_equal(ctx[s],cur[s]),s
     for s in ('owner','operation'):assert np.array_equal(m[s],cur['net'][s])
   z['owner'][i,j]=cur['net']['owner'];z['kind'][i,j]=cur['net']['operation']
   z['short'][i,j]=cur['q'][:3];z['length'][i,j]=cur['n'][:3]
   q,prob,times=run_one(cur,w[h],z,i,j)
   z['ordered'][i,j]=q;z['bids'][i,j]=prob;z['timing'][i,j,3:]=times
 z['wall']=np.array((time.perf_counter_ns()-t)/1.e9)
 return z
def same(a,b):
 assert a.keys()==b.keys()
 for k in a:
  if k not in ('timing','setup','costs','wall'):assert np.array_equal(a[k],b[k]),k
def parent_test():
 import solve,reference,teach
 c=names('pilot')[0];p,m=access('pilot',c);t=load(path('support',c))
 v,_=teach.local_fit(t['lx'],t['ly'],int(t['local']))
 r=teach.records(t['mx'],t['my'],True)[0];v.update(teach.prior(r));v.update({'big_'+k:z for k,z in r.items()})
 assert m.keys()==v.keys()and all(np.array_equal(m[k],v[k])for k in m)
 n=len(p['id']);g=rng('pilot','arbitrary')
 data=[('E',0,None,None,0),('zero',0,g.normal(size=(n,8)),g.normal(size=(n,8,8,3)),0)]
 z=evaluate('pilot',c,data,zero=True)
 orig=solve.run(p['x'],p['y'],m,engine.ties(p),{'E0':backend(0)},128)
 for k in ['ids','rank','route','slot','dups']:
  assert np.array_equal(z[k][:,0],orig[k][:,2])and np.array_equal(z[k][:,0],z[k][:,1])
 assert np.array_equal(z['short'][:,0],orig['short'][:,:3])
 for i in range(n):
  reference.audit_row(p['x'][i],p['y'][i],z['ids'][i,0],z['rank'][i,0],128)
 auth=dict(at=now(),c=c,n=n,checked=int(np.where(z['rank'][:,0]>0,z['rank'][:,0],128).sum()),
    changes=0,teacher='exact',backend='parent E0',edges=int(z['edgecount']),seconds=z['wall'].item())
 put('parent-test.json',auth);print(auth)
if __name__=='__main__':
 with job('E-controls'):parent_test()
