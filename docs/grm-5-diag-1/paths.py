"""Trace replay on new primary only. The key access mask is recomputed a second time in validate.py."""
from analysis import *
def truth(rows):
 m=np.zeros((len(rows),8));need=np.zeros((len(rows),5,8),bool);crit=need.copy()
 for j,(q,w,y) in enumerate(rows):
  m[j,:len(w)]=reference(q,w)[0]
  changed,=[k for k,(a,b)in enumerate(zip(w,rows[j^1][1]))if a!=b]
  need[j,{6:[2,4],8:[0,1,2,4],18:[1,2,4]}[q[0]],:len(w)]=True
  crit[j,([0],[1],[2],[0,1,2])[j//4%4],changed]=True
 return m,need,crit
def split_fault(hit,fail,end,proof_found,red,wrong,operand,missing):
 # Capture only the final scalar dependency when it is witnessed immediately before the return.
 return classify(hit,fail,end,proof_found,None,red,wrong,missing,operand)
def trace(m,data,refs,z,base):
 col,need,crit=refs
 pieces=[]
 for off in range(0,len(col),512):
  r=np.arange(off,min(off+512,len(col)));idx=np.tile(r,7);num=len(idx);a=np.arange(num)
  v=m.VM(*data.take(idx),64)
  y=data.y[idx];valid=data.real[idx]
  target=np.where(v.q[:,0]==8,8,np.where(v.q[:,0]==6,6,18));want=np.where(v.q[:,1]==1,m.OP['max'],m.OP['min'])
  paths=z['ops'][:,r].reshape(num,128);ans=z['answer'][:,r].ravel()
  hit=z['hit'][:,r].ravel();fail=z['status'][:,r].ravel()
  first=np.full(num,-1,np.int16);numeric=first.copy();red=first.copy();nextop=first.copy()
  terminal=first.copy();byvalue=first.copy();wrong=np.zeros(num,bool);operand=wrong.copy()
  length=(paths>=0).sum(1);end=paths[a,length-1]
  before=base['ops'][:,r].reshape(num,128);different=paths!=before;div=np.where(different.any(1),different.argmax(1),-1)
  st=np.zeros((num,10),np.int16)
  # Enumerate all possible products of the four primitive columns up to degree three. Preserve equivalent operand orders.
  names=['','A','D','R','','B'];lut={'A':1,'D':2,'R':3,'B':5,'BR':6,'AD':7,'AD+BR':8,'BD':9,'DR':10,'BDR':18}
  matrix=np.zeros((19,19),np.int16)
  for b,i in lut.items():
   for c,j in lut.items():matrix[i,j]=lut.get(combine('*',b,c),0)
  same=np.zeros(num,bool)
  for t in range(length.max()):
   code=paths[:,t].astype(int);live=code>=0;assert np.array_equal(live,~v.done)
   sp=v.sp.copy();top=st[a,sp];bot=st[a,np.maximum(sp-1,0)]
   atcol=(top==target)&live
   simple=np.isin(code,[m.OP[k]for k in RED])
   finish=(t==length-2)&(end==m.END)&(fail==0)&~hit
   # An immediate final reduction on a verified but wrong column. Do not infer a causal upstream step.
   j=np.flatnonzero(finish&simple)
   if j.size:
    old=v.st[j,sp[j]]
    full=((old[:,:8]!=m.MISSING)==valid[j]).all(1)&(old[:,8:]==m.MISSING).all(1)
    unequal=(((old[:,:8]!=col[idx[j]])&valid[j]).any(1))
    operand[j]=full&unequal&(code[j]==want[j])
    wrong[j]=atcol[j]&(code[j]!=want[j])
   v.step(code,ans,np.zeros(num))
   if t>=16:v.error(np.flatnonzero((v.last==m.OP['think'])&(v.prev==v.last)&~v.done),10)
   ongoing=live&~v.done
   # symbolic type for top after instruction
   sym=np.zeros(num,np.int16)
   read=ongoing&(code<5);sym[read]=np.array([1,2,3,0,5],np.int16)[code[read]]
   mul=ongoing&(code==m.OP['*']);sym[mul]=matrix[bot[mul],top[mul]]
   add=ongoing&(code==m.OP['+'])&(((bot==7)&(top==6))|((bot==6)&(top==7)));sym[add]=8
   keep=ongoing&np.isin(code,[m.OP['dup'],m.OP['think']]);sym[keep]=top[keep]
   swap=ongoing&(code==m.OP['swap']);sym[swap]=bot[swap];st[a[swap],sp[swap]-1]=top[swap]
   st[a[ongoing],v.sp[ongoing]]=sym[ongoing]
   k=np.flatnonzero(ongoing)
   if not len(k):continue
   values=v.st[k,v.sp[k]]
   match=((values[:,:8]==np.where(valid[k],col[idx[k]],m.MISSING)).all(1))&(values[:,8:]==m.MISSING).all(1)
   assert not np.any((sym[k]==target[k])&~match)
   numcols=k[match];numeric[numcols[numeric[numcols]<0]]=t
   donecol=(sym==target)&ongoing&(first<0)
   first[donecol]=t
   if t<127:nextop[donecol]=paths[donecol,t+1]
   rr=atcol&ongoing&(code==want)
   assert np.array_equal(v.st[a[rr],v.sp[rr],0],y[rr])
   red[rr&(red<0)]=t
   scalar=(values[:,1]==m.MISSING)&(values[:,0]==y[k])
   byvalue[k[scalar&(byvalue[k]<0)]]=t
  v.finish()
  assert np.array_equal(v.fail,fail)and np.array_equal(v.ans,ans)and np.array_equal(v.cost[:,0],z['paid'][:,r].ravel())
  required=(~need[idx]|v.used).all((1,2));key=(~crit[idx]|v.used).all((1,2))
  assert not ((first>=0)&~required).any()
  names=np.array(m.OPS)[end]
  faults=np.array([split_fault(*args)for args in zip(hit,fail,names,first>=0,red>=0,wrong,operand,~required)])
  # fault is the terminal point for observations where no earlier irrecoverable operation is established.
  proof_at=np.where(hit|(faults=='unlocated'),-1,length-1-np.isin(faults,['wrong_reduction','wrong_operand']).astype(int))
  pieces.append(dict(required=required,key=key,first=first,numeric=numeric,red=red,nextop=nextop,scalar=byvalue,terminal=end,fail=fail,hit=hit,divergence=div,fault=faults,proof_at=proof_at,length=length,bits=np.packbits(v.used.reshape(num,40),axis=1)))
 return {k:np.concatenate([q[k].reshape(7,-1,*q[k].shape[1:])for q in pieces],1)for k in pieces[0]}
def details(a,i):
 f=D/'paths'/(stem(a,i,'evidence')+'.npz')
 with np.load(f)as z:return dict(z)
def profile(a):
 check();m=machine(source,P);rows=frozen('new');data=m.Batch(rows)
 refs=truth(rows);base=arr(a,0,'new');after=arr(a,1,'new')
 lost=base['hit']&~after['hit'];lost4=np.repeat(group(base)&~group(after),4,axis=1)
 rows=[];faults=[];follows=[];paired=[];codes=[];milestones=[];types=[]
 for i,s in enumerate(STAGES):
  f=D/'paths'/(stem(a,i,'evidence')+'.npz')
  if not f.exists():
   z=trace(m,data,refs,arr(a,i,'new'),base)
   buf=io.BytesIO();np.savez_compressed(buf,**z);put(f,buf.getvalue())
  z=details(a,i);hit=z['hit'];st=z['fail'];sym=z['first']>=0;op=np.array(m.OPS+['none'])[z['nextop']]
  assert np.array_equal(hit,arr(a,i,'new')['hit'])
  for name,mask in [('all',np.ones_like(hit)),('lost',lost),('lost_group_rows',lost4)]:
   for cell in range(-1,8):
    use=mask if cell==-1 else mask&(np.arange(8192)//4%8==cell)
    def count(c):return (c&use).sum()
    meta=dict(arm=a,stage=s,scope=name,cell=cell,n=use.sum())
    rows.append(dict(**meta,key=count(z['key']),all_fields=count(z['required']),column=count(sym),numeric_only=count((z['numeric']>=0)&~sym),value=count(z['scalar']>=0),reduction=count(z['red']>=0),from_column=count(sym&hit),after_reduce=count((z['red']>=0)&hit),correct=count(hit),direct=count((st==0)&(z['terminal']==m.DIR)),reference=count((st==0)&(z['terminal']==m.END)),invalid=count((st>1)&(st<9)),loop=count(st==10),over=count(st==1),no_stop=count(st==9)))
    for k,n in Counter(z['fault'][use]).items():faults.append(dict(**meta,kind=k,total=n))
    for k in np.unique(op[sym&use]):
     q=use&sym&(op==k)
     follows.append(dict(**meta,action=k,count=q.sum(),right=(q&hit).sum(),intended=(q&(op==np.where(np.arange(8192)//4%8<4,'max','min'))).sum()))
    if cell!=-1:continue
    for kind in ('proof_at','divergence','first','red'):
     for pos,n in Counter(z[kind][use]).items():milestones.append(dict(**meta,kind=kind,step=int(pos)+1 if pos>=0 else None,count=n))
    for k,n in Counter(st[use]).items():codes.append(dict(**meta,code=k,total=n))
    if i==1:
     p=details(a,0);pcol=p['first']>=0
     for label,cond in [('both',pcol&sym),('lost',pcol&~sym),('appeared',~pcol&sym),('neither',~pcol&~sym)]:
      paired.append(dict(**meta,col=label,count=count(cond),right=count(cond&hit)))
     ii,jj=np.where(use&(z['divergence']>=0));tt=z['divergence'][ii,jj]
     old=base['ops'][ii,jj,tt];new=after['ops'][ii,jj,tt]
     for (b,c),n in Counter(zip(old,new)).items():types.append(dict(**meta,old=(m.OPS+['none'])[b],new=(m.OPS+['none'])[c],count=n))
  print(now(),s,'traced',flush=True)
 for k,v in zip(('milestones','errors','after-column','status','positions','column-change','first-difference'),(rows,faults,follows,codes,milestones,paired,types)):table(k+'-'+a,v)
if __name__=='__main__':
 with job('path-'+sys.argv[1]):profile(sys.argv[1])
