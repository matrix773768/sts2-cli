"""Post-unblind audit of generation, induction and availability. Independent grammar and 769 new probes."""
from reference import *
def code(i):
 q,j,k=T[i];a,b,v=A[q]
 return (min(v,3),k)
def shifts(i,s):
 a,t,u=T[i];l,r,k=A[a];b,z,h=T[s];x,y,d=A[b]
 if code(i)!=code(s):return 9
 one=[l,r]if k!=4 else [r,l];two=[x,y]if d!=4 else [y,x]
 n=sum(k!=v for k,v in zip(one,two))
 if k<3:n=min(n,sum(k!=v for k,v in zip(one,two[::-1])))
 return (t!=z)+n
def cols(s):return set(A[T[s][0]][:2]+(T[s][1],))
def ledger(p,v,net,extra,c):
 xx=p['mx'];yy=p['my'];items=v['chainid']
 if extra:
  xx=np.concatenate([xx,p['ax']]);yy=np.concatenate([yy,p['ay']]);items=np.r_[items,v['add']]
  net=net|load(path('transition/12',c))
 freq,pairs,counts=check_lesson(xx,yy,net,items,True)
 assert set(net['real'])=={k for k,n in freq.items()if n>=2 and len(pairs[k])>=2}
 assert np.array_equal(net['votes'],[freq[k]for k in range(4200)])
 assert np.array_equal(net['contexts'],[len(pairs[k])for k in range(4200)])
 correct=set(v['source0'])|set(v['future'])
 return dict(**counts,accepted=len(net['real']),mistakes=len(set(net['real'])-correct),single=int((net['votes']==1).sum()),plausible=int((net['plausible']>0).sum()))
def audit(tag,c):
 v=load(path('private',c));p=load(path('support',c));net=load(path('model',c))
 h=set(v['hidden'])
 assert len(h)==10 and len(set(v['teach']))==200 and Counter(T[i][0]for i in v['teach'])==Counter({a:20 for a in h})
 f,ctx,counts=check_lesson(p['lx'],p['ly'],net,v['teach'])
 assert set(net['lib'])==set(f) and np.array_equal(net['frequency'],[f[i]for i in range(140)])
 rec=[dict(env=c,tag=tag,stage='binary',accepted=len(f),mistakes=len(set(f)-h),**counts)]
 rec.append(dict(env=c,tag=tag,stage='initial',**ledger(p,v,net,False,c)))
 if tag=='stream':rec.append(dict(env=c,tag=tag,stage='final',**ledger(p,v,net,True,c)))
 all_source=set(v['source0'])|set(v['future']);assert len(v['source0'])==12
 long=np.r_[v['chainid'],v['add']]
 multi=Counter(C[i][0]for i in long)
 assert set(t for t,n in multi.items()if n==5)==all_source and set(multi.values())=={1,5}
 assert sum(n==1 for n in multi.values())==(168 if tag=='stream'else 36)
 for t in all_source:
  context=[C[i][1:]for i in long if C[i][0]==t]
  assert len(set(q[0]for q in context))==len(set(q[1]for q in context))==5 and T[t][0]in h
 if tag=='stream':
  for j in range(1,13):
   blk=v['add'][16*(j-1):16*j];assert sum(C[x][0]in v['future']for x in blk)==5
   snap=load(path('transition/'+str(j),c));size=96+16*j
   e=load(path('transition/12',c))
   for k in ('big_fit','big_vote','big_offset','big_verified'):
    a=snap[k];assert np.array_equal(a,e[k][:len(a)])
   assert len(snap['big_vote'])==size
   links=defaultdict(set)
   for i in range(size):
    a,b=snap['big_offset'][i:i+2]
    if b==a+1:
     inner,u,k=C[snap['big_verified'][a]]
     links[inner].add((u,k))
   assert {k for k,s in links.items()if len(s)>=2}==set(snap['real'])
 template={(k,i)for k,tasks in [('T',v['teach']),('C',long),('T',multi.keys())]for i in tasks}
 probe=np.random.default_rng(2983019).integers(10,size=(8,769),dtype='i4')
 seen={canonical(k,i)for k,i in template};tested={evaluate(probe,k,i).tobytes()for k,i in template}
 assert set(v['teach']).isdisjoint(multi)
 assert not any(canonical('T',i)in {canonical('T',j)for j in v['teach']}for i in all_source)
 assert set(evaluate(probe,'T',i).tobytes()for i in all_source).isdisjoint(evaluate(probe,'T',j).tobytes()for j in v['teach'])
 descendants=defaultdict(list);mask=[];overlap=0
 for i,(cid,l,s,kind,par,late,age)in enumerate(zip(*(v[k]for k in ['gold','layer','origin','sub','parent','late','stage']))):
  q,b,o=shape('L',cid);a,z,k=T[q];x,y,t=A[a]
  identified=canonical('L',cid);fprint=evaluate(probe,'L',cid).tobytes()
  assert identified not in seen and fprint not in tested
  seen.add(identified);tested.add(fprint)
  if l:
   assert canonical('T',q)not in seen and evaluate(probe,'T',q).tobytes()not in tested
  if l<3:
   assert s in (v['future']if late else v['source0'])
   descendants[int(par)].append((int(l),int(s),int(b),int(o),int(age)))
   j,w,g=T[s];X0,X1,K0=A[j]
   if l==0:assert q==s and kind==0
   if l==1:
    assert (x,y,z)==(X0,X1,w)
    if kind==1:assert k!=g and t==K0
    else:assert kind==2 and k==g and t!=K0
   if l==2:assert kind in (3,4)and cols(q)-cols(s)and (shifts(q,s)==1)==(kind==3)and code(q)==code(s)
  else:
   assert s==-1 and kind==5 and a not in {T[t][0]for t in all_source}and code(q)not in {code(t)for t in all_source}
   assert all((x,y,z,k)!=(*A[T[j][0]][:2],T[j][1],T[j][2]) for j in all_source)
  alt=min((shifts(q,g)for g in all_source if g!=s),default=9)
  dist=shifts(q,s)if s>=0 else 9
  common=max(len({x,y}&cols(t))for t in all_source)
  sim=max(len({x,y}&set(A[T[t][0]][:2]))for t in all_source)
  mask.append([s in net['real'],q in net['real'],a in net['lib'],dist,alt,common,sim,sum(q in net[key]for key in ['real']),int(net['owner'][q]>=0),int(net['plausible'][q]>0)])
 for par,items in descendants.items():assert sorted(a[0]for a in items)==[0,1,2]and len({a[1:]for a in items})==1
 assert len(descendants)*4==len(v['gold'])
 for j in np.unique(v['stage']):
  s=v['stage']==j;n=int(s.sum())//4
  assert np.bincount(v['sub'][s]).tolist()==[n,n//2,n//2,n//2,n//2,n]
 return rec,np.array(mask,'i2'),dict(env=c,panel=tag,brothers=len(descendants),eligible=int(v['remote'][0]),supply_skips=int(v['remote'][1]),reject=block(path('private',c))['reject'],edits=int(net['edges']),edit_targets=int((net['owner']>=0).sum()))
def validate(tag,start=0,step=1):
 codecheck('submission');tick=time.monotonic();cases=ids(tag)[start::step];lessons=[];supply=[]
 for j,c in enumerate(cases):
  dest=path('knowledge',c);meta=D/'knowledge'/(c+'.gz')
  if not meta.exists():
   rec,mask,info=audit(tag,c);save(dest,dict(mask=mask))
   put(meta,[rec,info])
  rec,info=unpack(meta);lessons.extend(rec);supply.append(info)
  if j%3==0 or j+1==len(cases):progress('knowledge-'+tag+str(start),j+1,len(cases),tick,'knowledge.py '+' '.join(sys.argv[1:]))
 table('knowledge-'+tag+str(start),lessons);table('structure-'+tag+str(start),supply)
if __name__=='__main__':
 with job('knowledge-'+'-'.join(sys.argv[1:])):validate(sys.argv[1],*map(int,sys.argv[2:]))
