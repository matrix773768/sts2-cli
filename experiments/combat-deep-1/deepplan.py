"""Depth changes where the frozen C head is read. One session per actual native exchange."""
from pobase import *
import deepnative as nd,deepjudge as judge,polab
import statistics
def lane(b):
 return (polab.live.W if b['act']==2 else 'B40')if b['room']in ('Elite','Boss')else 'JB'
def options(a,k):
 w=a['world'];t=w['search_log'][k];j=t['step']
 obs=w['depth']['obs'][j]
 receipts=[next((v for v in rows if v['step']==j),None)for rows in (a['result']['b_receipts'],a['result']['c_receipts'],w['por']['additional'])]
 opts=t['options'];f=w['settled'][0]
 book=judge.build(t,nd.path(t,w),obs,f['room'],w['ov_fights'][0]['entry']['act'],*receipts)
 return book,opts,t,obs
def identity(b,obs,tape):
 return sig(['DEEP-public-1',b['enc'],b['act'],b['room'],b['floor'],obs,tape])
def recipe(t,obs):
 b=obs[0]
 return dict(turn=t['turn'],step=t['step'],active=sum(e['hp']>0 for e in b['enemies']),known=bool(b['top']),
  pending=b['choice']!=None,hp=b['hp'],potions=len(b['potions']),hand=len(b['hand']),energy=b['energy'],
  immediate=sum(bool(x.get('event'))and not x['prefix']for x in t['prefixes']),barriers=t['stats']['chance'],
  moves=t['stats']['steps'],legal=t['legal'],pool=t['count'])
class Unfinished(Exception):pass
class Matrix:
 def __init__(self,b,tape,history,opts,book,depth=2,J=32,save=False,alternate=False):
  self.b=b;self.tape=tape;self.history=history;self.obs=history[-1];self.opts=opts;self.book=book
  assert len(history)==len(tape)+1
  self.depth=depth;self.J=J;self.alternate=alternate
  self.public=identity(b,history,tape);self.kid=(1<<32)+nd.coord('inner-P',self.public)
  self.cells={};self.children={};self.calls=Counter();self.save=save;self.raw=[]
  self.pending=Counter()
 def cell(self,j,h):
  if (j,h) in self.cells:
   self.calls['cache']+=1;return self.cells[j,h]
  m=self.book['pool'][j];ix=m['ix'];plan=m['path']
  if ix!=None and self.opts[ix]['end'].get('terminal'):
   end=self.opts[ix]['end'];hp=end['hp'];assert hp==m['prior']
   self.calls['proved']+=1
   return dict(j=j,h=h,score=[hp]*self.depth,status='Certified',hp=hp,win=hp>0,elapsed=0.,charge={},plan=[],cs=[],tape=plan,lanes=[])
  key=nd.coord('outer-K',self.public,h)
  w=nd.one_cell(self.b,self.tape,plan,key,self.kid,self.depth,self.J,self.alternate)
  w['shift']=len(self.b['prefix'])
  if self.save:self.raw.append([j,h,key,w])
  res=nd.check_cell(w,self.tape+plan,len(self.tape),self.kid,self.obs,self.depth)
  self.calls['launched']+=1
  if res is None:raise Unfinished(w['status'])
  row,ends=res
  if ends is None:
   self.pending.update(row['charge']);raise Unfinished(w['status'])
  if ix!=None:assert ends and ends[0]==self.opts[ix]['end'],(ix,j,h)
  start=clock()
  vs=[]
  for k,board in enumerate(ends):
   if not k and ix!=None:vs.append(m['prior']);continue
   _,v=polab.live.nv.LAB.lanes[lane(self.b)].score(dict(c_menu=[dict(end=board)],deck=self.obs[3]))
   vs.append(float(v[0]));self.calls['C']+=1
  row['leaf_s']=clock()-start
  if 'hp'in row:vs+=[row['hp']]*(self.depth-len(vs))
  assert len(vs)==self.depth and all(math.isfinite(v)for v in vs)
  row.update(j=j,h=h,key=key,score=vs)
  # Forecast only the actual first new decision after this commitment.
  # Keep exact public observations and local binding, not hidden identities or a world index.
  search=w['search_log']
  if search:
   child=search[0];at=child['step']-len(self.tape)
   assert at==len(plan)
   seq=w['depth']['obs'][:at+1]
   continuation=nd.path(child,w)
   stamp=identity(self.b,self.history[:-1]+seq,self.tape+plan)
   self.children[j,h]=(stamp,seq,continuation)
   row['child']=[stamp,continuation]
  self.cells[j,h]=row
  return row
 def score(self,j,h,depth):
  t=self.cell(j,h)
  if (j,h)not in self.cells:self.cells[j,h]=t
  return t['score'][depth-1]
 def plan(self,j):
  return [v for (i,_),v in self.children.items() if i==j]
 def export(self):
  return dict(public=self.public,kid=self.kid,book=self.book,J=self.J,depth=self.depth,rows=list(self.cells.values()),
     calls=self.calls,unfinished=self.pending)
def risk(a,j,decision):
 b=a.book
 if not b['wins']:return None
 cert=max(b['wins'],key=lambda z:b['pool'][z]['win'])
 r=dict(cert=cert,hp=b['pool'][cert]['win'],deadline=b['turn'],waived=j not in b['wins'],path=b['pool'][cert]['path'])
 if r['waived']:
  assert decision and dict(decision['values'])[j]>r['hp']
  xs=[a.cells[i,h]for i,h in decision['paid']if i==j]
  r.update(expected=dict(decision['values'])[j],adverse=sum(x.get('win')is False for x in xs),sample=len(xs),
           deathsKnown=sum('win'in x for x in xs),distributions=[[x.get('hp'),x.get('potions')]for x in xs])
 return r
def offline(a,k,b,K=8,K0=2,J=32,depth=2,save=False,alternate=False):
 start=clock();w=a['world']
 book,opts,t,obs=options(a,k);at=t['step'];tape=w['tape'][:at]
 m=Matrix(b,tape,w['depth']['obs'][:at+1],opts,book,depth,J,save,alternate)
 p=book['parent'];order=book['order'];must=book['must']
 outcome={'P':p};records={};error=None
 try:
  if len(order)>1:
   # Independent virtual purchase masks. No mean of a missing cell is ever filled in.
   for name,mode,k0,k1,d in [('Race','Race',K0,K,2),('Top','Top',K0,K,2),('Small','Sync',1,2,2),
       ('D1','Sync',K0,K,1),('Sync','Sync',K0,K,2)]+([('D3','Sync',K0,K,3)]if depth==3 else []):
    ans=judge.run(book,opts,order,must,m.score,mode,k0,k1,d);records[name]=ans;outcome[name]=ans['j']
   for name in ['Race','Top','Small']:
    ids=records[name]['kept'];v=dict(records['Sync']['values'])
    outcome[name+'S']=judge.decide(book,{i:v[i]for i in ids},opts)[0]
   small,safe,_=judge.shortlist(book,4,m.public)
   v=dict(records['Sync']['values'])
   outcome['Pre']=judge.decide(book,{i:v[i]for i in small},opts)[0]
   for arm in ['Race','Top']:
    name=arm+'4'
    ans=judge.run(book,opts,small,safe,m.score,arm,1,2)
    records[name]=ans;outcome[name]=ans['j']
    outcome[name+'S']=judge.decide(book,{i:v[i]for i in ans['kept']},opts)[0]
   for n in [1,2,4,8,16]:
    ids=list(dict.fromkeys(must+order[:n]));v=dict(records['Sync']['values'])
    outcome['m'+str(n)]=judge.decide(book,{i:v[i]for i in ids},opts)[0]
 except Unfinished as e:
  error=str(e);outcome={'P':p};records={}
 for name in ('Race','Top','Small','D1','Sync','RaceS','TopS','SmallS','m1','m2','m4','m8','m16','Pre','Top4','Top4S','Race4','Race4S'):outcome.setdefault(name,p)
 return dict(m.export(),choice=outcome,rankings=records,stop=error,step=at,character=recipe(t,obs),seconds=clock()-start,
    certificate=risk(m,outcome['Sync'],records.get('Sync'))if not error else None),m
def rebind(plans,stamp,history,pool):
 if not plans:return None,'empty'
 matches=[]
 for digest,seq,plan in plans:
  if stamp==digest and history[-len(seq):]==seq:matches.append(plan)
 if not matches:return None,'new-observation'
 assert all(a==matches[0]for a in matches)
 for row in pool:
  if row['path']==matches[0]:return row['id'],'bound'
 return None,'binding-missed'
class Session:
 def __init__(self,job,cfg,host):
  self.job=job;self.cfg=cfg;self.host=host;self.rows=[];self.entry=None;self.forecast=[]
 def offer(self,q):
  t=q['log'];step=t['step'];start=clock();e=q['entry']
  if e!=self.entry:self.forecast=[];self.entry=e
  assert len(q['obs'])==step-e+1
  meta=dict(step=step,entry=e,turn=t['turn'])
  if self.host.records and self.host.records[-1]['step']==step:
   self.rows.append(dict(meta,passThrough='D'));return None
  pre,opts,scores=self.host.planned
  assert len(opts)==t['count'] and t['has_reference']and len(q['tape'])==step
  p=t['chosen'];cfg=self.cfg
  t.update(options=opts,scores=scores)
  tape=q['tape'][e:];history=q['obs'];obs=history[-1]
  b={k:q[k]for k in ['floor','enc','room','boss','act']}
  b.update(seed=self.job['seed'],prefix=self.job.get('prefix',[])+q['tape'][:e])
  book=judge.build(t,opts[p]['actions'],obs,q['room'],q['act'])
  if len(book['pool'])<2:
   self.rows.append(dict(meta,passThrough='duplicate'));return None
  m=Matrix(b,tape,history,opts,book,J=cfg['J'],save=cfg.get('save',False))
  carry,state=rebind(self.forecast,m.public,history,book['pool'])
  if cfg['live']!='Carry':assert carry is None
  order,must,gone=judge.shortlist(book,cfg['M'],m.public,carry)
  stop=None;decision=None;cert=None;parent=book['parent']
  try:
   decision=judge.run(book,opts,order,must,m.score,'Top'if cfg['live']=='Top'else'Race',cfg['K0'],cfg['K'])
   j=decision['j'];cert=risk(m,j,decision)
  except Unfinished as err:stop=str(err);j=parent
  self.forecast=m.plan(j)if cfg['live']=='Carry' and not stop else []
  ix=book['pool'][j]['ix'];assert ix is not None
  if cfg.get('save'):put(polab.base/f'live-{os.getpid()}-{time.time_ns()}.gz',polab.encode(m.raw))
  self.rows.append(dict(m.export(),**meta,diagnosis=recipe(t,obs),decision=decision,stop=stop,chosen=j,index=ix,
       parent=p,plans=len(self.forecast),carry=carry,rebind=state,displaced=gone,certificate=cert,seconds=clock()-start))
  return ix
 def finish(self,w):
  paid=[r for r in self.rows if 'index'in r]
  assert len(w['depth']['marks'])==len(paid)
  for r,mark in zip(paid,w['depth']['marks']):
   j=r['step'];assert mark[:3]==[j,r['parent'],r['index']] and mark[3]<=self.cfg['limit']
   a=r['book']['pool'][r['chosen']]['path']
   assert w['tape'][j:j+len(a)]==a[:w['steps']-j]
  return self.rows
