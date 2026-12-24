"""Report all locked contrasts. No per-key winner selection. Descriptive, no reuse of acceptance for development."""
from pobase import *
import statistics,tgmetrics as m,tgpanel as p,tgcase
avg=statistics.fmean
TARGETS=['hp','win','drinks','current','any2','goal2','beforeEnemy','gross','loss0','loss1','nextLoss','potions2','firstLoss','revivals','beforeRise','rotations','goalDamage','eventual','early']
def arenas(tag):
 roots={n:x for n,x,*_ in read(Q/'paired'/tag/'cases.gz')}
 rawrows=read(Q/'read'/f'local-{tag}.gz')
 d=defaultdict(dict)
 for v in rawrows:
  index=v['n'],v['lane']
  for k in v['roles']:assert k not in d[index];d[index][k]=v
 return roots,d
def contrast(a,b,x,tag):
 q=x['proposed']
 roles=['focus','split']
 def score(role):return q[role].get('score') if role in q and q[role]['end']=='C'else None
 def pair(k,l,key):
  if k not in a or l not in a or a[k]['r']==a[l]['r'] or not a[k]['ok'] or not a[l]['ok']:return
  u,v=a[k],a[l]
  d=dict(tag=tag,n=u['n'],lane=u['lane'],seed=x['seed'],enc=x['enc'],at=x['at'],i=x['i'],j=x['j'],turn=x['turn'],kind=key,k=k,l=l,slotA=u['r'],slotB=v['r'],pure=int(u['line']==v['line']),found=x['foundKill'],barrier=x['barrier'],goal=x['goal'])
  d.update({y:u[y]-v[y]for y in TARGETS})
  d['endEnergy']=None if None in (u['endEnergy'],v['endEnergy'])else u['endEnergy']-v['endEnergy']
  d['nextEnergy']=None if None in (u['nextEnergy'],v['nextEnergy'])else u['nextEnergy']-v['nextEnergy']
  d['cDelta']=None if None in (score(k),score(l))else score(k)-score(l)
  d.update(weightU=u['hp'],weightV=v['hp'],killU=u['any2'],killV=v['any2'])
  b.append(d)
 if 'pureF'in a:pair('pureS','pureF','split')
 else:pair('split','focus','split')
 pair('one','focus','one');pair('other','focus','priority')
 pair('back','one','back');pair('wait','kill','delay')
 pair('replacement','lead','head')
 for name in ['free','focus','one']:pair(name,'P',name+'-P')
def compact(rows):
 # Per root first; then average roots from the same ancestor. Also show raw per-root signs.
 if not rows:return {}
 g=defaultdict(list)
 for x in rows:g[x['n']].append(x)
 parents=defaultdict(list);delta=[]
 for n,ls in g.items():
  d={k:avg(x[k]for x in ls)for k in TARGETS}
  parents[ls[0]['seed']].append(d)
  delta.append(d['hp'])
 out=dict(n=len(g),worlds=len(parents),comparisons=len(rows),better=sum(x>0 for x in delta),worse=sum(x<0 for x in delta),
  same=sum(x==0 for x in delta),bothSigns=sum(min(z['hp']for z in x)<0<max(z['hp']for z in x) for x in g.values()))
 for k in TARGETS:out[k]=avg(avg(t[k]for t in ls)for ls in parents.values())
 for k in ['endEnergy','nextEnergy']:
  values=[x[k]for x in rows if x[k]!=None];out[k]=avg(values)if values else None;out[k+'Count']=len(values)
 return out
def subgroup(tag,rows):
 allrows=[]
 def take(kind,sub,ls):
  if ls:allrows.append(dict(panel=tag,contrast=kind,group=sub,**compact(ls)))
 for k in sorted({v['kind']for v in rows}):
  ls=[r for r in rows if r['kind']==k];take(k,'all',ls)
  for label,rule in [('pure',lambda r:r['pure']),('joint',lambda r:not r['pure']),
    ('noKill',lambda r:not r['found']),('noKillPure',lambda r:not r['found']and r['pure']),
    ('kill',lambda r:r['found']),('nearC',lambda r:r['cDelta']!=None and abs(r['cDelta'])<=.25)]:
   take(k,label,[r for r in ls if rule(r)])
  for g in ['KAISER_CRAB','PHANTASMAL','PHROG','DECIMILL','QUEEN','KNIGHTS']:
   use=[r for r in ls if r['enc'].startswith(g)]
   take(k,g,use);take(k,g+'-noKill',[r for r in use if not r['found']]);take(k,g+'-pure',[r for r in use if r['pure']])
 return allrows
def explain(x,h,r,role):
 y=x['proposed'].get(role)
 if y is None:return 'executed','parent'
 p=y['path'];ix=y['seen'].get('P')
 if x['paid']['commit']==p:return 'executed','parent'
 if ix==None:
  edges=[v[0]for v in h['target']['edges']]
  if p[0]not in h['order']:reason='first-unavailable'
  elif p in edges:reason='physical-visited-not-listed'
  elif any(q==p[:len(q)]for q in edges):reason='incomplete-prefix'
  else:reason='first-not-expanded'
  return 'not-listed',reason
 selected=x['paid']['selected']
 if selected==ix:return 'executed','parent'
 co=h.get('co',{}).get('local')
 if 'por_replaced'in h and h['por_replaced']==ix:return 'quote','displaced'
 if co and co[0]==ix and co[1]!=ix:return 'H/F','rerank'
 if 'first_override'in h or 'chance_override'in h:return 'quote','actual override'
 if 'por_decision'in h:return 'quote','replanned'
 if selected!=None:
  cur=h['options'][selected]
  if cur['end'].get('terminal') or y['end']!='C':return 'mixed','terminal'
  if co and co[1]!=co[0]:return 'mixed','H/F and C'
  if h['scores'][selected]>=h['scores'][ix]:return 'C-order','lower or tied'
 return 'uncertain','unclassified'
def group_stats(tag):
 roots,d=arenas(tag);rows=[];lost=[];phases=[];timing=[];support=Counter()
 for (n,l),v in d.items():
  x=roots[n];contrast(v,rows,x,tag)
  for k in ['P','kill','wait']:
   if k not in v:continue
   t=v[k]
   if not t['ok']:continue
   if t['phase']:
    rd=t['deaths'][0]if t['deaths']else None
    phases.append(dict(n=n,l=l,role=k,phase=t['phase'],revivals=t['revivals'],win=t['win'],hp=t['hp'],firstLoss=t['firstLoss'],
     turn=rd['turn']if rd else None,next=t['rise'][0][1]if t['rise']else None,restore=t['segmentHp']))
  if 'wait'in v and 'kill'in v:
   u,z=v['wait'],v['kill']
   if not u['ok']or not z['ok']:continue
   timing.append(dict(n=n,enc=x['enc'],lane=l,stage='lateKill' if u['eventual']else 'winWithout'if u['win']else 'deadWithout',
     foundP=x['defeatDelay'],killP='P'in x['proposed']['kill']['seen'],won=z['win'],wonDelayed=u['win'],early=z['early'],lateEarly=u['early'],delta=u['hp']-z['hp'],dmg=u['loss0']-z['loss0']))
 for n,x in roots.items():
  a=read(p.getfile(x['tag'],x['i'],x['j'],'P'))['record']['world']
  h=next(z for z in a['search_log']if z['step']==x['at'])
  sub=[(l,v)for (i,l),v in d.items()if i==n and v['P']['ok']]if tag!='lead'else []
  for k,y in x['proposed'].items():
   uses=[v for l,v in sub if k in v and v[k]['ok'] and v[k]['r']!=v['P']['r']]
   if not uses:continue
   stage,why=explain(x,h,uses[0],k)
   diffs=[v[k]['hp']-v['P']['hp']for v in uses]
   lost.append(dict(tag=tag,n=n,enc=x['enc'],role=k,path=sig(y['path'])[:14],stage=stage,why=why,keys=len(diffs),delta=avg(diffs),positive=sum(u>0 for u in diffs),negative=sum(u<0 for u in diffs)))
 seen=set();dedup=[]
 for v in lost:
  k=(v['n'],v['path'])
  if k in seen:continue
  seen.add(k);dedup.append(v)
 for (n,l),views in d.items():
  for u in {r['r']:r for r in views.values()if r['ok']}.values():
   support['n']+=1;support['coDeath']+=int(u['hp']==0 and u['any2'])
   support['lostFirst']+=int(not u['any2']and not u['win']and u['turns']<=1)
   for k in ['summon','exit','phaseChange','recovered']:support[k]+=int(bool(u[k]))
 return dict(rows=rows,summary=subgroup(tag,rows),phases=phases,timing=timing,loss=dedup,features=dict(support))
def run(*tags):
 root=X/'tables';allrows=[];s=[];loss=[];diagnostic={}
 for tag in tags:
  d=group_stats(tag);allrows+=d.pop('rows');s+=d.pop('summary');loss+=d.pop('loss')
  diagnostic[tag]=d
  print(tag,d['features'])
 table(root/'local.csv',s);table(root/'loss-stage.csv',loss);put(root/'local-diffs.gz',allrows);put(root/'timing.gz',diagnostic)
 acc=[]
 for tag in tags:
  for k in sorted({x['stage']for x in loss if x['tag']==tag}):
   vs=[x for x in loss if x['tag']==tag and x['stage']==k]
   acc.append(dict(tag=tag,stage=k,n=len(vs),plus=sum(r['delta']>0 for r in vs),minus=sum(r['delta']<0 for r in vs),mean=avg(r['delta']for r in vs)))
 if acc:table(root/'misses.csv',acc)
 print(now(),len(s),len(allrows),len(loss))
