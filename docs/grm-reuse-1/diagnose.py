"""After all scores: descriptive opportunity decomposition, interventions and provenance only."""
from syntax import *
def sumby(bank,keys,**numbers):
 for k,v in numbers.items():bank[keys][k]+=int(np.sum(v,dtype=np.int64))
def finish(bank,fields):
 return [dict(**dict(zip(fields.split(),key)),**val)for key,val in bank.items()]
def hit(a,k):
 return (a[...,0]>0)&(a[...,0]<=k)&(a[...,2]==1)
def diagnosis():
 assert js('second.json')['estimator']==fh('unblind.json')
 out=defaultdict(Counter);links=defaultdict(Counter);st=defaultdict(Counter);budget=defaultdict(Counter)
 for panel,tag in [('strong','standard'),('weak','weak')]:
  for c in names('test'):
   z=load(file('submission/'+panel,c))
   v=load(file('proof/'+panel,c))
   p=v['proof'];y=p[:,0,3];cap=v['ceilings'];r=cap[:,:3];good=cap[:,3:]>0
   h=[MAINS.index('A'+str(j))for j in range(5)]
   m=[i+1 for i in h];u=p[:,h];g=p[:,m]
   for k in K:
    picked=hit(u,k);maskok=hit(g,k);exists=(u[:,:,0]>0)&(u[:,:,0]<=k)
    ok=(good&(r>0)&(r<=k)).any(1)
    late=(good&(r>k)).any(1)
    bad=((~good)&(r>0)&(r<=k)).any(1)
    assert not np.any(picked&~ok[:,None])
    move=z['lane'][:,h,:k];shadow=z['shadow'][:,h,:k]
    assert (shadow[:,:,0]==move[:,:,0]).all()
    change=(shadow>=0)&(move!=shadow)
    intervene=(move!=z['lane'][:,m,:k]).any(2)
    assert np.array_equal(change.any(2),intervene)
    for layer in ('all',2,1,0):
     select=(y==layer)if layer!='all'else np.ones_like(y,bool)
     hit32=picked[select];false=exists[select]&~hit32
     fail=~exists[select]
     alt=ok[select,None];wait=late[select,None]
     sumby(out,(tag,k,layer),pairs=hit32.size,won=hit32,alternate=hit32&(u[select,:,4]==0),
           cross=hit32&(u[select,:,5]!=y[select,None]),false_match=false,false_with_option=false&alt,
           no_match_but_option=fail&alt,no_match_later=fail&~alt&wait,
           no_match_other=fail&~alt&~wait,other_has_false=fail&~alt&~wait&bad[select,None],
           ceiling=5*alt.sum(),opportunities=shadow[select,:,1:]>=0,changes=change[select],changed_paths=intervene[select],
           more=hit32&~maskok[select],less=maskok[select]&~hit32,
           tried2=move[select]==2,tried1=move[select]==1,tried0=move[select]==0)
   for name,g0 in [('N',z['lane'][:,0,0]),('A',z['lane'][:,h,0].ravel()),('S',z['lane'][:,np.array(h)-1,0].ravel())]:
    for value in (0,1,2):
     match=np.repeat(g0==value,len(h)if name=='N'else 1)
     actual=np.repeat(y,5)[match];choice=z['lane'][:,h,0].ravel()[match]
     sumby(st,(tag,name,value),n=match,true2=actual==2,true1=actual==1,true0=actual==0,first2=choice==2,first1=choice==1,first0=choice==0)
 for c in names('deep'):
  z=load(file('submission/strong',c));p=load(file('proof/strong',c))['proof']
  truth=load(file('private',c));net=load(file('models/strong',c))
  y=truth['kind'];src=truth['source'];bank=net['real'];has=np.isin(src,bank)
  for k in K:
   win=hit(p,k)
   for l in ('all',1,0):
    g=(y==l)if l!='all'else np.ones_like(y,bool)
    gain=g&win[:,1]&~win[:,0];loss=g&win[:,0]&~win[:,1];ok=g&win[:,1]
    selected=(p[:,1,5]==1)
    called=z['ids'][:,1,:k]
    sumby(links,(k,l),n=g,src_in_bank=g&has,solved=ok,used=ok&selected,same_source=ok&(p[:,1,1]//250==src),
          different_form=ok&(p[:,1,4]==0),gain=gain,gain_direct=gain&selected,gain_gold=gain&(p[:,1,4]==1),
          loss=loss,loss_source=loss&has,loss_all_promoted=loss&np.isin(called//250,bank).all(1),
          paid=called[g]>=0,promoted=np.isin(called[g]//250,bank))
 for tag in ('standard','weak','B'):
  t=get_np(X/(tag+'.npz'))['data'];arms=MULTI if tag=='B'else MAINS
  for k in K:
   for m in (MULTI if tag=='B'else (*BASE,'S','A','M')):
    ix=[i for i,arm in enumerate(arms)if arm==m or arm[:-1]==m]
    data=t[:,:,ix];a=data[...,0];ok=(a>0)&(a<=k);w=ok&(data[...,1]==1)
    for layer in (('all',1,0)if tag=='B'else ('all',2,1,0)):
     filter0=(data[...,2]==layer)if layer!='all'else np.ones_like(ok,bool)
     ms=a[filter0&ok];rs=a[filter0&w];tot=np.where(ok,a,k)[filter0]
     budget[tag,k,m,layer]=dict(submitted=len(ms),correct=len(rs),spent=tot.sum(),per_100=100*len(rs)/tot.sum(),
      median_first=np.median(ms)if len(ms)else '',median_correct=np.median(rs)if len(rs)else '',
      p90_correct=np.quantile(rs,.9)if len(rs)else '',hit_limit=(tot==k).sum())
 splits=[]
 for m in ['A','S']:
  for j,s in enumerate(SEEDS):
   model=file('schedulers',m+str(j));b=load(model);a=b['forest72'][72:].reshape(-1,5)[:,0].astype(int)
   splits.append(dict(arm=m,seed=s,sampled=block(model)['n'],positive=block(model)['positive'],cpu_wall_s=block(model)['seconds'],
    blanked=b['dropped'][0],**{'f'+str(i):int((a==i).sum())for i in range(56)}))
 for q in out.values():assert q['pairs']==sum(q[t]for t in ('won','false_match','no_match_but_option','no_match_later','no_match_other'))
 for name,z,keys in [('opportunity',out,'panel k layer'),('transfer',links,'k layer'),('initial',st,'panel conditioning value'),('cost',budget,'panel k arm layer')]:
  table(name,finish(z,keys))
 table('splits',splits)
if __name__=='__main__':
 with job('descriptive'):diagnosis()
