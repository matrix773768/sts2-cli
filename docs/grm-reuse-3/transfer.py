"""Target-only training and observation-only extraction. The pretraining heads are frozen on F/G."""
from weights import *
def training(tag,dose):
 src='pilot'if tag=='pilot'else 'train'
 issue=codecheck('issued-'+src)
 fields=defaultdict(list)
 for c in names(src)[:1 if src=='pilot'else dose//64]:
  assert issue['targets'][c]==fh(path('training_labels',c))and issue['world'][c]['public']==fh(path('public',c))
  p=load(path('public',c));y=load(path('training_labels',c))
  for k,d in [('x',p['x'].transpose(0,2,1)),('y',p['y']),*y.items()]:fields[k].append(d)
 out=tensor({k:np.concatenate(v)for k,v in fields.items()})
 assert len(out['x'])==dose and set(out)=={'x','y','active','pair'}
 return out
def epoch_order(j,n,loops):
 return [rng('target-batch',SEEDS[j],u).permutation(n)for u in range(loops)]
def fit(tag,j,arm,dose,loops):
 dest=ckpt('adapt',tag,j,arm,dose)
 if block(dest):return read(dest)['result']
 t=sync();b=training(tag,dose);net=encoder(tag,j,arm);head=adapter(j)
 if arm in 'FG':
  net.eval().requires_grad_(False)
 else:
  net.train()
  # The generic intervention decoder is never involved in target gradients.
  for name in ('peer','value','qry','effect','joint','compare'):getattr(net,name).requires_grad_(False)
 before=digest(net);head0=digest(head)
 groups=[dict(params=list(head.parameters()),base=.004)]
 if arm=='D':groups.append(dict(params=[p for p in net.parameters()if p.requires_grad],base=.00115))
 params=[p for d in groups for p in d['params']]
 opt=torch.optim.AdamW(groups,lr=.001,weight_decay=.01,foreach=False)
 size=min(64,dose);order=epoch_order(j,dose,loops);total=loops*dose//size
 u=0;losses=[];ready=sync()
 if arm!='D':
  with torch.no_grad():
   z=net.encode(b['x'],b['y'])
   cached=(z[0],z[1],z[3],*net.syntax(z))
 for epoch,seq in enumerate(order):
  for ix in seq.reshape(-1,size):
   loc=torch.as_tensor(ix,dtype=torch.long,device=DEV)
   v={k:a.index_select(0,loc)for k,a in b.items()}
   for group in opt.param_groups:group['lr']=learning_rate(u,total,group['base'])
   if arm=='D':a,p=move(net,head,v['x'],v['y'])
   else:
    h,w,g,v0,v1=(a.index_select(0,loc)for a in cached)
    a,p=head((h,w,None,g),(v0,v1))
   loss=synloss(a,p,v)
   norm=step(opt,loss,params);u+=1
   losses.append(torch.stack((loss.detach(),norm)))
 dt=sync()-ready
 a=cpu(torch.stack(losses))
 assert np.isfinite(a).all()and u==total
 after=digest(net);head1=digest(head)
 assert (before==after)==(arm!='D')and head0!=head1
 result=dict(arm=arm,j=j,seed=SEEDS[j],dose=dose,epochs=loops,updates=u,exposures=dose*loops,trainable=budget(net)+budget(head),
  start_base=before,end_base=after,start_head=head0,end_head=head1,order=sha(np.asarray(order).tobytes()),
  seconds=dt,load_s=ready-t,loss_start=a[0,0],loss_last=a[-1,0],loss_mean=a[:,0].mean(),max_allocated=torch.cuda.max_memory_allocated())
 # Plain scalars simplify machine-checked summaries and future checkpoint loading.
 result=json.loads(raw(result))
 d=dict(adapter=head.state_dict(),head_hash=head1,model_hash=after,rng=randomstate(),optimizer=opt.state_dict(),step=u,
        cursor=dose*loops,normalization='visible task only',result=result,losses=a)
 if arm=='D':d['net']=net.state_dict()
 keep(dest,d)
 return result
def train(tag,j,doses,loops):
 a=[]
 for dose in doses:
  if not dose:continue
  trio=[fit(tag,j,arm,dose,loops)for arm in 'DFG']
  assert all(len({d[k]for d in trio})==1 for k in ('order','updates','start_head'))
  assert trio[0]['start_base']==read(ckpt('pre',tag,j,'F',0))['model_hash']
  a.extend(trio)
  touch('adapt',tag0=tag,j=j,dose=dose,seconds=[round(d['seconds'],3)for d in trio])
 table('adapt-'+tag+str(j),a)
def models(tag,ns,doses):
 return {(dose,j,arm):load_transfer(tag,j,arm,dose)for dose in doses for j in range(ns)for arm in 'DFG'}
@torch.no_grad()
def infer(pub,ms):
 assert set(pub)=={'id','nonce','x','y'}and pub['x'].shape[1:]==(8,24)
 x,y=[torch.as_tensor(a,device=DEV,dtype=torch.float32)for a in (pub['x'].transpose(0,2,1).copy(),pub['y'])]
 data=[];times=[];stamp=sync()
 for (dose,j,arm),(net,head)in ms.items():
  r=move(net,head,x,y);d=[cpu(v)for v in r]
  t=sync();times.append(t-stamp);stamp=t
  assert all(np.isfinite(a).all()for a in d);data.append(d)
 return dict(id=pub['id'],labels=np.array([f'{dose}/{j}/{k}'for dose,j,k in ms]),active=np.stack([a for a,b in data]),pair=np.stack([b for a,b in data]),timing=np.array(times))
def emit_roles(tag,ms,cold=False):
 gate=codecheck('issued-'+tag);cases=names(tag)
 if tag=='pilot':cases=cases[1:]
 tm=time.monotonic();hashes={}
 for i,c in enumerate(cases[::-1]if cold else cases):
  f=path('roles/'+tag,c);p=path('public',c);assert gate['world'][c]['public']==fh(p)
  if cold or not block(f):
   z=infer(load(p),ms)
   if cold:
    a=load(f);assert all(np.array_equal(a[k],v)for k,v in z.items()if k!='timing')
   else:save(f,z,input=fh(p))
  hashes[c]=fh(f)
  if i%4==0 or i+1==len(cases):progress(tag+'-GPU-'+str(cold),i+1,len(cases),tm)
 return hashes
@torch.no_grad()
def controls(net,head):
 p=load(path('generic-public','pilot'))
 b=tensor(dict(x=p['Mx'][:32,:24],y=p['My'][:32,:24],parent=p['Mparent'][:32,:24],col=p['Mcol'][:32,:24],
  bg=p['bg'][:32],which=p['which'][:32],new=p['new'][:32],links=pairs(p['Mx'][:32,:24],rng('check'))))
 def out(data):
  y=forward(net,data);z=net.encode(*(data[k]for k in ('x','y','parent','col')))
  return (*y,*head(z,net.syntax(z)))
 def errors(a,b):return [float(torch.max(abs(x-y)))for x,y in zip(a,b)]
 v=out(b);idx=torch.randperm(24,device=DEV);back=idx.argsort()
 bb=b|{k:b[k][:,idx]for k in ['x','y','parent','col']}
 bb['parent']=torch.where(bb['parent']>=0,back[bb['parent'].clamp_min(0)],-1)
 links=b['links'].clone();links[:,:,:2]=back[links[:,:,:2]];bb['links']=links
 err=errors(v,out(bb))
 c=torch.randperm(8,device=DEV);inv=c.argsort();links=b['links'].clone();links[:,:,2]=inv[links[:,:,2]]
 bb=b|dict(x=b['x'][:,:,c],bg=b['bg'][:,:,c],which=inv[b['which']],col=torch.where(b['col']>=0,inv[b['col'].clamp_min(0)],-1),links=links)
 w=list(out(bb))
 for j in [0,5]:w[j]=w[j][:,inv]
 for j in [1,6]:w[j]=w[j][:,inv][:,:,inv]
 ce=errors(v,w)
 # Only the first m rows enter the encoder. Poison all unseen suffixes.
 a=p['Mx'][:32].copy();q=p['My'][:32].copy();a[:,24:]=-1;q[:,24:]=-1234
 bb=b|tensor(dict(x=a[:,:24],y=q[:,:24]))
 mask=errors(v,out(bb))
 assert max(err+ce)<2.e-4 and max(mask)==0,(err,ce,mask)
 return dict(rows=err,columns=ce,suffix=mask)
def pilot():
 setup()
 t=sync();train('pilot',0,[16],6)
 ms=models('pilot',1,[0,16])
 z=emit_roles('pilot',ms)
 f=controls(*ms[16,0,'G']);u=sync()
 cold=emit_roles('pilot',models('pilot',1,[0,16]),True)
 assert z==cold
 put('pilot-gpu.json',dict(controls=f,gpu=gpu(),hashes=z,seconds=u-t,cold=sync()-u,base=budget(Analyzer()),adapter=budget(Adapter())))
 print(f,gpu())
if __name__=='__main__':
 with job('transfer-'+'-'.join(sys.argv[1:])):
  if sys.argv[1]=='pilot':pilot()
  else:
   plan=codecheck('plan');setup()
   if sys.argv[1]=='train':
    for i in range(plan['ns']):train('pretrain',i,plan['doses'],TARGET_EPOCHS)
    emit_roles('dev',models('pretrain',plan['ns'],plan['doses']))
   else:raise ValueError('bad stage')
