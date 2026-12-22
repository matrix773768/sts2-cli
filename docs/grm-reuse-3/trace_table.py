"""Join paired trajectory diagnostics only after scoring, including admitted but unused solutions."""
from base import *
def summary(tag):
 if tag=='main':codecheck('submission')
 rows=[];items=names(tag)[1:]if tag=='pilot'else names(tag)
 for c in items:
  q=load(path('trace/'+tag,c));rows.append(q)
  assert np.array_equal(q['labels'],rows[0]['labels'])
 h=rows[0]['labels'];data={k:np.concatenate([v[k]for v in rows])for k in rows[0]if k!='labels'}
 s=len(h)//4;n=len(data['id'])
 def view(key):return data[key].reshape(n,s,4,*data[key].shape[2:])
 def sum0(x):return int(x.sum())
 groups={g:np.isin(data['layer'],[LAYERS.index(k)for k in g])for g in ['IMVU','MV',*LAYERS]}
 sampled=data['audit'][:,0]>0
 signals=[];probes=[];traffic=[];flow=[];gains=[];split=[]
 for label,subset in groups.items():
  for part in ['all','initial','absent'] if label in ('MV','I')else ['all']:
   bank=view('in_original')[:,0,0]>0
   keep=subset if part=='all'else subset&(bank if part=='initial'else ~bank)
   for i,arm in enumerate(ARMS):
    def val(k):return view(k)[keep,:,i]
    size=int(keep.sum()*s)
    if not size:continue
    key=dict(tag=tag,layer=label,source=part,arm=arm,n=size)
    npaths,r0,rank,oldrank,newrank=val('pathinfo').transpose(2,0,1)
    possible=r0>0
    reachable=possible.sum()
    def mean(t):return float(t[possible].mean())if reachable else ''
    t0=val('valid')>0;confirmed=val('admitted')>0;paid=val('touched')>0
    h0=view('admitted')[keep,:,0]>0
    exact=val('table')[:,:,3]>0
    signals.append(dict(**key,questions=int(keep.sum()),owner_changes=sum0(val('owner_changed')),changed_questions=sum0(val('owner_changed')>0),
      compared_source_edges=sum0(val('inspected')),changed_set=sum0(val('short_changed')),replacements=sum0(val('new_pairs')),
      changed_on_list=sum0(val('touched_owner')),mean_unique=val('ranked_pairs').mean(),source_available=reachable,avg_source_count=mean(npaths),
      old_rank=mean(r0),new_rank=mean(rank),old_rank_after=mean(oldrank),new_rank_before=mean(newrank),
      moved_up=sum0(rank<r0),moved_down=sum0(rank>r0),old_first=sum0(r0==1),new_first=sum0(rank==1),
      owner_changed_target=sum0(val('rederived')),admitted=sum0(confirmed),acquired=sum0(confirmed&~h0),displaced=sum0(~confirmed&h0),
      touched=sum0(paid),untested=sum0(confirmed&~paid),false_stop=sum0(val('early_miss')),different=sum0(val('other')),
      successes=sum0(t0),exact=sum0(t0&exact),edit_success=sum0(t0&(val('used_route')==2)),no_match=size-sum0(val('selected'))))
    if part!='all':continue
    check=keep&sampled
    here=view('any_found')[check,:,i]>0
    old=view('any_found')[check,:,0]>0
    missed=~(view('valid')[check,:,i]>0)
    alias=view('early_miss')[check,:,i]>0
    probes.append(dict(tag=tag,layer=label,arm=arm,n=here.size,distinct=check.sum(),generated=sum0(view('admitted')[check,:,i]),
     any_valid=sum0(here),gain=sum0(here&~old),loss=sum0(old&~here),correct=sum0(~missed),unused=sum0(here&missed),unused_no_hit=sum0(here&missed&~alias),
     unused_wrong_stop=sum0(here&alias),p_after=sum0(~missed)/sum0(here)if here.any()else ''))
    for j,k in enumerate(K):
     r=val('table')[:,:,0];calls=val('lane')[:,:,j,:]
     assert (calls.sum(-1)==np.minimum(k,np.where(r==0,128,r))).all()
     traffic.append(dict(tag=tag,layer=label,arm=arm,k=k,n=size,paid=calls.sum(),free=calls[:,:,0].sum(),original=calls[:,:,1].sum(),edited=calls[:,:,2].sum(),
        omit_free=sum0(calls[:,:,0]==0),omit_original=sum0(calls[:,:,1]==0),omit_edited=sum0(calls[:,:,2]==0)))
  for i,arm in enumerate('EDF'):
   ws=view('valid')[subset]>0
   prev=ws[:,:,i];new=ws[:,:,3]
   old=view('admitted')[subset,:,i]>0;cur=view('admitted')[subset,:,3]>0
   for condition,b in [('gain',new&~prev),('loss',prev&~new)]:
    loser=i if condition=='gain'else 3
    gains.append(dict(tag=tag,layer=label,comparison='G-'+arm,effect=condition,n=b.sum(),
      admitted_added=sum0(b&~old&cur),admitted_lost=sum0(b&old&~cur),both=sum0(b&cur&old),neither=sum0(b&~cur&~old),
      changed_origin=sum0(b&(view('pathinfo')[subset,:,3,2]!=view('pathinfo')[subset,:,i,2])),
      loser_false_match=sum0(b&(view('early_miss')[subset,:,loser]>0))))
   mask=subset&sampled
   valid=view('valid')[mask]>0;ok=view('any_found')[mask]>0
   for condition,b in [('gain',valid[:,:,3]&~valid[:,:,i]),('loss',~valid[:,:,3]&valid[:,:,i])]:
    other=i if condition=='gain'else 3
    split.append(dict(tag=tag,layer=label,comparison='G-'+arm,effect=condition,n=b.sum(),
     no_alternative=sum0(b&~ok[:,:,other]),unused_solution=sum0(b&ok[:,:,other]),
     stopped_wrong=sum0(b&ok[:,:,other]&(view('early_miss')[mask,:,other]>0))))
 for name,rows in [('retrieval',signals),('availability',probes),('routes',traffic),('path-shifts',gains),('admission-shifts',split)]:table(name+'-'+tag,rows)
 if tag!='pilot':
  r=next(v for v in signals if v['layer']=='MV'and v['source']=='all'and v['arm']=='G')
  print('coverage',r)
 print(tag,now(),sum(data['audit'][:,0]))
if __name__=='__main__':
 with job('diagnostics-'+sys.argv[1]):summary(sys.argv[1])
