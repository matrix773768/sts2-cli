"""Registered user amendment. Selection uses donor membership, task timing and fixed coordinates only."""
from pobase import *
from collections import defaultdict,Counter
import deepcase as dc, deepwork as core, deepdev as dev, deepnative as nd, deepreview as rr, poentry, polab, gc
CELLS=[str(a)+'.'+t for a in (1,2) for t in ('Weak','Normal','Elite','Boss')]
def draw(*a):return nd.coord('v2',*a)
def extra(i):
 gc.disable()
 r,a,b=core.supplier('root',i);t=r['ticket']['pick']
 if not t:return []
 z=a['world'];groups=defaultdict(list)
 for j,f in enumerate(z['settled']):
  for k,d in enumerate(z['search_log']):
   offset=d['step']-f['entry_step']
   if 0<=offset<len(f['actions']) and [j,k,offset]!=t:groups[j].append([j,k,offset])
 rng=random.Random(draw('extra',i,r['seed']));ans=[]
 same=groups.pop(t[0],[])
 if same:ans.append([i,rng.choice(same)])
 if groups:
  other=groups[rng.choice(sorted(groups))]
  ans.extend([i,p]for p in rng.sample(other,min(2,len(other))))
 return ans
def rooms(i):
 gc.disable()
 r=rr.lookup('supplyfight',i);d=r['donor']
 assert d==('P' if i%2==0 else'L')and r['status']=='ok'
 a=rr.armfile('supplyfight',r['arms'][d]);z=a['world'];n=len(z['settled'])
 assert a['verified']and a['verification']=='FULL'and r['ticket']['n']==n and a['seed']==r['seed']
 loss=int(a['status']=='Death');tags=[]
 for j,f in enumerate(z['settled']):
  e=poentry.encounter(a,j);tag=str(e['act'])+'.'+e['room']
  assert bool(f['win'])==(j<n-loss),(i,j,tag,a['status'])
  tags.append(tag)
 return dict(i=i,seed=r['seed'],donor=d,reached=n,kept=n-loss,lost=loss,rooms=tags,stepCap=int(a['status']=='ActionLimit'))
def panel(rows):
 counts={};chosen=[];depths=Counter()
 for t in CELLS:
  arms={}
  for d in ('P','L'):
   units=[]
   for a in rows:
    if a['donor']!=d:continue
    i=a['i'];idx=[j for j,x in enumerate(a['rooms'][:a['kept']])if x==t]
    idx.sort(key=lambda j:draw('slot',t,i,j))
    units.extend((rank,draw('owner',i),i,j)for rank,j in enumerate(idx))
   arms[d]=[[i,j]for rank,order,i,j in sorted(units)]
  cp=min(len(arms['P']),max(64,128-len(arms['L'])))
  cl=min(len(arms['L']),128-cp)
  counts[t]=dict(P=len(arms['P']),L=len(arms['L']),selectedP=cp,selectedL=cl)
  for d,n in [('P',cp),('L',cl)]:
   for rank,(i,j)in enumerate(arms[d][:n]):chosen.append((rank,t,d,i,j))
 m=[[i,j]for rank,t,d,i,j in sorted(chosen)]
 assert len(set(map(tuple,m)))==len(m)
 return m,counts
def plan():
 spec=dc.current()
 assert not any((Q/'runs'/name).exists()for name in ('more','value','fight','risk'))
 ids=sorted(range(384),key=lambda i:draw('multi',i))[:96]
 with ProcessPoolExecutor(5)as pool:
  addon=[v for group in pool.map(extra,ids)for v in group]
  rows=list(pool.map(rooms,range(384)))
 m,counts=panel(rows)
 excluded=Counter(t for a in rows for t in a['rooms'][:a['kept']] if t not in CELLS)
 assert sum(r['reached']for r in rows)==4881 and sum(r['lost']for r in rows)==242
 marks={}
 for name,data in [('all-eligible',rows),('fight-map',m),('root-extra',addon)]:
  marks[name]=put(Q/(name+'.gz'),data)
  assert marks[name]==put(X/(name+'.gz'),data)
 z=dict(at=now(),deadline=dc.LIMIT,reason='user amendment after partial M matrix, before any independent continuations or takeover. Earlier all-entrance proposal superseded. No research outcome-based sampling. No natural evaluation.',
  parent=fh(Q/'effective.json'),script=fh(HERE/'deepcase.py'),revision=fh(HERE/'deepstrata.py'),maximum=384,entries=len(m),nonstandard=excluded,counts=counts,donors=len(set(i for i,j in m)),baseline=384,more=len(addon),roots=384+len(addon),K=8,request=128,groups=ids,
  rootDesign='Keep original uniform selections. For 96 hashed original donors add one other decision in same encounter, and up to two from one uniformly drawn different encounter. All decisions without replacement. No survival filter for decision roots.',
  order='Excluding only terminal donor losses. Per act/room: up to 64 per donor policy, supplement up to 128 if scarce. One random entry per donor before repeats with shared random donor order. Sorted by rank then stratum and policy. No new donors.',
  statistic='Equal donor means (within P/L with fixed 1/2 share for battles), plus equal-entry net loss and cell means. Resample original starts jointly for all arms and child observations. Bias conditional on donor survival.',
  admission='All indexed. Report unresolved separately. Revisions never change core policies, causal keys or priors.',
  eligibility=marks['all-eligible'],map=marks['fight-map'],extra=marks['root-extra'],sequence=['supplyroot','supplyfight','root','more','value','fight','risk'])
 assert put(Q/'battle-order.json',z)==put(X/'battle-order.json',z)
 print('v2',z['roots'],len(m),z['donors'],counts)
@lru_cache(1)
def order():return read(Q/'battle-order.json')
@lru_cache(1)
def extension():return read(Q/'root-extra.gz')
def locate(i):return ('root',i,i) if i<384 else ('more',i-384,extension()[i-384][0])
def readroot(i):
 tag,unit,anc=locate(i)
 return tag,anc,rr.lookup(tag,unit)
original=core.supplier
def globalSupplier(i):
 label,k,anc=locate(i)
 r,a,b=original('root',anc)
 if label=='root':return r,a,b
 t=extension()[k][1]
 r=dict(r,ticket=dict(r['ticket'],pick=t))
 return r,a,poentry.encounter(a,t[0])
def more(i):
 core.supplier=lambda role,unit:globalSupplier(384+unit)
 try:return core.production([i,'root','root',{},rr.lock()['reserve']['root']])
 finally:core.supplier=original
def fresh(i,role,args,res):
 tag,anc,record=readroot(i)
 if record['status']!='ok':return dict(i=i,ancestor=anc,arms={},status='absent')
 r,a,b=globalSupplier(i)
 y=rr.armfile(tag,record['arms']['matrix']);x=y['x'];w=y['a']['world'];at=x['step'];tape=w['tape'][:at]
 assert b['hash']==record['entry']and x['public']==record['pub']
 rows=core.lanes(i,b,tape,w['depth']['obs'][at],x['choice'],[m['path']for m in x['book']['pool']],order()['K'],'evaluation',res)
 return dict(i=i,ancestor=anc,role=role,arms=rows,status='ok',seed=r['seed'],entry=b['hash'])
def value(i):
 old=core.value;core.value=fresh
 try:return core.production([i,'value','root',{},rr.lock()['reserve']['value']])
 finally:core.value=old
def run(label,*args):
 if label=='plan':return plan()
 spec=dc.current();z=order()
 assert fh(Q/'battle-order.json')==fh(X/'battle-order.json') and z['revision']==fh(HERE/'deepstrata.py')and z['script']==fh(HERE/'deepcase.py')and z['parent']==fh(X/'effective.json')
 assert z['map']==fh(Q/'fight-map.gz')and z['extra']==fh(Q/'root-extra.gz')and z['eligibility']==fh(Q/'all-eligible.gz')
 assert (Q/'runs'/z['sequence'][z['sequence'].index(label)-1]/'done.json').is_file()
 if label=='risk':return dc.run('risk')
 res=spec['reserve']['root' if label=='more'else label]
 n,fn={'more':(z['more'],more),'value':(z['roots'],value),'fight':(z['entries'],dc.entry)}[label]
 dev.loop(label,'d1',list(range(n)),fn,8,label=='value','runs',res)
 assert len(list((Q/'runs'/label/'index').glob('*.gz')))==n
 if label=='fight':
  done=dict(at=now(),n=z['donors'],total=n,ordered=n,recorded=n,safety=1320,reason='full revised stratified panel')
  assert put(Q/'complete-fight.json',done)==put(X/'complete-fight.json',done)
