from analysis import *
from run import modes,panel
from summarize import summarize
def pair_report():
 rows=[];seeds=[];slices=[];loo=[];ordinary=[];recovery=[];detail=[]
 for a in ARMS:
  for name in ['new','old']:
   z=arr(a,0,name);base=group(z);tags=[];legal=[]
   for i,s in enumerate(STAGES):
    w=arr(a,i,name);h=group(w);valid=(w['status']==0).reshape(7,-1,4).all(2)
    tags.append(h);legal.append(valid)
    for part,j in [('all',slice(None))]+([('first32',slice(32)),('rest',slice(32,None))]if name=='old'else []):
     b,o=base[:,j],h[:,j];meta=dict(arm=a,panel=name,subset=part,stage=s)
     info=primary(b,o)if part=='all'and i==1 else transition(b,o)
     rmask=np.arange(2048)[j]
     which=(4*rmask[:,None]+np.arange(4)).ravel()
     u=stats({k:w[k][:,which]for k in ('status','hit','paid')})
     rows.append(dict(**meta,**info,**u,lost_legal=(b&~o&valid[:,j]).sum(),loss_invalid=(b&~o&~valid[:,j]).sum()))
     for k,seed in enumerate(SEEDS):seeds.append(dict(**meta,seed=seed,**transition(b[k],o[k])))
     for c in range(8):
      ix=rmask%8==c;g=[8,18,6,8][c%4]
      slices.append(dict(**meta,cell=c,category=CATS[c%4],goal=g,reduce=RED[c//4],**transition(b[:,ix],o[:,ix]),lost_legal=(b[:,ix]&~o[:,ix]&valid[:,j][:,ix]).sum()))
    for goal in [6,8,18]:
     for red in range(2):
      ix=np.arange(2048);keep=(np.array([8,18,6,8])[ix%4]!=goal)|(ix%8//4!=red)
      loo.append(dict(arm=a,panel=name,stage=s,excluded=str(goal)+'_'+RED[red],**transition(base[:,keep],h[:,keep])))
   after=np.stack(tags[2:]);mask=base&~tags[1]
   for part,j in [('all',slice(None))]+([('first32',slice(32)),('rest',slice(32,None))]if name=='old'else []):
    for k in range(-1,7):
     def cut(x):return x[:,j]if k<0 else x[k:k+1,j]
     lost=cut(mask)
     recovery.append(dict(arm=a,panel=name,subset=part,seed='all'if k<0 else SEEDS[k],lost=lost.sum(),legal=(lost&cut(legal[1])).sum(),ever=(lost&cut(after.any(0))).sum(),transient=(lost&cut(after.any(0))&~cut(tags[-1])).sum(),**{'correct_'+str(i):(lost&cut(tags[i])).sum()for i in range(2,6)}))
   for k in range(7):
    for pat,n in Counter(zip(*(v[k]for v in tags))).items():detail.append(dict(arm=a,panel=name,seed=SEEDS[k],pattern=''.join(str(int(t))for t in pat),count=n))
  dev=frozen('dev');f=arr(a,0,'dev');w=arr(a,1,'dev')
  for g,r in [(-1,-1)]+sorted({(q[0],q[1])for q,v,y in dev}):
   idx=np.array([(q[0],q[1])==(g,r)or g==-1 for q,_,_ in dev])
   ordinary.append(dict(arm=a,goal=g,reduction=r,**transition(f['hit'][:,idx],w['hit'][:,idx]),L2legal=(f['status'][:,idx]==0).mean(),L3legal=(w['status'][:,idx]==0).mean()))
 for k,t in zip(('transitions','by-seed','strata','leave-one','ordinary','recovery','histories'),(rows,seeds,slices,loo,ordinary,recovery,detail)):table(k,t)
def cross_report():
 panels=frozen('grid');truth=np.array([r[2]for r in panels]).reshape(512,5,3,2)
 words=np.array(js(D/'ops.json')+['none']);summ=[];move=[];pre=[];sens=[];pairedci=[];seedstats=[]
 for a in ARMS:
  scores={}
  for i,s in enumerate(STAGES):
   prev=None
   for m in [k for k in modes(i)if k in ('grid','pre','rev','submit')]:
    z=arr(a,i,m)
    def cube(k):return z[k].reshape(7,512,5,3,2)
    h=cube('hit');ok=cube('status')==0;v=cube('answer');ops=z['ops'].reshape(7,512,5,3,2,128)
    if m=='grid':prev=h
    scores[i,m]=joint(h)
    for j,g in enumerate(GS):
     n=0 if m=='grid'else len(prefix(g,m=='rev'))+int(m=='submit')
     twin=m=='rev'and g==7
     diff=truth[:,j,0,0]!=truth[:,j,1,0]
     meta=dict(arm=a,stage=s,mode=m,goal=g,duplicate=twin)
     for t in range(2):
      z0=h[:,:,j,:,t];both=z0[:,:,:2].all(2);three=z0.all(2)
      changed=(v[:,:,j,0,t]!=v[:,:,j,1,t])&ok[:,:,j,:2,t].all(2)
      assert np.array_equal(three,z0.all(2))
      summ.append(dict(**meta,t=t,n=both.size,both=both.sum(),rate=both.mean(),triple=three.sum(),maxright=z0[:,:,0].mean(),minright=z0[:,:,1].mean(),sumright=z0[:,:,2].mean(),unequal=diff.sum()*7,both_unequal=both[:,diff].mean(),change=changed.mean(),change_unequal=changed[:,diff].mean(),correct_change=(both&changed).sum(),correct_change_rate=both[:,diff].mean(),change_precision=(both&changed).sum()/max(1,changed.sum()),**nudge(prev[:,:,j,:2,t].all(2),both)))
      for r,red in enumerate(RED):
       ix=ops[:,:,j,r,t,n];assert ix.min()>=0
       p=words[ix];target=h[:,:,j,r,t];b=prev[:,:,j,r,t]
       pre.append(dict(**meta,t=t,reduction=red,correct=target.sum(),total=target.size,legal=ok[:,:,j,r,t].sum(),**nudge(b,target),paid=cube('paid')[:,:,j,r,t].mean(),free=n,choose_requested=(p==red).sum(),then_correct=((p==red)&target).sum(),immediate_return=(p=='return').sum()))
       for k in np.unique(p):
        active=p==k
        move.append(dict(**meta,t=t,reduction=red,action=k,n=active.sum(),correct=(active&target).sum(),ontrack=int(k==red)))
     for r,red in enumerate(RED):
      x=v[:,:,j,r];q=cube('status')[:,:,j,r];tr=ops[:,:,j,r]
      sens.append(dict(**meta,reduction=red,total=3584,answer_changed=((x[...,0]!=x[...,1])&(q==0).all(-1)).sum(),status_changed=(q[...,0]!=q[...,1]).sum(),trajectory_changed=(tr[:,:,0]!=tr[:,:,1]).any(2).sum(),**nudge(h[:,:,j,r,0],h[:,:,j,r,1])))
  for t in range(2):
   for j,g in [(-1,'all')]+list(enumerate(GS)):
    def get(i,m):
     z=scores[i,m][...,t].astype(float)
     return z.mean(2)if j<0 else z[:,:,j]
    for m in ['grid','pre','rev','submit']:
     b=get(0,m);c=get(1,m);drop=b-c;main=get(0,'grid')-get(1,'grid')
     for seed,k in [('all',slice(None))]+list(zip(SEEDS,range(7))):
      seedstats.append(dict(arm=a,seed=seed,mode=m,goal=g,t=t,L2=b[k].mean(),L3=c[k].mean(),drop=drop[k].mean(),difference=(main-drop)[k].mean()))
     for what,val in [('L2',b),('L3',c),('drop',drop),('difference',main-drop)]:
      pairedci.append((dict(arm=a,mode=m,goal=g,t=t,measure=what),val.mean(0)))
 for k,vs in zip(('grid','free-action','prefix','threshold','grid-seeds','grid-ci'),(summ,move,pre,sens,seedstats,grid_ci(pairedci))):table(k,vs)
def kit():
 if not (D/'crossed.csv').exists():summarize(D,ARMS)
 for k in ['paired','crossed']:put('tables/kit-'+k+'.csv',(D/(k+'.csv')).read_bytes())
if __name__=='__main__':
 check()
 with job('effects-'+sys.argv[1]):dict(pairs=pair_report,grid=cross_report,kit=kit)[sys.argv[1]]()
