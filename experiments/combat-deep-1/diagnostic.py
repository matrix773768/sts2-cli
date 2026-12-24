"""Post hoc read-only diagnostics. No new battles, recommendations or arm changes."""
from pobase import *
import deepreview as rr,gc
from statistics import fmean
def moves(w):
 s=w['search_log'];seq=w['tape']
 return {r['step']:(r,seq[r['step']:s[j+1]['step'] if j+1<len(s) else len(seq)])for j,r in enumerate(s)}
def split(a,b,carry):
 # Restrict to identical prefixes. Compare two actually committed segments.
 x=moves(a);y=moves(b)
 first=next((t for t in sorted(x.keys()|y.keys())if t not in x or t not in y or x[t][1]!=y[t][1]),None)
 if first is None:
  assert a['tape']==b['tape']
  return dict(kind='same',when='same')
 if first not in x or first not in y or a['tape'][:first]!=b['tape'][:first]:
  return dict(kind='unaligned',when='unaligned')
 s,p=x[first];q,u=y[first]
 ix=next((i for i,m in enumerate(s['options'])if m['actions']==p),None)
 yid=next((i for i,m in enumerate(q['options'])if m['actions']==u),None)
 if ix is None:kind='open'
 elif any(z['actions']==p for z in q['options']):kind='present'
 elif any(z['end']==s['options'][ix]['end']for z in q['options']):kind='sameEnd'
 else:kind='newEnd'
 when='other'
 if a is carry or b is carry:
  ds=[v['step']for v in carry['por']['decisions']if 'decision'in v]
  when='paid' if first in ds else 'after' if len(ds)==2 and first>ds[1] else 'other'
 return dict(kind=kind,when=when,step=first,turn=s['turn'],sameFirst=p[0]==u[0],chosen=ix,baseChosen=yid,
   moves=s['stats']['steps'],baseMoves=q['stats']['steps'],size=len(s['options']),baseSize=len(q['options']),
   firstMove=p[0],baseMove=u[0],prefix=sig(a['tape'][:first]))
def chunk(job):
 tag,lo,hi=job;gc.disable()
 costs=Counter();samples=[]
 for i in range(lo,hi):
  r=rr.lookup(tag,i);arms={}
  assert r['status']=='ok'
  for arm,x in r['arms'].items():
   b=rr.armfile(tag,x)
   if tag in ('risk','value','root','more'):b=b['a']
   assert b['verified'] and b['verification']=='FULL'
   p=b['proof'];s=b['service_s'];w=b.get('wall',b['result']['wall_s'])
   assert s+1.e-6>=w
   costs['runs']+=1;costs['service']+=s;costs['engine']+=w;costs['settlementAndChecks']+=s-w
   for k in ('actual_s','outside_s','b_proof_s','c_proof_s'):costs[k]+=p.get(k,0)
   costs['extra_s']+=p.get('extra',{}).get('seconds',0)
   if tag=='fight':arms[arm]=b['world']
  if tag=='fight':
   assert arms['Fresh']['tape']==arms['Carry']['tape']and arms['Fresh']['settled']==arms['Carry']['settled']
   for a,c in [('Width','P'),('Carry','P'),('Width','Carry')]:
    y=arms[a];z=arms[c];d=split(y,z,arms['Carry'])
    u=y['settled'][0];v=z['settled'][0]
    assert u['entry']==v['entry']
    samples.append(dict(i=i,donor=r['donor'],ancestor=r['ancestor'],fight=r['j'],arm=a,base=c,
      cell=str(r['act'])+'.'+r['room'],enc=r['enc'],effect=u['hp']-v['hp'],win=int(u['win'])-int(v['win']),**d))
 return tag,costs,samples
def run():
 sequence=rr.v2()['sequence'];totals=defaultdict(Counter);rows=[];jobs=[]
 for tag in sequence:
  n=read(Q/'runs'/tag/'done.json')['total']
  jobs.extend((tag,i,min(n,i+12))for i in range(0,n,12))
 with ProcessPoolExecutor(6)as pool:
  for j,(tag,v,p)in enumerate(pool.map(chunk,jobs)):
   totals[tag].update(v);rows.extend(p)
   if j%20==0:check(1e9);progress('posthoc readback',stage=tag,done=j,total=len(jobs))
 assert len(rows)==3072 and sum(v['runs']for v in totals.values())==15590
 membership=Counter(i for i,j in rr.order());people=Counter(i%2 for i in membership)
 def weight(i):return 1/(2*people[i%2]*membership[i])
 strata=defaultdict(list)
 for u in rows:
  for group in ('kind','when','cell','donor'):
   strata[u['arm'],u['base'],group,u[group]].append(u)
  strata[u['arm'],u['base'],'all','all'].append(u)
  if u['cell']=='2.Boss':strata[u['arm'],u['base'],'boss2',u['kind']].append(u)
  if u['arm']=='Width'and u['base']=='Carry':strata[u['arm'],u['base'],'joint',u['kind']+'.'+u['when']].append(u)
 items=[]
 for (a,b,g,label),xs in sorted(strata.items()):
  mass=sum(weight(t['ancestor'])for t in xs)
  term=sum(t['effect']*weight(t['ancestor'])for t in xs)
  w=sum(t['win']*weight(t['ancestor'])for t in xs)
  items.append(dict(arm=a,base=b,group=g,label=label,n=len(xs),starts=len({t['ancestor']for t in xs}),mass=mass,contribution=term,
    winContribution=w,hpSum=sum(t['effect']for t in xs),gain=sum(t['win']==1 for t in xs),drop=sum(t['win']==-1 for t in xs),
    below=sum(t['effect']<0 for t in xs),above=sum(t['effect']>0 for t in xs)))
 ref=read(X/'estimates.json')['effects']
 for r in items:
  if r['group']!='all':continue
  a,b=r['arm'],r['base'];v=next(t for t in ref if t['group']=='fight'and {a,b}=={t['arm'],t['base']})
  assert abs(v['hp']*(1 if v['arm']==a else -1)-r['contribution'])<1e-10
 for tag,v in totals.items():assert v['runs']==read(Q/'review'/tag/'done.json')['records']
 put(X/'first-difference.gz',rows)
 table(X/'first-difference.csv',items)
 table(X/'full-cost.csv',[dict(phase=tag,**totals[tag])for tag in sequence])
 print('diagnostics',len(rows),sum(v['runs']for v in totals.values()),now())
