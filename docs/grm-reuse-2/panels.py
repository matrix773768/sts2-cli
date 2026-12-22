"""Exploratory panels reported separately. No feedback to upper models or the primary estimator."""
from common import *
import stats
def matched(panel,c,closed):
 f=path('scores/'+panel,c);z=path('pred/'+panel,c)
 assert block(f)['input']==closed[panel][c]==fh(z)
 return load(f),load(z)
def active(closed):
 worlds=names('active');records=[];results=[];pairs=[];costs=[];draw=stats.sample(len(worlds))
 for c in worlds:
  a,z=matched('active',c,closed)
  ii,hh,gg=np.indices(z['out'][...,0].shape);choice=z['out'][...,0];alive=z['out'][...,1]
  available=(a['exact']==128).any(1);ever=a['form'].any(1)
  wins=(choice>=0)&(a['exact'][ii,choice]==128)
  errors=np.zeros_like(alive);gold_loss=0
  public=load(path('public',c));matrix=z['matrix']
  for i in range(len(available)):
   possible=a['exact'][i]==128;gold=a['form'][i]>0
   for h in range(2):
    live=(matrix[i,:,:4]==public['y'][i]).all(1)
    for g in range(13):
     assert live.sum()==alive[i,h,g]
     errors[i,h,g]=int(np.any(possible&~live))
     gold_loss+=int(np.any(gold&~live))
     if g<12:live&=matrix[i,:,4+z['choice'][i,h,g]]==z['revealed'][i,h,g]
  assert gold_loss==0
  records.append(dict(win=wins,layer=a['layer'],possible=available,exact=ever,alive=alive,false_removal=errors))
  costs.append(dict(env=c,n=len(ever),proposals=32*len(ever),computed_rows=32*36*len(ever),labels_each=16*len(ever),
    shared_initial=4*len(ever),reveal_each=12*len(ever),ranking_s=z['timing'][:,0].sum(),matrix_s=z['timing'][:,1].sum(),
    random_s=z['timing'][:,2].sum(),disagreement_s=z['timing'][:,3].sum()))
 w={k:np.stack([a[k]for a in records])for k in records[0]}
 for h,name in enumerate(['random','disagreement']):
  for g in [0,1,2,4,8,12]:
   for tag in ['IMVU',*LAYERS]:
    mask=np.isin(w['layer'],[LAYERS.index(i)for i in tag])
    success=w['win'][:,:,h,g][mask];remaining=w['alive'][:,:,h,g][mask]
    results.append(dict(method=name,added=g,total=4+g,stratum=tag,n=success.size,wins=success.sum(),rate=success.mean(),
     ambiguous=(remaining>1).sum(),empty=(remaining==0).sum(),mean_alive=remaining.mean(),wrong=(~success&(remaining>0)).sum(),
     gold_missing=(~w['exact'][mask]).sum(),no_valid=(~w['possible'][mask]).sum(),lost_valid=w['false_removal'][:,:,h,g][mask].sum(),lost_gold=0))
    if h:
     p=stats.pair(w['win'][:,:,1,g,None],w['win'][:,:,0,g,None],mask,draw)
     pairs.append(dict(added=g,stratum=tag,**p))
 save_np(X/'active.npz',env=np.array(worlds),**w)
 table('active',results);table('active-cost',costs);table('active-effects',pairs)
def stream(closed):
 worlds=names('stream');draw=stats.sample(len(worlds))
 book=[];reports=[];split=[];cost=[];details=[]
 for c in worlds:
  a,z=matched('stream',c,closed)
  v=load(path('private',c));src=set(v['source0'])|set(v['future'])
  base=path('model',c);orig=load(base);bank=set(orig['real']);prev=bank
  proof=[[],[]];clock=0.;truth=a['origin'];new_wrong=0
  for stage in range(13):
   current=orig
   if stage:
    f=path('transition/'+str(stage),c);current=load(f)
    clock+=block(f)['seconds'];assert not block(f)['issues']
   after=set(current['real']);target=a['gold'][stage*32:stage*32+32]//250
   new_wrong+=len(after-prev-src)
   for h,lib in enumerate((bank,after)):
    proof[h].extend(np.isin(truth[stage*32:stage*32+32],list(lib)))
   book.append(dict(env=c,stage=stage,base=len(bank),learned=len(after),new=len(after-prev),dropped=len(prev-after),
    old_hits=len(after&set(v['source0'])),latent_hits=len(after&set(v['future'])),wrong=len(after-src),cumulative_wrong=new_wrong,
    n_added=16*stage,enumerated=16*stage*105000,observations=16*stage*56,seconds=clock,ambiguous=int((current['big_vote']<0).sum())))
   prev=after
  rank=a['table'][:,:,0];calls=np.where((rank>0)&(rank<=32),rank,32)
  for step in range(13):
   sl=slice(None,(step+1)*32)
   cost.append(dict(env=c,stage=step,teaching_offered=step*16,processed_C0=0,processed_C1=step*16,
    query_count=sl.stop,calls32_C0=calls[sl,0].sum(),calls32_C1=calls[sl,1].sum(),
    full128_time0=z['timing'][sl,0].sum(),full128_time1=z['timing'][sl,1].sum()))
  details.append(dict(table=a['table'][:,:,[0,2,3,4]],layer=a['layer'],late=a['late'],seen=np.stack(proof,axis=1)))
 w={k:np.stack([d[k]for d in details])for k in details[0]}
 save_np(X/'stream.npz',env=np.array(worlds),**w)
 for k in K:
  won=stats.hits(w['table'],k)
  for j in [*range(13),'later']:
   sl=slice(32,None)if j=='later'else slice(j*32,j*32+32)
   for group in ['IMVU','MV',*LAYERS]:
    mask=np.isin(w['layer'][:,sl],[LAYERS.index(i)for i in group])
    for late in (['all',0,1] if group not in ['IMVU','U']else ['all']):
     g=mask if late=='all'else mask&(w['late'][:,sl]==late)
     values=stats.pair(won[:,sl,1,None],won[:,sl,0,None],g,draw)
     reports.append(dict(k=k,stage=j,layer=group,latent=late,**values))
    if k==32:
     seen=w['seen'][:,sl]
     for name,flag in [('known',seen[:,:,0]),('promoted',~seen[:,:,0]&seen[:,:,1]),('missing',~seen[:,:,1])]:
      g=flag&mask;left=won[:,sl,1][g];right=won[:,sl,0][g]
      split.append(dict(stage=j,layer=group,source=name,n=left.size,C0=right.sum(),C1=left.sum(),gain=(left&~right).sum(),loss=(~left&right).sum()))
 for key,rows in [('stream-library',book),('stream',reports),('stream-support',split),('stream-cost',cost)]:table(key,rows)
if __name__=='__main__':
 with job('panels'):
  v=codecheck('submission');active(v);stream(v)
  print(now(),'panels read')
