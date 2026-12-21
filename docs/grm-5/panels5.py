"""Secondary descriptive checks of fixed records only. No policy or weight loading."""
from base5 import *
from fractions import Fraction
from machine import Batch
def valid(y):
 return y=='infeasible' or isinstance(y,int) and -1<=y<=127
def verify():
 curves=[];reach=[];history=[];allowed={};exposure=[]
 for k,v in read('split.json').items():
  p=(OUT/'curriculum' if k.startswith(('train','dev'))else T)/(k+'.gz')
  assert fh(p)==v['file']
  rows=read(p);supported=np.array([valid(y)for q,w,y in rows])
  reach.append(dict(panel=k,worlds=len(rows),direct_valid=supported.sum(),fractional=sum(isinstance(y,str)and y!='infeasible' for q,w,y in rows)))
  if k.startswith('train'):allowed[int(k[-1])]=supported
  for i in range(0,len(rows),512):
   z=rows[i:i+512];a=Batch([t[:2]for t in z])
   for j,(_,world,_)in enumerate(z):
    for u,(f,h,b,c,l,on,foreign,grammar,ex)in enumerate(world):
     assert tuple(a.hidden[j,:,u])==(f,b if h==6 else h,int(on and grammar==foreign),c,l)
   if k=='primary':
    assert all(a.visible(range(7),v)[:,0::2].tobytes()==a.visible(range(7),v)[:,1::2].tobytes()for v in (True,False))
   if k.startswith('L6'):assert all(not valid(y)or isinstance(y,int)for q,w,y in z)
 tab('head-support',reach)
 key=read('weights.json')
 for arm in ARMS:
  if arm[0]=='N':
   for b in read(OUT/'train'/('D'+arm[1])/'log.gz'):
    l=b['level'];block=b['block'][1];n=len(allowed[l])
    arr=np.concatenate([allowed[l]]+[allowed[x][:2048//l]for x in range(l)])
    counter=np.zeros(7,int)
    for u in range(block['first'],block['step']):
     rng=np.random.default_rng(5410221+l*100000+u);ids=rng.integers(n,size=(7,24))
     if l:
      nold=int(24*block['review'])
      ids[:,-nold:]=n+rng.integers(len(arr)-n,size=(7,nold))
     counter+=arr[ids].sum(1)
    exposure.append(dict(arm=arm,level=l,end=block['step'],supervised=counter.sum(),total=7*block['samples'],**dict(zip(map(str,IDS),counter))))
  for r in read(OUT/'test'/arm/'complete.json')['records']:
   path=OUT/'test'/arm/(r['key']+'.npz')
   assert fh(path)==r['sha']
   if r['key'].startswith('challenge/'):
    name=r['key'].split('/')[1]
    d=np.load(path);table=next(x for x in loadtab('challenge')if x['arm']==arm and x['family']==name and x['subset']=='all')
    assert sum(int(ok==0 and abs(float(v)-float(Fraction(y)))<1e-9)for yt,ss in zip(d['answer'],d['status'])for v,ok,(_,_,y) in zip(yt,ss,records[name]))==int(table['correct'])
   if not r['key'].startswith('curve/'):continue
   l,u,name,b=r['key'].split('/')[1].split('_');l=int(l);u=int(u)
   d=np.load(path);sub=records[name][:128]
   y=np.array([float(Fraction(z[2])) if z[2]!='infeasible'else -99999 for z in sub])
   hit=(abs(d['answer']-y)<1.e-9)&(d['status']==0)
   if name.startswith('retro'):
    for g in sorted({q[0]for q,w,y in sub}):
     sel=[j for j,(q,w,y) in enumerate(sub)if q[0]==g]
     mask=hit[:,sel];history.append(dict(arm=arm,level=l,step=u,budget=b,goal=g,correct=mask.sum(),n=mask.size,accuracy=mask.mean()))
   if name!='primary':continue
   total=l*1024+u
   good=hit.reshape(7,32,4).all(2)
   assert int(hit.sum())==int(mean[(arm,str(l),str(u),name,b)]['correct'])
   if u==key['locks'][arm]['levels'][l]['steps'] and l==5:
    with np.load(OUT/'test'/arm/('main/b'+b+'.npz'))as w:
     assert np.array_equal(d['status'],w['status'][:,:128])and np.array_equal(d['answer'],w['answer'][:,:128])
   curves.append(dict(arm=arm,level=l,step=u,K=b,cumulative=total,presentations=total*24,matched=total<=4352,rows=hit.size,n4=good.size,right=hit.sum(),good4=good.sum(),rate=good.mean(),**{str(s):int(t.sum()) for s,t in zip(IDS,good)}))
 tab('primary-curve',curves);tab('retro-goals',history);tab('direct-learning',exposure)
 print(now(),len(reach),len(history),len(curves))
if __name__=='__main__':
 with job('secondary'):
  records={k:read(T/(k+'.gz')) for k in read('split.json') if k.startswith(('primary','retro','shift','hidden','identified','L6'))}
  mean={(v['arm'],v['level'],v['step'],v['panel'],v['budget']):v for v in loadtab('curve')}
  verify()
