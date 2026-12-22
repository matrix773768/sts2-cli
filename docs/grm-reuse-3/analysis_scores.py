"""Post-seal analysis. Public prefixes only to form candidate pairs. All labels computed offline."""
from base import *
from settings import PAIRS, panel
from lineage3 import evalfn
MODES=('R','I','I0','M','M0')
def truth(p,y,hold=True):
 f=y['formula'];bg=p['bg'];ii=p['which'];w=p['new']
 n=len(f)
 assert np.all(np.diff(ii,axis=-1)!=0)and np.all(np.take_along_axis(bg,ii,axis=-1)!=w)
 if hold:
  assert (np.bincount(f[:,0])[3:]==n//4).all()
  assert all(h<3 for h in load(path('lineage','universe'))['formula'][:,0])
 corners=[]
 for mask in range(4):
  a=bg.copy()
  for j in range(2):
   if mask&(1<<j):np.put_along_axis(a,ii[...,j:j+1],w[...,j:j+1],2)
  corners.append(evalfn(f,a))
 a,b,c,d=corners
 real=np.stack([a,b,c,d,b-a,c-a,d-c-b+a],2)
 assert np.array_equal(real,y['truth'])
 for key in 'RIM':
  x=p[key+'x'];par=p[key+'parent'];col=p[key+'col']
  assert np.array_equal(evalfn(f,x),p[key+'y'])
  i,j=np.where(par>=0);k=par[i,j];v=col[i,j]
  assert (k<j).all()and ((col<0)==(par<0)).all()
  assert ((x[i,j]!=x[i,k]).sum(1)==1).all() and (x[i,j,v]!=x[i,k,v]).all()
  if key=='R':assert not len(i)
  if key=='I':assert len(i)==n*96
 return real
def compare(p,m,r,f):
 # Independently remap visible rows and reproduce the observed comparison candidates.
 x0=p[r+'x'][:,:m];y0=p[r+'y'][:,:m].astype('i4');n=len(f);a=np.arange(n)[:,None]
 order=rng('independent-row',m,r).random((n,m)).argsort(1)
 x=x0[a,order];y=y0[a,order]
 ran=rng('independent-links',m,r);i=ran.integers(m,size=(n,PAIRS))
 j=(i+ran.integers(1,max(2,m),size=i.shape))%m
 ac=x[a,i].copy();bc=x[a,j].copy()
 choose=ran.random(ac.shape)*(ac!=bc)
 h=choose.argmax(-1)
 ar=np.arange(PAIRS)
 old=ac[a,ar,h].copy();new=bc[a,ar,h].copy();ac[a,ar,h]=new;bc[a,ar,h]=old
 sa=evalfn(f,ac);sb=evalfn(f,bc)
 err=.5*(abs(y[a,j]-sa)+abs(y[a,i]-sb))
 mag=.5*(abs(sa-y[a,i])+abs(sb-y[a,j]))
 valid=old!=new
 assert (m!=1 or not valid.any())
 return valid,err,mag,np.stack([i,j,h],2)
def compare_score(tag,model,mask,raw,cmp):
 valid,err,mag,links=cmp
 n,s=valid.shape
 good=mask&valid.any(1)
 if not good.any():return dict(**tag,model=model,n=0)
 z=raw[...,4]-.1*raw[...,:2].sum(-1)
 win=np.argmax(np.where(valid[None],z,-np.inf),axis=2);rand=np.argmax(valid,axis=1)
 def measure(a,b):
  return [a.mean(),b.mean(),(b>0).mean(),((b>0)&(a<=b)).mean(),((a==0)&(b==0)).mean()]
 out=dict(**tag,model=model,n=int(good.sum()))
 for m,indices in [('chosen',win[:,good]),('random',rand[good])]:
  ix=np.nonzero(good)[0]
  av=measure(err[ix,indices],mag[ix,indices])
  out.update({m+'_'+k:v for k,v in zip(['error','size','active','useful','uninformative'],av)})
 return out
def run():
 sealed=codecheck('submission');gate=codecheck('analysis-gate')
 p=load(path('generic-public','analysis'));v=load(path('generic-private','analysis'))
 assert gate['private']==fh(path('generic-private','analysis'))
 f=v['formula'];t=truth(p,v);family=f[:,0]
 train=load(path('lineage','universe'));ns=len(train['models'])
 d=np.load(path('analysis-audit','overlap'),allow_pickle=False)
 common=d['mask'].any((0,2));fresh=~common&~d['degenerate']
 g={'all':np.ones(len(f),bool),'seen':family<3,**{str(i):family==i for i in range(5)}}
 g.update({'3_unseen':(family==3)&~common,'3_clean':(family==3)&fresh,'4_clean':(family==4)&fresh})
 delta=t[:,:,4:6].astype('f8');cross=t[:,:,6].astype('f8')
 labels=np.eye(3)[np.sign(delta).astype(int)+1]
 freq=train['freq']/train['freq'].sum(1,keepdims=True)
 freq_score=((labels[None]-freq[:,None,None,None,:])**2).sum(-1)
 yabs=abs(delta);scale=np.array([yabs[family==k].mean()for k in range(5)])[family]
 scale0=np.array([abs(cross[family==k]).mean()for k in range(5)])[family]
 assert (scale>0).all() and (scale0>0).all()
 # Does one of the two independent interventions cross the condition threshold?
 col=f[:,4];threshold=f[:,8];ctl=p['bg'][np.arange(len(f))[:,None],np.arange(8),col[:,None]]
 flip=(p['which']==col[:,None,None])&(family[:,None,None]==2)&((ctl[:,:,None]>=threshold[:,None,None])!=(p['new']>=threshold[:,None,None]))
 cancel=(t[:,:,3]==t[:,:,0])&(yabs.sum(2)>0)
 listed=v['active'][np.arange(len(f))[:,None,None],p['which']].astype(bool)
 assert not ((delta!=0)&~listed).any()
 conditions={'zero':delta==0,'nonzero':delta!=0,'inactive_context':(delta==0)&listed,'not_listed':~listed,
  'threshold_flip':flip,'cancelled':np.repeat(cancel[:,:,None],2,axis=2)}
 rows=[];strata=[];comparisons=[];seeded=[];proof=[]
 tm=time.monotonic()
 for i,m in enumerate(PREFIX):
  candidates={r:compare(p,m,r,f)for r in 'RIM'}
  for mode in MODES:
   u=path('outputs/analysis',panel(m,mode))
   assert fh(u)==sealed['qa'][u.stem]
   z=load(u);assert np.array_equal(z['models'],train['models'])
   assert np.allclose(z['prob'].sum(-1),1.,atol=1.e-6,rtol=0)
   pred=z['delta'];prob=z['prob'].astype('f8')
   bs=((prob-labels[None])**2).sum(-1)
   diff=abs(pred-delta[None])
   magerr=abs(z['amp']-yabs[None])
   inter=abs(z['joint']-cross[None])
   assoc=abs(z['joint_p']-(cross[None]!=0))**2
   base=2.*(delta!=0)
   active=((z['active']-v['active'][None])**2).mean(2)
   key=dict(prefix=m,mode=mode)
   for k,name in enumerate(z['models']):
    seeded.append(dict(**key,model=name,brier=bs[k].mean(),constant=base.mean(),frequency=freq_score[k].mean(),single=diff[k].mean(),
      amplitude=magerr[k].mean(),interaction=inter[k].mean(),seconds=z['seconds'][k]))
   for h,arm in enumerate('FG'):
    sj=slice(h,None,2)
    for tag,mask in g.items():
     if not mask.any():continue
     count=int(mask.sum())
     def avg(a):return a[sj,mask].mean()
     def subgroup(a,b):return a[sj,mask][:,b[mask]].mean()if b[mask].any()else ''
     rows.append(dict(**key,group=tag,arm=arm,n=count,brier=avg(bs),zero=base[mask].mean(),frequency=avg(freq_score),
      nonzero=subgroup(bs,delta!=0),zero_only=subgroup(bs,delta==0),nonzero_fraction=(delta[mask]!=0).mean(),
      direction_acc=avg(prob.argmax(-1)==labels.argmax(-1)[None]),delta_mae=avg(diff),
      delta_norm=avg(diff/scale[None,:,None,None]),amplitude_mae=avg(magerr),
      amplitude_norm=avg(magerr/scale[None,:,None,None]),joint_mae=avg(inter),joint_norm=avg(inter/scale0[None,:,None]),
      joint_nonzero=subgroup(inter,cross!=0),joint_zero=subgroup(inter,cross==0),joint_event=avg(assoc),syntax_brier=avg(active)))
    for group,flag in conditions.items():
     if not flag.any():continue
     strata.append(dict(**key,arm=arm,subset=group,n=int(flag.sum()),brier=bs[sj][:,flag].mean(),zero=base[flag].mean(),
       frequency=freq_score[sj][:,flag].mean(),delta_mae=diff[sj][:,flag].mean(),amp_mae=magerr[sj][:,flag].mean()))
    comparisons.append(compare_score(key,arm,g['all'],z['cmp'][sj],candidates[mode[0]]))
   if m==24 and mode=='R':
    save_np('analysis24.npz',models=z['models'],family=family,clean=fresh,unseen=~common,brier=bs.mean((2,3)),constant=base.mean((1,2)),frequency=freq_score.mean((2,3)),active=active,delta=diff.mean((2,3)),amp=magerr.mean((2,3)),joint=inter.mean(2))
   proof.append(dict(**key,n=len(f),score=sha(bs.tobytes()),pairs=candidates[mode[0]][0].sum(),gpu_seconds=z['seconds'].sum()))
  progress('scores-analysis',i+1,9,tm)
 for name,items in [('analysis',rows),('strata',strata),('record-pairs',comparisons),('analysis-seeds',seeded),('analysis-proof',proof)]:table(name,items)
 print(now(),len(rows),len(proof))
if __name__=='__main__':
 with job('analysis-score'):run()
