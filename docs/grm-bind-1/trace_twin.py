"""Post-score only. Structural diagnostics do not set an action and never enter the VM."""
from judge import *
import itertools
from arithmetic import signature,canonical
# Monomials of the independent primary reference, used only as sufficient certificates.
TARGET={6:((2,4),),8:((0,1),(2,4)),18:((1,2,4),)}
def poly(a,b,x):
 if a is None or b is None:return None
 if x==16 and len(a)+len(b)<=4:return tuple(sorted(a+b))
 if x==17 and len(a)*len(b)<=4 and max(map(len,a))+max(map(len,b))<=6:
  return tuple(sorted(tuple(sorted(v+w))for v in a for w in b))
@lru_cache(None)
def structure(code,g,r):
 stack=[];seen=set();duplicate=0
 # hash-cons nodes to keep repeated dup operations bounded
 index={}
 def draw(z):return index.setdefault(z,len(index))
 def add(t):
  nonlocal duplicate
  if t[0] in seen:duplicate+=1
  seen.add(t[0]);stack.append(t)
 for x in code:
  if x==46:break
  if x in (47,41):continue
  if x<=9 or x==38:stack.append((draw((x,)),((x,),)if x<=4 else None,-1,None))
  elif not stack or len(stack)<2 and (16<=x<=24 or x==40):break
  elif x==39:stack.append(stack[-1])
  elif x==40:stack[-1],stack[-2]=stack[-2],stack[-1]
  elif 16<=x<=24:
   b=stack.pop();a=stack.pop()
   add((draw((x,a[0],b[0])),poly(a[1],b[1],x),-1,None))
  else:
   a=stack.pop()
   add((draw((x,a[0])),None,x if 10<=x<=15 else -1,a[1] if 10<=x<=15 else None))
 if not code or code[-1]!=46 or not stack:return False,False,False,duplicate
 _,_,red,body=stack[-1]
 return red==r+9 and body==TARGET[g],red!=r+9,red>=0 and body!=TARGET[g],duplicate
def status(code,err):
 if not code:return 'abstain'
 if err:return 'failure'
 return 'head' if code[-1]==47 else 'stack'
def aggregate_errors(rows,hit,zs,slots,swapped):
 stats=Counter();whole=[];enough=[];before=[];outcomes=Counter()
 for a,z in zip(hit,zs):
  cert=[];complete=[];output=[]
  for i,(ops,b,c,used,pred) in enumerate(zip(z['ops'].tolist(),z['status'].tolist(),z['cost'].tolist(),z['used'].tolist(),z['answer'].tolist(),strict=True)):
   q,w,y=rows[i];g,r=q[:2]
   code=tuple(ops[:c[4]])
   certifiable,wrong_red,wrong_attr,repeats=structure(code,g,r)
   valid=not b;cert.append(certifiable and valid)
   if cert[-1]:
    # A certificate computes the current world. The separate swap test scores it against the original world.
    assert bool(a[i])==(not swapped or i%4>=2)
   focus=b==1 and code and 5<=code[-1]<=9 and q[2]<0
   req=set(itertools.chain.from_iterable(TARGET[g]))
   need=sum(1<<(7-j) for j in range(len(w)))
   lack=any((used[t]&need)!=need for t in req)
   ix=i//4;slot=slots[ix][(i%4)//2]
   signal=[(0,),(1,),(2,),(0,1,2)][ix%4]
   blind=any(not (used[t]&(128>>slot)) for t in signal)
   complete.append(not lack)
   key='verified_swapped' if cert[-1] and not a[i] else 'verified'if cert[-1]else 'number_only'if a[i]else 'abstain'if not code else 'budget'if b==1 and not focus else 'timeout'if b in (9,10)else 'invalid'if b else 'direct'if code[-1]==47 else 'reduction'if wrong_red else 'attribute'if wrong_attr else 'other'
   output.append(key)
   stats.update(dict(rows=1,right=int(a[i]),abstain=int(not code),timeout=int(bool(code)and b in (9,10)),illegal=int(b in (2,3,4,5,6,7,8)or focus),bad_focus=int(focus),over=int(b==1 and not focus),missing=int(lack),changed_not_read=int(i%4<2 and blind),wrong_reduction=int(wrong_red and valid),wrong_attribute=int(wrong_attr and valid),noncert_right=int(a[i]and not cert[-1]),certified=int(cert[-1]),again=c[0]-c[7],repeat_steps=repeats,repeat_rows=int(repeats>0),paid=c[0],steps=c[4]))
  outcomes.update(output);whole.append(cert);enough.append(complete)
  before.append(np.array(output))
 a4=hit.reshape(7,-1,4).all(2);e4=np.array(whole).reshape(7,-1,4).all(2);r4=np.array(enough).reshape(7,-1,4).all(2)
 return dict(**stats,ancestors=a4.size,perfect=a4.sum(),cert4=e4.sum(),full_read4=r4.sum(),perfect_missing4=(a4&~r4).sum(),changed_pair=hit[:,::4].__and__(hit[:,1::4]).sum(),stable_pair=(hit[:,2::4]&hit[:,3::4]).sum()),outcomes,np.stack(before)
def changes(old,new):
 stats=Counter()
 for (u,c),(v,d) in zip(old,new,strict=True):
  # u,v tuples are annotated operations and inferred components. c,d are (status,answer,hit).
  if u is not None:
   keys=['submitted','path','sig','seen','word','control','miss','exception']
   flags={k:int(i!=j)for k,i,j in zip(keys,u,v,strict=True)}
   flags['fallback']=int((u[6]or v[6])and (u[6]!=v[6]or u[5]!=v[5])) if (u[6]or v[6])else 0
  else:flags={}
  for j,(a,b)in enumerate(zip(c,d,strict=True)):
   z=(a[0],a[1])!=(b[0],b[1])
   success=(a[2],b[2])
   stats.update(dict(n=1,output_changed=int(z),lost=int(success==(True,False)),gained=int(success==(False,True)),oper_changed=int(a[3]!=b[3]),failure_transition=int(a[0]!=b[0]),failure_either=int(bool(a[0]or b[0]))))
   if z:
    assert u is None or flags['submitted']
    stats.update({'changed_'+p:ct for p,ct in flags.items()})
    stats.update({'changed_with_failure':int(bool(a[0]or b[0])),'changed_after_op_switch':int(a[3]!=b[3])})
 return stats
def analyze():
 codecheck('analysis-lock');codecheck('twin-lock')
 path=D/'draws.gz';assert fh(path)==js('history.json')['path']
 old=unpack(path);slots=unpack(D/'vault/slots.gz')
 assert fh(D/'vault/slots.gz')==js('issued.json')['slots']
 routes=[];errors=[];types=[];delta=[];cases=[];switches=[];proof=[]
 start=time.perf_counter();cache={};twins={};main=earned('primary')
 for kind in (*NN,'symbol'):
  sym=kind=='symbol';roster=routing(kind)
  specs=[s for s in workloads(sym)if not s[0].startswith('dev')]
  for pos,spec in enumerate(specs):
   name,l,u,k,e=spec
   book=committed(spec)if sym else None
   rows=earned(name);ss=[signature(q)for q,w,y in rows]
   groups=sorted(set(ss));idx={v:j for j,v in enumerate(groups)};ids=[idx[v]for v in ss]
   for m,hit,zs in bundle(kind,spec,roster,True):
    head=dict(arm=m,panel=name,level=l,dose=u,budget=k,input=e)
    stage=None
    if name=='primary':
     stage=1 if l==3 and u==256 else {2:0,3:2,4:3,5:4}[l]
     summary,outcomes,labels=aggregate_errors(main,hit,zs,slots,e=="twin")
     errors.append(dict(**head,stage=stage,**summary))
     for cause,num in outcomes.items():types.append(dict(**head,stage=stage,reason=cause,n=num))
     if k==64 and stage==4:
      if e=='clean':pass
      else:
       # The swapped rows are also present in the clean sheet. Predicate loops must match.
       same=[i^1 for i in range(len(rows))]
       t,clean=twins[m]
       for a,b in zip(clean,zs):
        for field in a:assert np.array_equal(a[field][same],b[field]),(m,field)
       for h,sl in [('changing',np.arange(len(rows))%4<2),('stable',np.arange(len(rows))%4>=2)]:
        A=t[:,sl];C=hit[:,sl]
        flips=sum(np.sum((a['answer'][sl]!=b['answer'][sl])|(a['status'][sl]!=b['status'][sl]))for a,b in zip(clean,zs))
        proof.append(dict(arm=m,pair=h,n=A.size,score=A.sum(),replaced=C.sum(),flip=flips,lost=(A&~C).sum(),gained=(C&~A).sum()))
    classes=Counter();matched=Counter();last=[]
    for j,z in enumerate(zs):
     programs=[tuple(r[:w])for r,w in zip(z['ops'].tolist(),z['cost'][:,4].tolist())]
     statuses=z['status'].tolist();pred=z['answer'].tolist();got=hit[j].tolist()
     if sym:
      items=book['answers'][m][j]
      if k==64 and e=='clean' and stage!=None:
       for a,item in zip(groups,items):cases.append(dict(**head,stage=stage,seed=SEEDS[j],g=a[0],r=a[1],program=' '.join(B.OPS[p]for p in item[0]),path=item[1],signature_seen=item[2],canonical_seen=item[3],word=raw(item[4]).decode(),control=raw(item[5]).decode(),miss=raw(item[6]).decode(),exception=raw(item[7]).decode()))
     else:
      history=old[f'{m}-{l}-{u}'][j]
      sigseen={tuple(x)for x,y in history['drawn']}
      taught={tuple(c)for s,c in history['instruction']}
     for i,code in enumerate(programs):
      if sym:
       q=items[ids[i]]
       group=(q[1],q[2],q[3])
      else:group=(status(code,statuses[i]),int(ss[i]in sigseen),int(canonical(code)in taught and statuses[i]==0))
      classes[group]+=1
      if got[i]:matched[group]+=1
     if name=='primary' and k==64 and e=='clean':
      for g in range(len(groups)):
       subset=[(a,b,c,d)for i,(a,b,c,d)in enumerate(zip(statuses,pred,got,programs))if ids[i]==g]
       last.append((items[g]if sym else None,subset))
    if last:
     if stage:
      prev=cache[m];stats=changes(prev,last)
      assert stats['n']==8192*7
      delta.append(dict(arm=m,start=stage-1,end=stage,**stats))
      for n,((v,a),(w,b)) in enumerate(zip(prev,last)):
       info=changes([(v,a)],[(w,b)])
       switches.append(dict(arm=m,start=stage-1,end=stage,seed=SEEDS[n//len(groups)],g=groups[n%len(groups)][0],r=groups[n%len(groups)][1],**info))
     cache[m]=last
    for (path,sg,seen),num in classes.items():routes.append(dict(**head,path=path,sig=sg,program=seen,n=num,hit=matched[path,sg,seen]))
    if stage==4 and k==64 and e=='clean':
     twins[m]=(hit,zs)
   if (pos+1)%20==0 or pos+1==len(specs):progress('trace-'+kind,pos+1,len(specs),time.perf_counter()-start,'trace_twin.py')
 for k,t in [('routes',routes),('errors',errors),('outcomes',types),('switches',delta),('switch-detail',switches),('provenance',cases),('twins',proof)]:table(k,t)
if __name__=='__main__':
 with job('trace-diagnostics'):analyze()
