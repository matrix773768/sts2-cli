"""Frozen summaries. Do not load the evaluation code or its manifests into any training process."""
from base5 import *
from machine import number,MISSING,INF,END,DIR,K,OP,OPS,GROUP,Batch,unpack
from fractions import Fraction
from split5 import TRANSFER
CAT=['number','ACT','RESPOND','mixed']
SHORT=['steps3','steps8'];CONTROLS=['disabled','noact','noresp','nonum','random','fixed','slots','irrelevant','shuffle','twin','conflict']
def pred(arm,key):
 f=OUT/'test'/arm/(key+'.npz')
 assert fh(f)==read(f.with_suffix('.meta'))['sha']
 with np.load(f)as z:return dict(z)
def labels(rows):return np.array([number(z[2])for z in rows])
def loadtest(k):
 p=T/(k+'.gz');assert fh(p)==read('split.json')[k]['file'];return read(p)
def ok(z,y):return (abs(z['answer']-y)<1.e-9)&(z['status']==0)
def share(mask,scope):return float(mask[scope].mean())if scope.any()else None
def stats(z,y):
 good=ok(z,y);cost=z['cost'];v=z['answer'];fail=z['status'];f=fail==0
 direct=f&(cost[:,:,5]==2);ref=f&(cost[:,:,5]==1)
 target=np.broadcast_to(y,good.shape)
 eligible=f&(target!=INF)&(v!=INF)
 first=z['first']==y
 return dict(correct=int(good.sum()),total=good.size,accuracy=good.mean(),stop=f.mean(),calls=cost[:,:,0].mean(),unique=cost[:,:,7].mean(),miss=cost[:,:,8].sum(),calc=cost[:,:,1].mean(),visits=cost[:,:,2].mean(),think=cost[:,:,3].mean(),steps=cost[:,:,4].mean(),first=first.mean(),firstwrong_conf=share(z['prob'],~first),first_to_right=int((~first&good).sum()),first_to_wrong=int((first&~good).sum()),direct=direct.mean(),direct_acc=share(good,direct),ref=ref.mean(),ref_acc=share(good,ref),overrun=int((fail==1).sum()),invalid=int(((fail!=0)&(fail!=1)&(fail!=9)).sum()),timeout=int((fail==9).sum()),mae_valid=share(abs(v-target),eligible),numeric_n=int(eligible.sum()))
def paired(z,y):
 g=ok(z,y).reshape(7,-1,4)
 return np.stack([g[:,:,:2].all(-1),g[:,:,2:].all(-1),g.all(-1)],-1)
def critical(z,slots):
 bits=np.unpackbits(z['used'],axis=-1).reshape(7,2048,4,5,8)
 indices=np.repeat(np.asarray(slots),2,1)[None,:,:,None,None]
 touched=np.take_along_axis(bits,indices,axis=4)[...,0]
 has=np.zeros((7,2048,4),bool)
 for i,k in enumerate(([0],[1],[2],[0,1,2])):has[:,i::4]=touched[:,i::4,:,:][:,:,:,k].all(-1)
 return has
def pstats(m,ix):
 return {label:float(x[:,ix].mean())for label,x in m.items()}
def cold_start(rows,z):
 # analyze frequency shortcut via training median and most common per coarse visible relation
 fixed=Counter()
 for k in range(6):
  for q,w,y in read(OUT/f'curriculum/train{k}.gz'):fixed[y]+=1
 guess=fixed.most_common(1)[0][0]
 return dict(constant=guess,rate=float(np.mean([t[2]==guess for t in rows])),same_input_change_upper=0)
def mainpanel():
 rows=loadtest('primary');y=labels(rows);keys=read(T/'keys.gz')
 tbl=[];by=[];seeds=[];groups=[];cmp=[];inter=[];forci={};problems=[];failed=[]
 for arm in ARMS:
  basic=arm.startswith('N')
  root='main/b'+('0'if basic else '64')
  base=pred(arm,root);orig=ok(base,y);bpair=paired(base,y);basecost=base['cost'][:,:,0]
  counts=[]
  menu=[(f'K{k}','main/b'+str(k),k,128)for k in ([0]if basic else BUD)]
  if not basic:
   menu+=[('S'+str(k),'main/s'+str(k),64,k)for k in [3,8]]+[(k,'ablate/'+k,64,128)for k in CONTROLS]
  for name,f,b,s in menu:
   z=pred(arm,f);m=ok(z,y);pair=paired(z,y);same=(z['answer']==base['answer'])&(z['status']==base['status'])
   assert np.all(z['cost'][:,:,0]<=b)and np.all(z['cost'][:,:,4]<=s)
   if name in ('K0','disabled'):assert not pair[:,:,0].any()
   if name=='twin':
    ind=np.arange(len(y))^1
    assert np.array_equal(z['answer'],base['answer'][:,ind])and np.array_equal(z['status'],base['status'][:,ind])
   main=pair[:,:,2]
   val=dict(arm=arm,panel=name,budget=b,limit=s,**stats(z,y),good4=main.sum(),den4=main.size,all4=main.mean(),both_change=pair[:,:,0].mean(),both_stable=pair[:,:,1].mean(),fix=int((m&~orig).sum()),breaks=int((orig&~m).sum()),pair_fix=int((main&~bpair[:,:,2]).sum()),pair_break=int((~main&bpair[:,:,2]).sum()),different=(~same).mean())
   if name.startswith('K'):
    hit=critical(z,keys)
    per=dict(all4=main,both_change=pair[:,:,0],both_stable=pair[:,:,1],row=m.reshape(7,-1,4).mean(-1),fetched_change=hit[:,:,:2].all(-1),right_and_fetched=main&hit[:,:,:2].all(-1),fetched_stable=hit[:,:,2:].all(-1),changed=(z['answer'][:,0::4]!=z['answer'][:,1::4])&(z['status'][:,0::4]==0)&(z['status'][:,1::4]==0),stable=(z['answer'][:,2::4]==z['answer'][:,3::4])&(z['status'][:,2::4]==0)&(z['status'][:,3::4]==0))
    for i in range(8):
     mask=np.arange(2048)%8==i
     by.append(dict(arm=arm,K=b,category=CAT[i%4],family=['max','min'][i//4],n=int(mask.sum()),**pstats(per,mask)))
    for j,sid in enumerate(IDS):seeds.append(dict(arm=arm,K=b,seed=sid,correct=main[j].sum(),groups=main.shape[1],**{k:v[j].mean() for k,v in per.items()}))
    val.update(pstats(per,slice(None)))
    forci[arm,name]=main.astype(float)
    counts.append((b,main.mean(),m.mean()))
    if b==64:
     zops=z['ops']
     for j in range(7):
      for i in range(2048):
       if main[j,i]:continue
       for side in range(4):
        t=i*4+side
        if not m[j,t]:
         reason='no-key'if not hit[j,i,side]else 'illegal'if z['status'][j,t]else 'calculation'
         failed.append([arm,IDS[j],i,side,reason,int(z['status'][j,t])])
     for i in range(2048):
      groups.append(dict(arm=arm,id=i,category=CAT[i%4],family=['max','min'][i%8//4],correct=int(main[:,i].sum()),both_change=int(pair[:,i,0].sum()),both_stable=int(pair[:,i,1].sum()),critical=int(hit[:,i,:2].all(-1).sum())))
   tbl.append(val)
  for acc in (.90,.95):
   problems.append(dict(arm=arm,accuracy=acc,K_all4=next((b for b,r,v in counts if r>=acc),'NA'),K_single=next((b for b,r,v in counts if v>=acc),'NA')))
 for b in BUD:
  zz={a:pred(a,'main/b'+str(b))for a in ARMS[:4]}
  for a,c in [('DV','DH'),('CV','CH'),('DV','CV'),('DH','CH')]:
   p,u=zz[a],zz[c];both=ok(p,y)&ok(u,y);cost=p['cost'][:,:,0]-u['cost'][:,:,0]
   i,j=map(lambda z:paired(z,y)[:,:,2],(p,u))
   cmp.append(dict(K=b,contrast=a+'-'+c,gap=i.mean()-j.mean(),win=(i&~j).sum(),loss=(~i&j).sum(),jointly_correct=both.sum(),call_delta=cost.mean(),matched_cost_delta=share(cost,both)))
 ci=[]
 for name,m in [('DV',forci['DV','K64']),('DV-K0',forci['DV','K64']-forci['DV','K0']),('DV-DH',forci['DV','K64']-forci['DH','K64']),('DV-CV',forci['DV','K64']-forci['CV','K64']),('CV-CH',forci['CV','K64']-forci['CH','K64']),('DH-CH',forci['DH','K64']-forci['CH','K64'])]:
  rng=np.random.default_rng(516);v=m.mean(0).reshape(-1,8).T
  draw=np.concatenate([v[np.arange(8)[None,:,None],rng.integers(256,size=(100,8,256))].mean((1,2))for _ in range(50)])
  macro=v.mean(1)
  # templates 8,18,6 crossed with max/min. Category-weighted bootstrap via multinomial weights.
  templ=[(0,3),(1,),(2,),(4,7),(5,),(6,)]
  w=np.array([len(z)for z in templ]);p=np.array([macro[list(z)].mean()for z in templ])
  sample=rng.integers(6,size=(5000,6));st=(p[sample]*w[sample]).sum(1)/w[sample].sum(1)
  for kind,q in [('group',draw),('goal_reduction',st)]:
   ci.append(dict(contrast=name,unit=kind,estimate=m.mean(),lo=np.quantile(q,.025),hi=np.quantile(q,.975),**{str(s):r.mean()for s,r in zip(IDS,m)}))
 tab('main',tbl);tab('per_family',by);tab('seed',seeds);tab('by_group',groups);tab('relative',cmp);tab('min_budget',problems);tab('ci',ci)
 put(OUT/'failures.gz',failed);put('shortcut.json',cold_start(rows,None))
 print('main',now(),len(failed))
def rest():
 transfer=[];curves=[];l6=[];times=[]
 for arm in ARMS:
  idx=read(OUT/f'test/{arm}/complete.json');basic=arm[0]=='N'
  timing=Counter()
  for a in idx['records']:
   key=a['key'];sec=a['elapsed']
   timing['sec']+=sec;timing['enum']+=a['enum'];timing['enum_sec']+=a['enum_sec'];timing['rows']+=a['n']*7
   if not key.startswith('curve/'):continue
   l,u,k,b=key.split('/')[1].split('_')
   y=labels(loadtest(k)[:128]);z=pred(arm,key)
   curves.append(dict(arm=arm,level=l,step=u,panel=k,budget=b,**stats(z,y)))
  times.append(dict(arm=arm,wall=idx['elapsed'],initial_encoding=idx['encoding'],**timing))
  for k in TRANSFER:
   y=labels(loadtest(k))
   for b in ([0]if basic else BUD):
    z=pred(arm,'transfer/'+k+str(b))
    transfer.append(dict(arm=arm,panel=k,budget=b,**stats(z,y)))
  for k in ['L6-15','L6-16','L6-17']:
   y=labels(loadtest(k));z=pred(arm,'challenge/'+k)
   known=np.load(OUT/'cert.npz')[k]<=64
   for label,ii in [('all',np.ones(len(y),bool)),('certificate',known),('stress',~known)]:
    if not ii.any():continue
    l6.append(dict(arm=arm,family=k,subset=label,**stats({n:a[:,ii]for n,a in z.items()},y[ii])))
 tab('transfer',transfer);tab('curve',curves);tab('challenge',l6);tab('inference',times)
if __name__=='__main__':
 with job('report-stats'):mainpanel();rest()
