"""Additional rank checks after delivery. Stable full sorts, NumPy tree traversals and retraining labels."""
from reference import *
def forest(mat,model,num):
 tab=model[num+1:].reshape(-1,5);base=np.full(len(mat),model[0]);rr=np.arange(len(mat))
 for root in model[1:num+1]:
  ix=np.full(len(mat),int(root))
  while True:
   rows=tab[ix];use=rows[:,0]>=0
   if not use.any():break
   a,b,c,d,_=rows[use].T
   ix[use]=np.where(mat[rr[use],a.astype(int)]<=b,c,d).astype(int)
  base+=tab[ix,4]
 return 1/(1+np.exp(-base))
def check():
 # Compare exact full-sort vs truncated rank. The permitted descriptors themselves
 # come from the frozen implementation. Rescore all 14 forests without its C code.
 from search import ties,static,describe,memory
 weights=js('freeze.json')['selected']
 models={k:(load(path('trees/train',k))['tree'+str(weights[k[0]])],weights[k[0]])for k in js('freeze.json')['trees']}
 tick=time.monotonic();q=all_pairs();t=np.array(T)
 records=[]
 for j,c in enumerate(ids('main')):
  z=load(path('pred/main',c));p=load(path('public',c));net=load(path('model',c))
  tie,ops=ties(p);i=j%len(p['id']);u=static(net,memory(net),(tie,ops),p['x'][i],p['y'][i])
  left=q[:,0];right=q[:,1];inlib=np.isin(t[left,0],net['lib'])
  base=u['u'][left]+2.3*inlib;rhs=u['v'][right]+1.25*np.isin(right,net['lib'])
  # Reconstruct bonuses from stored raw vote fields and the top derivation.
  votes=net['votes'];ctx=net['contexts'];maybe=net['plausible'];owner=net['owner'][left]
  bonus=np.select([ctx>=2,maybe>=2,votes>=1],[9.,5.,1.],0.)+.12*maybe+.15*votes+.17*ctx
  intro=np.where(maybe[left]>0,bonus[left],-1.e9)
  edit=np.where(owner>=0,.62*bonus[owner]+np.choose(net['operation'][left],[0,2.4,2.4,1.45,0]),-1.e9)
  series=[base+rhs,u['u'][left]+intro+u['v'][right],u['u'][left]+edit+u['v'][right],
    base+14*np.isin(left,net['real'])+rhs]
  for h,s in enumerate(series):
   ranking=tie[np.argsort(-s[tie],kind='stable')];ranking=ranking[s[ranking]>-1e6]
   assert np.array_equal(ranking[:int(z['length'][i,h])],z['short'][i,h,:int(z['length'][i,h])])
  frames={m:describe(u,n)[0]for m,n in [('D',2),('E',3)]}
  for h,k in enumerate(z['tags']):
   sample=frames[k[0]];assert np.allclose(forest(sample,*models[k]),z['bids'][i,h,:len(sample)],atol=1.e-10,rtol=0)
  records.append(dict(env=c,row=i,sorts=4,columns=14,checked=210000*4))
  if (j+1)%12==0:progress('rank-check',j+1,96,tick,'rankcheck.py')
 table('rank-check',records)
 for j,c in enumerate(ids('train')):
  a=load(path('exposure',c));p=load(path('public',c));m=a['sizes'].sum(1);offset=0
  for i,n in enumerate(m):
   sl=slice(offset,offset+n);offset+=n
   if i!=j%128:continue
   pairs=a['index'][sl];k=np.arange(5)[None,:]+pairs[:,None]*5
   results=matrix(p['x'][i],k.ravel())
   assert np.array_equal((results==p['y'][i]).all(1).reshape(-1,5),a['hit'][sl])
   assert np.unique(k).size==a['calls'][i]
  assert offset==len(a['hit'])
 print('full sorts',len(records)*4,'training labels',128)
if __name__=='__main__':
 codecheck('submission')
 with job('additional-ranking'):check()
