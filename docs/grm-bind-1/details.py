"""Secondary readouts. Repeated views and overlapping slices never create independent units."""
from judge import *
from learn import readfit,supports
from arithmetic import signature,optimize4,canonical
from scalar import geometry
def counters(e):
 return dict(hit=int(e.sum()),n=e.size,rate=float(e.mean())if e.size else 'NA')
def pre(l):
 return {tuple(s)for s,c,v in readfit(SEEDS[0])['index'][f'{l}-0']['prefix']}
@lru_cache(None)
def groups(panel):
 rows=earned(panel);q=np.array([r[0]for r in rows])
 s=[signature(p)for p,w,y in rows]
 tags={}
 if panel.startswith(('retro','dev')):
  level=int(panel[-1])
  prior=pre(level);goals={k[0]for k in prior}
  typ=np.array([0 if v in prior else (1 if v[0]in goals else 2)for v in s])
  for i,t in enumerate(('old','recombined','new')):tags[t]=typ==i
  if level==0:tags['exact_numeric']=np.isin(q[:,0],[0,3,4])
  if level==4:tags['order_matters']=np.array([a[0]==12 and y!=optimize4(w,a[5],False)for a,w,y in rows])
  if level==5:
   for g in (13,14):
    for name,cond in [('fraction',lambda y:y!='infeasible'and Fraction(y).denominator!=1),('infeasible',lambda y:y=='infeasible'),('zero',lambda y:y==0),('one',lambda y:y==1),('other_int',lambda y:y not in (0,1,'infeasible')and Fraction(y).denominator==1)]:
     tags[f'{g}_{name}']=np.array([p[0]==g and cond(y)for p,w,y in rows])
 for g in np.unique(q[:,0]):tags['g'+str(g)]=q[:,0]==g
 for a in sorted(set(s)):tags['sig_'+'_'.join(map(str,a))]=np.array([i==a for i in s])
 if panel in TRANSFER+['primary','prior']:
  full={tuple(t)for t,c,n in readfit(SEEDS[0])['index']['5-16384']['prefix']}
  tags['unseen_extrema']=np.array([a not in full and a[0]in (5,6,7,8,9,18)and a[1] in (1,2) for a in s])
 if panel.startswith('high'):
  tags['small']=np.arange(len(rows))%4==0
  tags['usual']=~tags['small']
  for x in [-1,0,1,'other']:
   tags['y_'+str(x)]=np.array([y==x if x!='other'else y not in (-1,0,1)for p,w,y in rows])
 return tags
def meter(zs,take=None):
 c=np.stack([p['cost']for p in zs]);a=np.stack([p['status']for p in zs])
 if take is not None:c=c[:,take];a=a[:,take]
 v=c.reshape(-1,9).sum(0)
 return dict(reads=v[0],calc=v[1],elements=v[2],thinks=v[3],steps=v[4],read_unique=v[7],reads_again=v[0]-v[7],vm_return=(c[...,5]==1).sum(),direct=(c[...,5]==2).sum(),failed=(a!=0).sum(),**{f'e{i}':(a==i).sum()for i in range(1,11)})
def expanded(panel,zs):
 rows=earned(panel)
 q=np.array([[p[0],len(w),int(p[7]>0)]for p,w,y in rows])
 totals=Counter()
 for z in zs:
  a=z['ops'];last=z['cost'][:,4]-1
  for op in (42,24,43,44,45):
   i,j=np.nonzero(a==op)
   ok=~((last[i]==j)&(z['status'][i]!=0))
   for cond in (True,False):
    if (cond==ok).any():
     terms,counts=np.unique(q[i[cond==ok]],axis=0,return_counts=True)
     for (g,n,d),ct in zip(terms,counts):totals[int(g),int(n),int(d),op,cond]+=int(ct)
 for (g,n,d,op,done),count in totals.items():
  h,p,w=geometry(n,d)
  per=len(p)if done else 0
  yield dict(g=g,entities=n,pair=d,op=B.OPS[op],completed=int(done),calls=count,hands=len(h)*count*done,plans=per*count,matrix_units=count*per*({42:n,24:n*n}.get(op,1)),output_units=count*(per if op in(42,24)else (len(h) if op==43 else sum(n-(1 if op==44 else 2)not in t for t in h))*done))
def gates(learning):
 rows=[];milestones=[]
 for m in NN+SYM:
  for l in range(6):
   d={r['dose']:r for r in learning if r['arm']==m and r['level']==l}
   if m in NN:
    for r in readtab('old-training'):
     if r['arm']==m and int(r['level'])==l:
      u=int(r['u']);a=float(r['rate']);lo=float(r['min_class'])
      if u in d:assert a==d[u]['rate'] and lo==d[u]['min_class']
      else:d[u]=dict(arm=m,level=l,dose=u,source='log',rate=a,min_class=lo)
   threshold=GATE[l]
   items=[]
   for u,z in sorted(d.items()):
    y=threshold is not None and z['rate']>=threshold and z['min_class']>=threshold-.02
    rows.append(dict(**z,meets=int(y)if threshold else 'NA'))
    items.append((u,y))
   first=next((u for u,v in items if v),None)
   two=next((w for (u,v),(w,t)in zip(items,items[1:])if v and t),None)
   hold=next((u for j,(u,v)in enumerate(items)if all(w for _,w in items[j:])),None)
   milestones.append(dict(arm=m,level=l,bar=threshold,first=first if first!=None else 'NA',two=two if two!=None else 'NA',through_end=hold if hold!=None else 'NA',first_stayed='NA' if first==None else int(hold==first),last=items[-1][0]))
 table('learning',rows);table('gates',milestones)
def distinct():
 z=readtab('training');result=[]
 for arm in SYM:
  seen=Counter()
  for level,n in sorted({(int(a['topic']),int(a['dose'])) for a in z if a['regular']=='1'}):
   t=[a for a in z if a['arm']==arm and int(a['topic'])==level and int(a['dose'])==n]
   assert len(t)==7
   a={k:sum(int(q[k])for q in t) for k in ['roots','labels','reconstructed','conflicts','exceptions','stored']}
   seen.update({k:a[k]for k in ('roots','labels')})
   result.append(dict(arm=arm,level=level,dose=n,functions=len(set(v['function']for v in t)),blobs=len(set(v['model']for v in t)),programs_min=min(int(v['canonical'])for v in t),programs_max=max(int(v['canonical'])for v in t),seconds=sum(float(v['seconds'])for v in t),**a,total_prefix_rows=seen['roots'],total_prefix_ops=seen['labels']))
 table('functions',result)
def compile_tables():
 start=time.perf_counter();points=[];byseed=[];cuts=[];gains=[];work=[];learn=[];new=[];high=[]
 samples=defaultdict(list)
 for v in readtab('first'):samples[int(v['level']),int(v['n'])].append((SEEDS.index(int(v['seed'])),int(v['g'])))
 for kind in (*NN,'symbol'):
  sym=kind=='symbol';roster=routing(kind)
  for i,spec in enumerate(workloads(sym)):
   panel,l,u,k,effect=spec;prefix=panel.startswith('dev')
   last=TRAIN[l]if sym and l<6 else STEPS[l] if l<6 else u
   grids=DOSES if sym else (0,256,512,1024)
   extra=prefix and u not in grids and u!=last
   tags=groups(panel)
   for m,hit,zs in bundle(kind,spec,roster,True):
    key=dict(arm=m,panel=panel,level=l,dose=u,budget=k,input=effect)
    if prefix and sym:
     for j,g in samples[l,u]:
      a=tags['g'+str(g)]
      new.append(dict(**key,seed=SEEDS[j],g=g,**counters(hit[j,a])))
    if extra:continue
    point=dict(**key,**counters(hit),**meter(zs))
    points.append(point)
    for j,s in enumerate(SEEDS):byseed.append(dict(**key,seed=s,**counters(hit[j]),**meter([zs[j]])))
    if prefix:learn.append(dict(arm=m,level=l,dose=u,source='rerun',rate=hit.mean(),min_class=min(hit[:,a].mean()for p,a in tags.items()if p.startswith('g'))))
    if effect=='clean'and k==64:
     for label,a in tags.items():
      cuts.append(dict(**key,part=label,**counters(hit[:,a])))
    if (prefix and l in (4,5)and u==last)or panel.startswith('high'):
     work.extend(dict(**key,**v) for v in expanded(panel,zs))
    if panel.startswith('high'):
     examples=[tuple(c)for _,c in supports(int(panel[4:]))];exact=canon=used=0
     for z in zs:
      # Count observed complete returns, including any correct replay by chance.
      for path,status in zip(z['ops'].tolist(),z['status'].tolist()):
       seq=tuple(a for a in path if a>=0)
       if not status:
        exact+=seq in examples[:u if l>5 else 4]
        canon+=canonical(seq)==canonical(examples[0])
       used+=len(seq)
     high.append(dict(**key,support=u if l>5 else 0,**counters(hit),exact=exact,canonical=canon,all_provable=hit.size,steps=used,paid=point['reads']))
    if panel.startswith('retro')and (l!=int(panel[-1]) or u in (0,last)):
     gains.append(dict(arm=m,course=int(panel[-1]),moment='post'if l!=int(panel[-1])else 'pre'if u==0 else 'end',**counters(hit)))
     if u==last and l==5 and panel=='retro5':gains.append(dict(arm=m,course=5,moment='post',**counters(hit)))
   if (i+1)%40==0:progress('profile-'+kind,i+1,len(roster),time.perf_counter()-start,'details.py')
  progress('profile-'+kind,len(roster),len(roster),time.perf_counter()-start,'details.py')
 assert len(new)==112*5 and len(gains)==126
 assert next(r['hit']for r in gains if r['arm']=='DV'and r['course']==3 and r['moment']=='pre')==634
 gates(learn);distinct()
 for k,rows in [('points',points),('by-seed',byseed),('slices',cuts),('retro',gains),('first-demo',new),('higher',high),('tool-work',work)]:table(k,rows)
if __name__=='__main__':
 with job('profile'):compile_tables()
