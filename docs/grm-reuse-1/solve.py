"""Public application. No access to holdout rows, training exposures or generator functions."""
from fit import read_forests
from dispatcher import *
def controllers():
 choose=codecheck('selection');vault=codecheck('freeze')
 forests=read_forests(choose['trees'])
 for m in forests:assert vault['trees'][m]==fh(file('schedulers',m))
 return [strategy(m,choose['grid_012'],forests)for m in MAINS]
def public(c,panel,label):
 src=file('public',c);path=file('models/'+panel,c)
 assert fh(src)==js(X/('issued-'+label+'.json'))['hashes'][c][0]==block(path)['source']
 assert block(path)['student']==fh(X/'student.py')
 assert fh(path)==js(X/'delivery.json')['weights'][panel+'@'+c]
 p=load(src);net=load(path)
 required={'id','x','y','lx','ly','nonce'}|({'mx','my'} if label=='deep'else {'weak'})
 assert set(p)==required and p['x'].shape==(len(p['id']),8,24) and p['y'].shape==(len(p['id']),24)
 return {k:p[k]for k in ('x','y','id','nonce')},net
def alloc(rows,n,deep):
 shape=(rows,n);k=shape+(512,)
 d=dict(rank=np.zeros(shape,'i4'),ids=np.full(k,-1,'i4'),feedback=np.zeros(k+(3,),'f4'),timing=np.zeros(shape,'f8'))
 if not deep:d.update(lane=np.full(k,-1,'i1'),shadow=np.full(k,-1,'i1'),queue=np.full((rows,3,512),-1,'i4'),length=np.zeros((rows,3),'i4'))
 else:d.update(prep=np.zeros(shape,'f8'))
 return d
def process(pub,net,controls,deep):
 started=time.perf_counter();n=len(pub['y'])
 record=alloc(n,len(MULTI if deep else MAINS),deep);record['id']=pub['id'];cost=[]
 if deep:keys=deep_ties(pub)
 else:fixed=ties(pub);cls=classify(net['lib'])
 record['setup']=np.array(time.perf_counter()-started)
 for i,(x,y) in enumerate(zip(pub['x'],pub['y'],strict=True)):
  if deep:
   ctx,dt=deep_static(x,y,net)
   for h,m in enumerate(MULTI):
    tic=time.perf_counter()
    ids=deep_rank(*ctx[3:],net,m,keys)
    prev=time.perf_counter();record['prep'][i,h]=prev-tic
    r,res=deep_act(ctx,ids,512)
    record['timing'][i,h]=time.perf_counter()-prev
    record['rank'][i,h]=r;record['feedback'][i,h]=res
    record['ids'][i,h,:r or 512]=ids[:r or 512]
    assert (not r or res[r-1,0]==1) and np.unique(ids).size==512
   assert np.array_equal(record['ids'][i,0],record['ids'][i,3])
  else:
   ctx,dt=static(x,y,net,fixed,cls)
   record['queue'][i]=ctx[2];record['length'][i]=ctx[3]
   for h,m in enumerate(MAINS):
    out=buffer(512)
    tic=time.perf_counter()
    r=act(ctx,controls[h],out,512,m[0]=='A')
    record['timing'][i,h]=time.perf_counter()-tic
    if r>=0:verify_trace(ctx,r,*out[:3],512)
    record['rank'][i,h]=r
    for k,a in zip(('ids','feedback','lane','shadow'),out):record[k][i,h]=a
  cost.append(dt)
 record.update(cost=np.array(cost),wall=np.array(time.perf_counter()-started))
 return record
def answer(c,panel):return file('submission/'+panel,c)
def stable(z):return {k:v for k,v in z.items()if k not in ('wall','cost','prep','setup','timing')}
def compare(a,b):
 x=stable(a);y=stable(b)
 assert x.keys()==y.keys()
 for k in x:assert np.array_equal(x[k],y[k]),k
def main(label,panel,first=0,stride=1,mode='main'):
 assert label in ('test','deep')and panel in ('strong','weak')
 deep=label=='deep'
 codecheck('freeze');codecheck('delivery')
 controls=None if deep else controllers()
 ids=names(label)[first::stride];t=time.monotonic()
 tag=mode+'-'+label+'-'+panel+'-'+str(first);receipts={}
 if mode=='cold':ids=ids[::-1]
 for i,c in enumerate(ids):
  path=answer(c,panel);proof=block(path)
  if mode=='cold' or not proof:
   pub,net=public(c,panel,label)
   z=process(pub,net,controls,deep)
   if mode=='cold':
    compare(z,load(path))
   else:proof=save(path,z,identity=fh('delivery.json'),weight=fh(file('models/'+panel,c)),input=fh(file('public',c)))
  assert proof['identity']==fh('delivery.json')
  receipts[c]=proof['hash']
  if i==0 or (i+1)%4==0 or i==len(ids)-1:progress(tag,i+1,len(ids),t,'solve.py '+' '.join(sys.argv[1:]))
  if mode=='checkpoint' and i==0:return
 put(tag+'.json',dict(hashes=receipts,freeze=fh('freeze.json')))
if __name__=='__main__':
 label,panel,first,stride,mode=sys.argv[1:]
 with job('-'.join(sys.argv[1:])):main(label,panel,int(first),int(stride),mode)
