"""Second processes, separate end-to-end cold reads and record-only arithmetic."""
from core import *
from run import modes,applymode,panel
def cold(arm):
 check();p=controller();report=[]
 data={k:frozen(k)for k in ('old','new','grid','dev')}
 for i,s in enumerate(STAGES):
  net=loadnet(p,arm,s)
  for key in modes(i):
   size=8192 if arm=='DV'and i<2 and key=='new'else {'old':128,'new':128,'dev':32,'grid':960}[panel(key)]
   truth=arr(arm,i,key)
   other=applymode(p,net,data[panel(key)][:size],key)
   for k,x in other.items():
    assert np.array_equal(x,truth[k][:,:size]),(arm,s,key,k,int((x!=truth[k][:,:size]).sum()))
   report.append(dict(arm=arm,stage=s,panel=key,rows=size,seeds=7,exact=size*7))
   if key=='old':oldcheck(arm,s,truth,True)
  print(now(),arm,s,'cold OK',flush=True)
 table('cold-'+arm,report)
def fact(q,c):
 a,h,n,fee,l,on,fo,w,_=c
 h=[h,n][int(h==6)];b=l*int(bool(on and fo==w));p=q[3]
 return {5:a*h,6:b,7:h*a+p*h,8:a*h+b,18:h*b,9:p*h}[q[0]]
def answer(q,w):
 v=[fact(q,z) for z in w]
 if q[0]==9 and q[6]:
  k=[fact([5,0,0,0],c)for c in w]
  return max(a+b for a,b in zip(v,k))-max(k)
 if not q[1]:return v[q[2]]
 if q[1]in (1,2):return sorted(v)[-1 if q[1]==1 else 0]
 if q[1]==3:return sum(v)
 c=sum(x>=q[4]for x in v)
 return c if q[1]==4 else int(c>0)
def labels():
 meta=[];seen=set()
 for k in ['dev','old','new','grid']:
  rows=frozen(k)
  for i,(q,w,y)in enumerate(rows):
   assert y==answer(q,w)
   if k=='grid':
    if i%30:assert w==rows[i-i%30][1]
    assert q[:2]==[GS[i//6%5],i//2%3+1]and (q[4]==0)==bool(i%2)
    if i%30:continue
   if k in ('old','new'):
    other=rows[i^1]
    assert q==other[0]and (other[2]!=y)==(i%4<2)
    diff=[(j,l)for j,(u,v)in enumerate(zip(w,other[1]))for l,(a,b)in enumerate(zip(u,v))if a!=b]
    assert len(set(j for j,l in diff))==1 and [l for j,l in diff]==[[0],[2],[5],[0,2,5]][i//4%4]
   h=sig(sorted(w));assert h not in seen;seen.add(h)
  meta.append(dict(panel=k,rows=len(rows),errors=0))
 table('labels',meta)
def record(a):
 from paths import details
 words=js(D/'ops.json');out=[];cases=[]
 data={k:frozen(k)for k in ('old','new','grid','dev')}
 for i,s in enumerate(STAGES):
  for k in modes(i):
   rows=data[panel(k)];z=arr(a,i,k)
   ops=z['ops'];status=z['status'];paid=z['paid'];valid=status==0
   sizes=np.asarray([len(row[1])for row in rows])
   target=np.asarray([answer(q,w)for q,w,y in rows])
   hit=valid&(z['answer']==target);assert np.array_equal(hit,z['hit'])
   steps=(ops>=0).sum(-1);assert np.all(steps>0)
   end=np.take_along_axis(ops,steps[...,None]-1,axis=-1)[...,0]
   assert np.array_equal(ops>=0,np.arange(128)<steps[...,None])
   assert np.isin(end[valid],[words.index('neural'),words.index('return')]).all()
   mask=(ops>=0)&(ops<5)
   cost=mask.sum(-1)*sizes+((ops>=5)&(ops<10)).sum(-1)
   # Only the final attempted call can be rejected for budget.
   assert ((cost>64)==(status==1)).all()
   cost-=np.where(status==1,np.where(end<5,sizes,1),0)
   assert (cost==paid).all()and (cost<=64).all()
   out.append(dict(arm=a,stage=s,panel=k,total=hit.size,hit=hit.sum(),submitted=valid.sum(),paid=cost.sum(),overrun=(status==1).sum()))
   if k in ('pre','rev','submit'):
    for j,g in enumerate(GS):
     sel=np.arange(len(rows))//6%5==j;pre=[words.index(v)for v in prefix(g,k=='rev')]
     assert (ops[:,sel,:len(pre)]==pre).all()
     if k=='submit':assert (ops[:,sel,len(pre)]==[words.index(RED[q[1]-1])for q,_,_ in rows if q[0]==g]).all()
   if k=='new':
    d=details(a,i);assert np.array_equal(status,d['fail'])and np.array_equal(hit,d['hit'])
    assert not np.any((ops>=5)&(ops<10))
    bits=np.unpackbits(d['bits'],axis=-1).reshape(7,-1,5,8)
    accepted=np.arange(128)<(steps-(status==1))[...,None]
    uses=np.stack([((ops==j)&accepted).any(-1)for j in range(5)],-1)
    assert np.array_equal(bits,uses[...,None]&(np.arange(8)<sizes[:,None])[:,None,:])
    key=[];required=[]
    for j,(q,w,_)in enumerate(rows):
     fields=[b for u,v in zip(w,rows[j^1][1])for b,(x,y)in enumerate(zip(u,v))if x!=y]
     key.append(uses[:,j,:][:,[{0:0,2:1,5:2}[b]for b in fields]].all(1))
     required.append(uses[:,j,:][:,{6:[2,4],8:[0,1,2,4],18:[1,2,4]}[q[0]]].all(1))
    assert np.array_equal(np.array(key).T,d['key'])and np.array_equal(np.array(required).T,d['required'])
   if k not in ('new','old'):continue
   four=hit[:,0::4]&hit[:,1::4]&hit[:,2::4]&hit[:,3::4]
   legal=valid.reshape(7,2048,4).sum(2)==4
   if i==0:
    if k=='new':u=four
    else:v=four
   old=u if k=='new'else v
   for sub,left,right in [('all',0,2048)]+([('first32',0,32),('rest',32,2048)]if k=='old'else []):
    idx=np.s_[:,left:right]
    b,h=old[idx],four[idx];cnt=np.bincount((b*2+h).ravel(),minlength=4)
    lostlegal=(b&~h&legal[idx]).sum()
    if k=='old' and sub=='first32'and i==1:
     lo,hi=dict(DV=(81,104),DH=(78,114),CV=(35,46),CH=(34,38))[a];assert lo<=lostlegal<=hi
    cases.append(dict(arm=a,panel=k,stage=s,subset=sub,base=b.sum(),current=h.sum(),both_wrong=cnt[0],gained=cnt[1],lost=cnt[2],kept=cnt[3],lost_legal=lostlegal))
 table('payment-'+a,out);table('independent-'+a,cases)
if __name__=='__main__':
 check();kind=sys.argv[1];a=sys.argv[-1]
 with job(kind+'-'+a):
  if kind=='labels':labels()
  else:dict(cold=cold,record=record)[kind](a)
