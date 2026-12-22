"""Paired training streams. External labels are produced in a different process, not reconstructed by the learner."""
from weights import *
def tuition(mix,hist,arm):
 if arm=='F':return [1,1,1],'fixed'
 if len(hist)==1:return [6,3,1],'initial'
 # Fixed integer tenths. Regression has priority over the next 10-point shift.
 a=np.asarray(hist);init=a[0];last=a[-1];best=a[:-1,:,0].min(0)
 back=last[:,0]/np.maximum(best,1.e-9)
 nxt=list(mix)
 for k in np.argsort(-back,kind='stable'):
  donor=max((i for i in range(3)if i!=k),key=lambda i:(mix[i],i))
  if back[k]>1.10 and mix[donor]>1:
   nxt[donor]-=1;nxt[k]+=1;return nxt,'review-%d'%k
 for k in range(2):
  if init[k,0]>0 and last[k,0]<=.8*init[k,0]and last[k,1]<=init[k,1]and mix[k]>1:
   nxt[k]-=1;nxt[k+1]+=1;return nxt,'advance-%d'%k
 return nxt,'hold'
def monitor(tag,kind='monitor'):
 key='pilot'if tag=='pilot'else kind
 f=path('generic-public',key);g=path('generic-private',key)
 assert block(g)['input']==fh(f)
 p=load(f);y=load(g)
 assert np.max(y['group'])<3
 x=p['Rx'][:,:24]
 return tensor(dict(x=x,y=p['Ry'][:,:24],parent=p['Rparent'][:,:24],col=p['Rcol'][:,:24],bg=p['bg'],which=p['which'],new=p['new'],
   links=pairs(x,rng(key,'val')),change=y['truth'][:,:,4:])),y['group']
@torch.no_grad()
def assess(net,group):
 net.eval();b,kind=group
 z=forward(net,b);lab=b['change']
 gold=F.one_hot(lab[:,:,:2].sign().long()+1,3)
 per=((z[2][...,:3].softmax(-1)-gold)**2).sum(-1).mean((1,2))
 err=(z[3][...,0]-slog(lab[...,2])).abs().mean(1)
 data=cpu(torch.stack([per,err],1))
 net.train()
 return [data[kind==h].mean(0).tolist()for h in range(3)]
def data(tag,j,arm,i):
 z=load(path('samples/'+f'{tag}/{j}/{arm}',i));start=0
 lens=z.pop('lengths')
 for k,length in enumerate(lens):
  n=int(length);stop=start+n*BATCH
  item={a:(v[start:stop].reshape((BATCH,n)+v.shape[1:]) if a in ('x','y','parent','col') else v[k*BATCH:(k+1)*BATCH]) for a,v in z.items()}
  yield tensor(item)
  start=stop
 assert start==len(z['x'])
def batch(net,opt,b,u,n):
 for group in opt.param_groups:group['lr']=learning_rate(u,n,.0018)
 cost,parts=objective(forward(net,b),b)
 grad=step(opt,cost,list(net.parameters()))
 return torch.cat([parts,grad[None]])
def optimizer(net):
 return torch.optim.AdamW(net.parameters(),lr=.0018,weight_decay=.01,foreach=False)
def replay_step(tag,j,arm,phase,total):
 # Exact transition check using only local state, including optimizer and all RNG streams.
 p=ckpt('pre',tag,j,arm,phase)
 z=read(p);net=reset(j);opt=optimizer(net)
 b=next(data(tag,j,arm,phase));first=None
 for _ in range(2):
  snapshot=read(p)
  net.load_state_dict(snapshot['net']);opt.load_state_dict(snapshot['optimizer']);setstate(snapshot['rng'])
  pieces=batch(net,opt,b,z['step'],total)
  now1=dict(net=digest(net),opt=opt.state_dict(),loss=cpu(pieces),random=randomstate())
  if first is None:first=now1
  else:assert equal(first,now1)
 assert first['net']==read(ckpt('pre',tag,j,arm,phase+1))['first_hash']
 return first['net']
def latest(tag,j,arm):
 a=[i for i in range(STEPS+1)if block(ckpt('pre',tag,j,arm,i))]
 assert a==list(range(len(a)))
 return len(a)-1
def dump(tag,j,arm,i,net,opt,meta):
 d=meta|dict(rng=randomstate(),net=net.state_dict(),optimizer=opt.state_dict(),model_hash=digest(net),seed=SEEDS[j],phase=i,normalization='visible task only',gpu=gpu())
 return keep(ckpt('pre',tag,j,arm,i),d)
def boot(tag,j,arm,checks,n0):
 if latest(tag,j,arm)>=0:return
 net=reset(j);opt=optimizer(net);t=sync()
 hist=[assess(net,checks[0])]
 weights,rule=tuition([],hist,arm)
 initial=dict(step=0,total=n0*STEPS,history=hist,course=weights,decision=rule,dev=[assess(net,checks[1])],log=[],cursor=0,trainable=budget(net))
 dump(tag,j,arm,0,net,opt,initial)
 touch('initial',group=tag,index=j,arm=arm,seconds=sync()-t,model=digest(net))
def advance(tag,j,arm,i,nsteps,checks,rec,io_wait):
 t=sync()
 prev=read(ckpt('pre',tag,j,arm,i));net=reset(j);net.load_state_dict(prev['net'])
 assert digest(net)==prev['model_hash']and prev['step']==i*nsteps
 opt=optimizer(net);opt.load_state_dict(prev['optimizer']);setstate(prev['rng'])
 total=nsteps*STEPS;features=[];u=prev['step'];assert prev['total']==total
 prep=sync()-t;t=sync()
 first=None;lengths=Counter()
 for b in data(tag,j,arm,i):
  var=batch(net,opt,b,u,total);features.append(var);u+=1
  lengths[int(b['x'].size(1))]+=len(b['x'])
  if first is None:first=digest(net)
 assert u==(i+1)*nsteps
 pieces=cpu(torch.stack(features))
 assert np.isfinite(pieces).all()
 run=sync()-t;t=sync()
 hist=prev['history']+[assess(net,checks[0])]
 dev=prev['dev']+[assess(net,checks[1])]
 mix,rule=tuition(prev['course'],hist,arm)
 a=hist[-1]
 row=dict(group=tag,j=j,seed=SEEDS[j],arm=arm,phase=i+1,step=u,total=total,examples=u*BATCH,generated=rec['examples'],
   mix0=rec['counts'][0],mix1=rec['counts'][1],mix2=rec['counts'][2],modes=rec['modes'],observations=rec['observed'],discarded=rec['dropped'],corners=rec['queries'],
   compare=rec['compare'],comparable=rec['valid'],reason=prev['decision'],next_rule=rule,next_mix=mix,loss=pieces[:,0].mean().item(),
   ce=pieces[:,1].mean().item(),grad=pieces[:,-1].mean().item(),monitor=a,dev=dev[-1],lengths=dict(lengths),
   labels=rec['seconds'],wait_s=io_wait,restore=prep,train=run,eval_s=sync()-t,max_allocated=torch.cuda.max_memory_allocated())
 meta=dict(step=u,total=total,history=hist,dev=dev,course=mix,decision=rule,log=prev['log']+[row],cursor=u*BATCH,first_hash=first,trainable=budget(net))
 dump(tag,j,arm,i+1,net,opt,meta)
 touch('pretrain',phase=i+1,arm=arm,index=j,n=rec['examples'],s=round(run,3),generation=round(rec['seconds'],3),policy=rule,allocated=gpu()['max_allocated'])
def learn(tag,j,n0):
 tm=time.monotonic();setup(SEEDS[j]);checks=(monitor(tag),monitor(tag,'dev'))
 for arm in 'FG':boot(tag,j,arm,checks,n0)
 assert read(ckpt('pre',tag,j,'F',0))['model_hash']==read(ckpt('pre',tag,j,'G',0))['model_hash']
 with subprocess.Popen([sys.executable,'-B','-X','utf8',X/'synth.py','service',tag,str(j),str(n0)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)as worker:
  def send(a,i):
   p=read(ckpt('pre',tag,j,a,i))['course']
   msg=dict(arm=a,phase=i,mix=[k/sum(p)for k in p])
   print(raw(msg).decode(),file=worker.stdin,flush=True)
  try:
   for i in range(STEPS):
    arms=[a for a in ('FG'if (i+j)%2==0 else 'GF')if latest(tag,j,a)==i]
    for a in arms:send(a,i)
    for a in arms:
     start=time.perf_counter()
     result=worker.stdout.readline()
     assert result,('label service failed',a,i)
     dt=time.perf_counter()-start
     rec=json.loads(result)
     assert block(path('samples/'+f'{tag}/{j}/{a}',i))==rec
     advance(tag,j,a,i,n0,checks,rec,dt)
    progress('pre-'+tag+str(j),i+1,STEPS,tm,f'pretrain.py {tag} {j}')
  finally:
   if worker.poll()is None:print('exit',file=worker.stdin,flush=True)
   assert worker.wait(timeout=60)==0
 summary={}
 for arm in 'FG':
  a=read(ckpt('pre',tag,j,arm,STEPS))
  summary[arm]=dict(model_hash=a['model_hash'],gpu=a['gpu'],history=a['history'],dev=a['dev'],log=a['log'],trainable=a['trainable'],
    repeat=replay_step(tag,j,arm,4,n0*STEPS))
 for u,v in zip(summary['F']['log'],summary['G']['log']):
  assert all(u[k]==v[k]for k in ('modes','observations','lengths','step','corners','compare'))
 table('pre-'+tag+str(j),summary['F']['log']+summary['G']['log'])
 put(f'pre-{tag}{j}.json',summary)
 touch('pre-complete',index=j,seconds=round(time.monotonic()-tm,3),memory=gpu())
if __name__=='__main__':
 tag=sys.argv[1]
 count=8 if tag=='pilot'else episode_size(codecheck('plan')['npre'])
 for j in map(int,sys.argv[2:]):
  with job('pre-'+tag+'-'+str(j)):learn(tag,j,count)
