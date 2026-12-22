"""Descriptive only. Join sources, budgets and losses after scoring. No solver calls."""
from common import *
from stats import hits
def sums(target,key,**items):
 for k,v in items.items():target[key][k]+=int(np.sum(v,dtype='i8'))
def rows(d,fields):return [dict(**dict(zip(fields.split(),k)),**v)for k,v in d.items()]
def main():
 codecheck('submission')
 groups=defaultdict(Counter);usage=defaultdict(Counter);flow=defaultdict(Counter);patterns=defaultdict(Counter);proposals=[];tick=time.monotonic()
 for j,c in enumerate(names('main')):
  z=load(path('pred/main',c));v=load(path('scores/main',c));m=load(path('model',c));fresh=load(path('knowledge',c))['mask']
  layer,kind,src,gold=[v[k]for k in ['layer','sub','origin','gold']]
  arms=z['arms'].tolist();ix={k:([arms.index(k)]*7 if k in 'BH'else [arms.index(k+str(j)) for j in range(7)]) for k in ARMS}
  score=v['table'];l,r,t=ix['E'],ix['D'],ix['R']
  y=(score[:,:,2]==128)&(score[:,:,0]>0)&(score[:,:,0]<=32)
  w=y[:,l];d=y[:,r];rr=y[:,t]
  ranks=z['rank'][:,l];picked=z['route'][np.arange(256)[:,None],l,np.maximum(0,ranks-1)]
  selected=score[:,l,1];q=selected//250
  owner=m['owner'][q];op=m['operation'][q]
  correct=(selected==gold[:,None]);origin=(owner==src[:,None])&(owner>=0)
  use=(picked==2)&w
  seen=fresh[:,0]>0;yes=fresh[:,1]>0;known=fresh[:,2]>0
  shared=np.stack([(z['short'][:,k,:]==(gold//5)[:,None]).any(1)for k in range(4)],1)
  for group,b in [('all',np.ones(256,bool)),('MV',(layer==1)|(layer==2))]+[(k,layer==i)for i,k in enumerate(LAYERS)]+[(k,kind==i)for i,k in enumerate(['I_base','M_top','M_base','V_one','V_multi','U_base'])if i in (1,2,3,4)]:
   n=int(b.sum())
   for cls,sel in [('all',b),('stored',b&seen),('missing',b&~seen)]:
    if group=='U'and cls!='all':continue
    sums(groups,(group,cls),n=sel.sum()*7,questions=sel.sum(),B=y[sel,0].sum()*7,H=y[sel,1].sum()*7,
     R=rr[sel],D=d[sel],E=w[sel],ED_gain=w[sel]&~d[sel],ED_loss=~w[sel]&d[sel],change_success=use[sel],
     gain_using_edit=use[sel]&~d[sel],gain_using_declared_source=use[sel]&~d[sel]&origin[sel],
     source_exact=origin[sel]&use[sel]&correct[sel],same_target=correct[sel]&use[sel],other_source=~origin[sel]&use[sel],
     has_original=yes[sel],base_known=known[sel],plausible=fresh[sel,9],editable=fresh[sel,8],
     in_B=shared[sel,0],in_copy=shared[sel,1],in_edit=shared[sel,2],in_H=shared[sel,3],
     in_any=shared[sel,:3].any(1),edit_only=shared[sel,2]&~shared[sel,:2].any(1))
   if group in list(LAYERS):
    for ref in 'BHD':
     win=y[:,ix[ref]]
     loss=b[:,None]&win&~w
     prior=score[:,ix[ref],1]
     ids=z['ids'][:,l,:32]
     absent=~(ids==prior[:,:,None]).any(2)
     sums(flow,(group,ref),n=n*7,gain=b[:,None]&~win&w,loss=loss,
       early_false=loss&(ranks>0)&(ranks<=32),same_answer_never_checked=loss&absent,
       eventually_solved=loss&(score[:,l,2]==128),no_free=loss&~(z['route'][:,l,:32]==0).any(2),
       no_copy=loss&~(z['route'][:,l,:32]==1).any(2),no_edit=loss&~(z['route'][:,l,:32]==2).any(2))
   for arm in 'RDE':
    seq=z['route'][:,ix[arm]][b];top=seq[:,:,0]
    for k in K:
     path0=seq[:,:,:k];flag=path0>=0
     sums(usage,(group,arm,k),pairs=top.size,paid=flag,free=path0==0,copy=path0==1,edit=path0==2,
       omit_free=~(path0==0).any(2),omit_copy=~(path0==1).any(2),omit_edit=~(path0==2).any(2),
       first_free=top==0,first_copy=top==1,first_edit=top==2)
  for name,col in [('U_shared',fresh[:,6]),('U_known_leaf',known.astype(int)),('U_exact',yes.astype(int)),('U_ambiguous',fresh[:,9]),('V_other_shorter',(fresh[:,4]<fresh[:,3]).astype(int))]:
   for value in range(3 if name=='U_shared'else 2):
    b=(layer==LAYERS.index(name[0]))&(col==value)
    sums(patterns,(name,value),questions=b.sum(),n=b.sum()*7,E=w[b],D=d[b],B=y[b,0].sum()*7,H=y[b,1].sum()*7)
  for typ in range(1,5):
   actual=use&(op==typ)
   sums(patterns,('edit_used',typ),questions=actual.any(1),n=actual,gain=actual&~d,matched_origin=actual&origin,matched_both=actual&origin&correct)
  # Number of evaluations of independent subexpressions and ranking costs before verification.
  n=len(gold)
  raw=sum(len(np.unique(z['short'][i,:3][z['short'][i,:3]>=0]))for i in range(n))
  proposals.append(dict(env=c,questions=n,leaf_values=140*n*24,triple_values=4200*n*24,
   original_legal=int((m['plausible']>0).sum())*50,edited_legal=int((m['owner']>=0).sum())*50,edges=m['edges'].item(),
   invited=n*154,raw_unique=raw,proposal_duplicates=n*154-raw,scan_pairs=4*n*210000,wall=z['wall'].item(),setup=z['setup'].item(),
   features=z['cost'][:,0].sum()/1e9,network=z['cost'][:,1].sum()/1e9,prep=z['cost'][:,2].sum()/1e9,selection=z['cost'][:,3].sum()/1e9,
   descriptors=z['cost'][:,4].sum()/1e9,utility=z['timing'][:,:,0].sum()/1e9,dispatch=z['timing'][:,:,1].sum()/1e9,
   **{a+'_skips':z['dups'][:,ix[a]].sum() for a in 'RDE'}))
  if j%12==0 or j==95:progress('detail',j+1,96,tick,'details.py')
 for name,d,f in [('subsets',groups,'stratum class'),('route',usage,'stratum arm k'),('displacement',flow,'stratum reference'),('relations',patterns,'feature value')]:
  table(name,rows(d,f))
 table('proposals',proposals)
if __name__=='__main__':
 with job('post-hoc'):main()
