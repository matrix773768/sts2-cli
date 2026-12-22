"""Audit only after commitments. Rebuild visible relations and query coordinates by hand."""
from inference import *
from analysis_scores import compare,truth
@torch.no_grad()
def apply(net,head,b):
 d=tensor(b);ans=forward(net,d)
 z=net.encode(*(d[k]for k in ('x','y','parent','col')))
 return [cpu(q)for q in (*ans,*head(z,net.syntax(z)))]
def twist(b,m,rows):
 s=rng('perm-qa',m,'row'if rows else 'col').permutation(m if rows else 8)
 inv=np.argsort(s)
 o={k:v.copy()for k,v in b.items()}
 if rows:
  for k in ('x','y','parent','col'):o[k]=o[k][:,s]
  has=o['parent']>=0
  o['parent'][has]=inv[o['parent'][has]]
  o['links'][...,:2]=inv[o['links'][...,:2]]
 else:
  for k in ('x','bg'):o[k]=o[k][...,s]
  o['which']=inv[b['which']]
  has=b['col']>=0
  o['col'][has]=inv[b['col'][has]]
  o['links'][...,2]=inv[o['links'][...,2]]
 return o,inv
def verify(m,mode,p,y):
 t=mode[0];d=exam_inputs(p,m,mode)
 order=rng('independent-row',m,t).random((len(y),m)).argsort(1)
 a=np.arange(len(y))[:,None]
 assert np.array_equal(p[t+'x'][a,order],d['x'])and np.array_equal(p[t+'y'][a,order],d['y'])
 src=p[t+'parent'][a,order];col=p[t+'col'][a,order]
 masked=(src<0)|(src>=m)|(len(mode)==2)
 assert ((d['parent']<0)==masked).all()and ((d['col']<0)==masked).all()
 ix,j=np.where(~masked)
 assert (order[ix,d['parent'][ix,j]]==src[ix,j]).all()
 assert (col[ix,j]==d['col'][ix,j]).all()
 assert np.array_equal(d['links'],compare(p,m,t,y)[-1])
 if m<128:
  q={**p}
  for k in ['x','y','parent','col']:
   q[t+k]=p[t+k].copy()
   q[t+k][:,m:]=-2
  alt=exam_inputs(q,m,mode)
  assert all(np.array_equal(d[k],alt[k])for k in d)
 return d,masked
def run():
 gate=codecheck('submission');setup()
 p=load(path('generic-public','analysis'));v=load(path('generic-private','analysis'))
 f=v['formula'];truth(p,v)
 take=np.hstack([np.where(f[:,0]==i)[0][:8]for i in range(5)])
 assert len(take)==40
 ms={(a,j):(encoder('pretrain',j,a).eval(),load_transfer('pretrain',j,a,1024)[1])for j in range(codecheck('plan')['ns'])for a in 'FG'}
 rows=[];views=[];start=time.monotonic()
 for h,m in enumerate(PREFIX):
  vals={}
  for mode in MODES:
   data,mask=verify(m,mode,p,f)
   for g in range(5):
    b=f[:,0]==g
    views.append(dict(prefix=m,mode=mode,family=g,present=(~mask[b]).sum(),n=b.sum(),comparisons=b.sum()*16,poison=int(m<128)))
   if mode in ('I0','M0'):
    assert all(np.array_equal(vals[mode[0]][k],data[k])for k in data if k not in ('col','parent'))
   vals[mode]=data
   if m not in (1,24,128):continue
   sample={k:v[take]for k,v in data.items()}
   q,_=twist(sample,m,True);z,idx=twist(sample,m,False)
   a=load(path('outputs/analysis',panel(m,mode)))
   for u,((arm,j),(net,head))in enumerate(ms.items()):
    assert a['models'][u]==arm+str(j)
    x=apply(net,head,sample);r=apply(net,head,q);c=apply(net,head,z)
    for k in [0,5]:c[k]=c[k][:,idx]
    for k in [1,6]:c[k]=c[k][:,idx][:,:,idx]
    score=cpu(torch.as_tensor(x[2][...,:3]).softmax(-1))
    for g in range(5):
     i=slice(8*g,8*(g+1))
     err=lambda v:max(abs(a0[i]-b0[i]).max()for a0,b0 in zip(x,v))
     checks=dict(row=err(r),column=err(c),direction=abs(score[i]-a['prob'][u,take[i]]).max())
     assert max(checks.values())<2e-4,(m,mode,checks)
     rows.append(dict(arm=arm,seed=SEEDS[j],prefix=m,mode=mode,family=g,n=8,**checks))
  progress('permutation-analysis',h+1,9,start)
 table('symmetry',rows);table('prefix-audit',views)
 print(now(),len(rows),len(views),{k:float(max(x[k]for x in rows))for k in checks})
if __name__=='__main__':
 with job('analysis-symmetry'):run()
