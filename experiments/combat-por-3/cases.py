"""Retrospective, descriptive cases. Never used for drawing or selecting an arm."""
from bind3 import *
from coldcase import recover,proc,polab
def cold(tag,lock,cases):
 jobs=[];keys=lock['methods']['keys']
 for role in ('Droot','Dfight','roots','fights'):
  n=lock['n'if role in ('Droot','roots')else'm']
  for i in (0,1,n//2,n-1):
   for k in ['source']if role[0]=='D'else keys:
    data=get(Q/'runs'/role,i,k)['data'];hits=[j for j,q in enumerate(data)if q['verified']]
    if hits:jobs.append([role,i,hits[-1],k,False])
 for v in cases:
  for k in keys:
   job=[v['tag'],v['i'],v['j'],k,True]
   if job not in jobs:jobs.append(job)
 path=Q/'cold'/tag;start=clock();polab.prepare(path,lock['build'],jobs)
 with ProcessPoolExecutor(6,initializer=proc,initargs=(path,mp.Value('i',0)))as pool:
  rows=list(pool.map(recover,jobs[::-1]))
 put(path/'done.json',dict(rows=rows,seconds=clock()-start,at=now()))
 print(tag,len(rows),sum(v['roots']for v in rows))

def select(lock,examples):
 k=lock['methods']['A'];out=[]
 def add(tag,i,j,reason):
  if not any(v['tag']==tag and v['i']==i and v['j']==j for v in out):out.append(dict(tag=tag,i=i,j=j,reason=reason))
 for sign,why in [(1,'A improves'),(-1,'P improves')]:
  for typ in ['first','Boss','Elite']:
   r=[v for v in examples if v['hp']*sign>0 and v['steps'] is not None and (typ!='Boss'or v['room']=='Boss') and (typ!='Elite'or v['room']=='Elite')]
   if r:
    a=max(r,key=lambda x:(x['win']*sign,int(x['native']<0),x['hp']*sign,-x['i'],-x['j']))
    add('fights',a['i'],a['j'],why+' '+typ)
 a=[m['pairs'][k]for m in matchrows('roots') if k in m['pairs']]
 for name,cond,score in [
   ('missing proven win',lambda t:t['lost'],lambda t:t['pChooseWin']),
   ('new path to victory',lambda t:t['won'],lambda t:t['chooseWin']),
   ('large C loss',lambda t:t['pGap']is not None and t['pGap']>.5,lambda t:t['pGap']),
   ('improved C',lambda t:t['pGap']is not None and t['pGap']<-.5,lambda t:-t['pGap']),
   ('missed commitment',lambda t:t['nP']>=3 and not t['recall']and t['enemies']>1,lambda t:t['nP']),
   ('price pivot',lambda t:t['afterPrice'],lambda t:t['Pdeep'])]:
  v=[t for t in a if cond(t)]
  if v:
   z=max(v,key=score);add('roots',z['i'],0,name)
 assert out;return out
def short(q,pos):
 w=q['world'];f=w['settled'][0];steps=w['search_log']
 past=[(n,t)for n,t in enumerate(steps)if t['step']<=pos]
 if not past:return None
 j,t=past[-1];idx=t['step'];h=w['por']['light']['routes'][j]
 line=commit(t,w);z=t['options'];scores=t.get('scores',[])
 d=next((r for r in w['por']['additional']if r['step']==idx),{})
 pocket=[dict(actions=v['actions'],score=scores[i]if scores else None,win=bool(v['end'].get('terminal')and v['end']['hp']>0),terminal=bool(v['end'].get('terminal')))for i,v in enumerate(z)]
 return dict(at=idx,actions=line,real=[row[2]for row in f['actions'][idx:idx+len(line)]],chosen=t.get('chance_override',t.get('chosen')),candidate=pocket,
   best=max((v['score']for v in pocket if not v['terminal']and v['score']is not None),default=None),price=d.get('values'),offer=d.get('actions'),actor=t['actor'],choice=line[0],
   protected=h['rescue'],why=h['reason'],upgrade=h['upgrade'],cls=h['class'],details={k:h[k]for k in ['ranking','offers','labels','dups','rt']},stats=t['stats'])
def describe(job,keys,arm,p):
 tag=job['tag'];i=job['i'];j=job['j'];src='Droot'if tag=='roots'else 'Dfight'
 parent=get(Q/'runs'/src,i,'source')['data'][0];a=get(Q/'runs'/tag,i,arm)
 sample=a['row']['sample'];index=sample[0]if sample else j
 w={k:unpack(p/f'{tag}-{i}-{j}-{k}.br')for k in keys}
 f={k:r['world']['settled'][0]for k,r in w.items()}
 s={k:r['world']['tape']for k,r in w.items()}
 z=f['P'];left=s['P'];right=s[arm]
 first=next((u for u,(x,y)in enumerate(zip(left,right))if x!=y),min(len(left),len(right))if left!=right else None)
 if sample:pos=sample[1]
 else:
  joint={t['step']for t in w['P']['world']['search_log']}&{t['step']for t in w[arm]['world']['search_log']}
  pos=max(t for t in joint if t<=(first or 0))
 a0=next(x for x in w['P']['world']['por']['public']if x['step']==pos)
 a1=next(x for x in w[arm]['world']['por']['public']if x['step']==pos)
 assert a0==a1
 records={}
 for k,q in w.items():
  state=q['world'];g=f[k]
  records[k]=dict(hp=g['hp']if g['win']else 0,win=g['win'],potions=g['potions'],turns=len(g['cs']),n=len(s[k]),
   open=q['result']['search_steps'],tape=sig(s[k]),at=short(q,pos)if s[k][:pos]==left[:pos]else None)
 key=job|dict(seed=parent['seed'],role=a['role'],enc=z['enc'],room=z['room'],entry=z['entry'],at=pos,first=first,source=src,entrance=index,
    prefix=sig(parent['world']['tape'][:w['P']['offset']]),public=sig(a0),arms=records,reference=sample)
 put(p/f'public-{tag}-{i}-{j}.gz',dict(step=pos,board=a0['board'],legal=a0['legal'],masked=a0['masked']))
 return key
def run(tag):
 check();lock=read(X/'protocol.json');t=clock()
 a,d,e=analyse(lock);items=select(lock,e)
 cold(tag,lock,items);p=Q/'cold'/tag
 rows=[describe(item,lock['methods']['keys'],lock['methods']['A'],p)for item in items]
 put(p/'cases.json',rows);print(tag,now(),len(rows),clock()-t)
