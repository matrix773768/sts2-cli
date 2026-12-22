from brbase import *
from brdata import sourcebank
from brphysical import root
from brfeatures import *
def physical(k,i):
 p=root(k,i,'proof');z=read(p)
 assert z['plan']==fh(root(k,i,'tasks'))
 task=read(root(k,i,'tasks'));f=unbind(z['ref']);assert f['plan']==z['plan']
 ys={}
 for r in f['rows']:
  for n in r['n']:
   key=(r['g'],r['k'],n)
   assert key not in ys
   ys[key]=r
 return task,ys
def labels(k,i):
 a,ys=physical(k,i);pairs=[]
 for j,t in enumerate(a['groups'][0]['targets']if a['groups']else []):
  lab=[]
  for x in range(4):
   r=ys[0,j,str(x)]
   lab.append([np.nan,np.nan]if r['mask']else [r['net'],int(not r['win'])])
  pairs.append((t,lab))
 return pairs
def growth(k,i):
 a,ys=physical(k+'Growth',i)
 out=[];nowv=[];endv=[];cond=[]
 for g in range(4):
  for j in range(2):
   def Y(n):return -ys[g,j,n]['net']
   d=Y('A0')-Y('S0');e=Y('Ah')-Y('Sh')
   nowv.append(d);endv.append(e);out.append(e-d);cond.append(Y('Ar')-Y('Sr')-d)
 return a,np.array([np.mean(y)for y in [nowv,endv,out,cond]])
def records(k):
 records=[]
 for i,x in sourcebank(k):
  y=[r['win']if r['win']is not None else np.nan for r in x['labels']]
  aux=labels(k,i)if root(k,i,'proof').exists()else []
  records.append((x['view'],y,aux,None,x['r']['seed']))
 if k=='fit':
  g=read(U/f'design/{k}Growth.json')
  for i in range(g['count']):
   a,z=growth(k,i);w=a['summary'];r=w['source']
   records.append((w['view'],[np.nan]*4,[],(r['take'],z),r['seed']))
 return records
def build(k,library='network'):
 d='pilot'if k=='pilot'else 'fit'
 programs=read(U/f'library/{d}.gz')[library];table=read(X/f'pressure-{d}.json')
 rr=records(k);n=len(rr)
 nowt=time.monotonic()
 blocks=[]
 for j in range(0,n,64):blocks.append(gather([x[0]for x in rr[j:j+64]],programs,table)[0])
 x=np.vstack(blocks);y=np.array([r[1]for r in rr],'f')
 a=np.full((n,4,4,2),np.nan,'f');c=np.zeros((n,4,DIM),'f');g=np.full((n,4,2),np.nan,'f')
 for i,(view,_,labels0,response,s)in enumerate(rr):
  for j,(t,m)in enumerate(labels0):c[i,j]=battle(t);a[i,j]=m
  if response is not None:
   take,v=response;g[i,take]=v[2],v[1]
 buf=io.BytesIO()
 np.savez_compressed(buf,x=x,y=y,a=a,c=c,g=g,seeds=np.asarray([r[-1]for r in rr]))
 put(U/f'tensors/{k}-{library}.npz',buf.getvalue())
 print(now(),k,library,n,x.shape,np.isfinite(y).sum(),np.isfinite(a[...,0]).sum(),np.isfinite(g[...,0]).sum(),round(time.monotonic()-nowt,2))
if __name__=='__main__':
 with job():
  for k in sys.argv[1:]:build(k)
