from truth import *
from produce import name
TASKS={'main':slice(32),'parallel':slice(32,36),'chain':slice(36,40),'synthetic':slice(40,None)}
TASKS.update({g:slice(j*8,j*8+8)for j,g in enumerate('SDFA')})
def depth(t):
 who={v[1]for v in t['resp']}
 return 'two'if {22,24}<=who or {31,32}<=who else 'parallel'if {22,23}<=who else 'one'if who else 'zero'
def first(p,y):
 for ix,(a,b)in enumerate(itertools.zip_longest(p['events'],y['events'])):
  if a!=b:return [ix,a,b]
 return next(([k,p[k],v]for k,v in y.items()if v!=p[k]),[])
def summary():
 n=104;shape=(n,256,7)
 ok=np.zeros(shape,bool);route=ok.copy();ev=ok.copy();false=ok.copy();resp=np.zeros((*shape,3),int)
 net=np.zeros((*shape,2,2));true=np.zeros((n,256,2,2));dcode=np.empty((n,256,2),object)
 hist=[];earliest=[];counts=[];seen=[];cases=[];cuts=[];code=read('prediction-lock.json')
 with np.load(OUT/'train/pool.npz')as f:trained={tuple(a)for a in f['train'][:,:14].tolist()}
 types=set();allq=set();unique=set();support=Counter()
 for k,(g,c) in enumerate(groups()):
  q=name(k);truth=read(q/'truth.gz');xx=read(q/'pred.gz');rr=read(q/'route.gz');pairs,cmd=panel(g,c)
  ctr=Counter();keys=Counter();data=Counter();source=defaultdict(Counter)
  for i,(pair,ts,x)in enumerate(zip(pairs,truth,xx)):
   assert all(t['status']=='ok'for t in ts)
   for side,t in enumerate(ts):
    dcode[k,i,side]=depth(t);true[k,i,side]=t['net']
    ctr['early']+=t['tail'][-1];ctr['hits']+=sum(z[0]==HIT for z in t['events'])
    ctr['multi']+=sum(z[0]==HIT for z in t['events'])>=2
    ctr['max_events']=max(ctr['max_events'],len(t['events']))
   ctr['dup_hand']+=int(g!='Y'and len(set(cmd[2*i][15:]))<len(cmd[2*i][15:]))
   if g in 'JY':
    down=24 if g=='J'else 32
    a,b=[sum(z[1]==down for z in t['resp'])for t in ts]
    ctr['down_on']+=b;ctr['down_off']+=a
    ctr['cut_roots']+=b>a
    ctr['same_net_cut']+=b>a and ts[0]['net']==ts[1]['net']
    ctr['same_ledger_cut']+=b>a and ts[0]['events']==ts[1]['events']
   for j,ind in enumerate(x[0]):
    zz=x[1][ind];ok[k,i,j]=all(score(z,t)for z,t in zip(zz,ts))
    ev[k,i,j]=all(z['events']==t['events']for z,t in zip(zz,ts))
    if k<32:
     h=rr[i];r=h[1][h[0][j]]
     route[k,i,j]=all(score(z,t)for z,t in zip(r,ts))
     ctr['route_queries']+=sum(len(w[3])for z in r for w in z['casts'])
    for side,(z,t)in enumerate(zip(zz,ts)):
     assert z['status']=='ok',z['status']
     net[k,i,j,side]=z['net']
     a,b=set(map(tuple,z['resp'])),set(map(tuple,t['resp']))
     resp[k,i,j]+=[len(a&b),len(a-b),len(b-a)]
     false[k,i,j]|=bool(a-b)
     ctr['full_queries']+=sum(len(w[3])for w in z['casts'])
     if not score(z,t):earliest.append([k,i,j,side,first(z,t)])
   for side,s in enumerate(pair):
    # Account for unique learner inputs without duplicating the seven unanimous paths.
    assert len(x[1])==1
    z=x[1][0][side];u={v.slot:v for v in s.units}
    actor=u[s.actor];keys[(*actor.grammar,-1,0,0,1,1,s.skills)]+=1
    for ix,tp,ph,slots in z['casts']:
     owner=z['events'][ix][2]
     for slot,r in slots:
      v=u[slot];key=(*v.grammar,tp,ph,v.owner^owner,v.active,v.charges,0);keys[key]+=1
      if r>4:u[slot]=v.update(charges=0)
      if r:source[slot]['positive']+=1
      source[slot]['delivered']+=1
      if r and key not in trained:source[slot]['novel_positive']+=1
   if k==39 and len(ts[1]['resp'])>=6 and not any(v[0]==39 for v in cases):cases.append([k,i])
   if k==39 and ts[1]['tail'][2]and ts[1]['resp']and not any(v[0]==-39 for v in cases):cases.append([-k,i])
  for slot,r in source.items():counts.append(dict(group=k,slot=slot,**r))
  support.update(keys)
  seen.append(dict(group=k,family=g,actor=c,keys=len(keys),seen=len(keys.keys()&trained),queries=sum(keys.values()),covered=sum(n for key,n in keys.items()if key in trained),**ctr))
  if k%16==0:guard();print(now(),k)
 tab('source',counts);tab('coverage',seen);put('examples.json',cases)
 put('coverage.json',dict(training_unique=len(trained),test_unique=len(support),shared=len(support.keys()&trained),visits=sum(support.values()),seen=sum(a for k,a in support.items()if k in trained)))
 put(OUT/'first.gz',earliest)
 savearr(OUT/'metrics.npz',ok=ok,route=route,events=ev,false=false,resp=resp,pred=net,truth=true,depth=dcode.astype('U9'))
 aggregate()
def aggregate():
 z=np.load(OUT/'metrics.npz');ok=z['ok'];route=z['route'];pred=z['pred'];truth=z['truth'];dcode=z['depth'];ev=z['events'];resp=z['resp'];false=z['false']
 rows=[];depths=[];rates=[];forms=[];cuts=[];infer=loadtab('infer');cover=loadtab('coverage')
 for label,sel in [*TASKS.items(),*[(str(k),slice(k,k+1))for k in range(104)]]:
  comp=ok[sel];x=pred[sel];y=truth[sel];err=x-y[:,:,None]
  tp,fp,fn=resp[sel].sum((0,1,2)).tolist()
  main=label in ('main','S','D','F','A') or (label.isdigit()and int(label)<32)
  comp2=route[sel];n=comp.size;ns=n//7
  full=sum(float(v['sec'])for v in infer[sel]);rt=sum(float(v['route_sec'])for v in infer[sel])if main else None
  rows.append(dict(label=label,groups=len(comp),roots=ns,paired=n,correct=int(comp.sum()),acc=comp.mean(),event=ev[sel].mean(),unresolved=0,TP=tp,FP=fp,FN=fn,precision=tp/(tp+fp)if tp+fp else None,recall=tp/(tp+fn)if tp+fn else None,false_root=false[sel].mean(),damage_mae=abs(err[...,0]).mean(),block_mae=abs(err[...,1]).mean(),delta_damage=abs(np.diff(err[...,0])).mean(),delta_block=abs(np.diff(err[...,1])).mean(),route_rate=comp2.mean()if main else None,win=int((comp&~comp2).sum())if main else None,loss=int((~comp&comp2).sum())if main else None,hz=2*n/full,route_hz=2*n/rt if main else None,queries=sum(int(v['full_queries'])for v in cover[sel]),route_queries=sum(int(v['route_queries'])for v in cover[sel])if main else None))
  d=dcode[sel]
  for part in ['zero','one','parallel','two']:
   ix=d[:,:,1]==part
   depths.append(dict(label=label,on_depth=part,roots=ix.sum(),off_sides=(d[:,:,0]==part).sum(),correct=comp[ix].sum(),accuracy=comp[ix].mean()if ix.any()else None))
  for t in (4,6,7,8,9,10,12):
   for kind in ['off','on','flip']:
    def gate(v):
     mask=v[...,1]>=t
     return (~mask[...,0]&mask[...,1])if kind=='flip'else mask[...,int(kind=='on')]
    Y=gate(y);probs=gate(x).mean(axis=2)
    a=probs>=.5;b=gate(x.mean(axis=2))
    rates.append(dict(label=label,gate=t,kind=kind,roots=ns,positives=Y.sum(),FP=(a&~Y).sum(),FN=(~a&Y).sum(),brier=((Y-probs)**2).mean(),expected_FP=(b&~Y).sum(),expected_FN=(~b&Y).sum(),disagree=(a!=b).sum()))
    if label.isdigit()and t==8:
     k=int(label);g,c=groups()[k]
     for u,l in itertools.product(range(2),range(2)):
      if g=='Y'and (u or l):continue
      ix=(np.arange(256)%4==2*l+u)if g!='Y'else np.ones(256,bool)
      forms.append(dict(group=k,family=g,actor=c,up=u,source_variant=l,kind=kind,n=ix.sum(),positive=Y[0,ix].sum(),fp=(a&~Y)[0,ix].sum(),fn=(~a&Y)[0,ix].sum()))
 tab('metrics',rows);tab('depth',depths);tab('thresholds',rates);tab('forms8',forms)
 tab('seed',[dict(panel=k,seed=s,correct=int(ok[sl,:,j].sum()),n=int(ok[sl,:,j].size),accuracy=ok[sl,:,j].mean())for k,sl in TASKS.items()for j,s in enumerate(SEEDS)])
 ci=[]
 for k,arr in [('main',ok[:32]),('route',route[:32]),('gain',ok[:32].astype(float)-route[:32]),('synthetic',ok[40:])]:
  a=arr.mean(-1);m=4 if k!='synthetic'else 1
  avg=a.mean(1).reshape(m,-1);ix=np.random.default_rng(472).integers(avg.shape[1],size=(5000,*avg.shape))
  boot=avg[np.arange(m)[None,:,None],ix].mean((1,2))
  anc=a.mean(0)[np.random.default_rng(473).integers(256,size=(5000,256))].mean(1)
  for mode,v in [('group',boot),('environment',anc)]:
   l,h=np.quantile(v,[.025,.975]);ci.append(dict(panel=k,unit=mode,n=len(a)if mode=='group'else 256,mean=a.mean(),lo=l,hi=h))
 tab('intervals',ci)
 print(rows[0],rows[3],read('coverage.json'))
if __name__=='__main__':
 with job('scoring'):summary()
