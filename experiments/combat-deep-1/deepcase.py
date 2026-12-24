"""Two-hour M amendment. Dynamic scheduling reads timing/availability only. No outcome-based extension."""
from pobase import *
import gc,deepwork as w,deepdev as dev,poentry,deepreview as reader,polab
from statistics import fmean
LIMIT='2026-12-24T21:44:00+08:00'
def left():return datetime.fromisoformat(LIMIT).timestamp()-time.time()
def current():
 spec=read(Q/'effective.json')
 assert spec['N']=={'root':384,'fight':384}and spec['K_eval']==8
 assert fh(Q/'effective.json')==fh(X/'effective.json')==read(X/'amendment.json')['effective']
 w.start('M')
 return spec
def census(i):
 gc.disable()
 r=reader.lookup('supplyfight',i);name=r['donor']
 assert name==('P' if i%2==0 else'L')
 if r['status']!='ok':return dict(i=i,donor=name,seed=r['seed'],reached=0,kept=0,unresolved=True)
 v=reader.armfile('supplyfight',r['arms'][name]);u=v['world'];entries=u['settled'];n=len(entries)
 assert v['verified']and v['verification']=='FULL' and r['ticket']['n']==n
 loss=int(v['status']=='Death')
 assert all(f['win']for f in entries[:n-loss]) and (not loss or not entries[-1]['win'])
 return dict(i=i,seed=r['seed'],donor=name,reached=n,kept=n-loss,lost=loss,stepCap=int(v['status']=='ActionLimit'))
def roster():
 out=Q/'all-eligible.gz'
 if out.exists():return read(out)
 assert not (Q/'runs/fight').exists()
 with ProcessPoolExecutor(4)as pool:rows=list(pool.map(census,range(384)))
 put(out,rows);return rows
def runvalue():
 spec=current();assert (Q/'runs/root/done.json').is_file()
 n=spec['N']['root'];tasks=[[i,'value','root',dict(arms=spec['arms'],eval=8),spec['reserve']['value']]for i in range(n)]
 dev.loop('value','d1',tasks,w.production,spec['workers'],True,'runs',spec['reserve']['value'])
def freeze():
 spec=current();r=roster()
 assert not (Q/'runs/fight').exists()and(Q/'runs/value/done.json').is_file()
 # Timing-only rule. Keep every complete pair in the original donor order.
 a=devpanel('cal');b=devpanel('equal')
 # Measured W replacement, all five actual collectors, three independent depth proof passes.
 cpu=fmean(x['sec'] for x in a)+fmean(x['arms']['W2816']['wall']for x in b)-fmean(x['arms']['W1792']['wall']+x['arms']['W2432']['wall']for x in a)
 extra=fmean(sum(e['wall']for e in x['arms']['Carry']['proof'])for x in a+b)
 per=(cpu+2*extra)/8
 # Allow for first sacrifices, raw rereads, cold replay, double inventory and final commit.
 # All donors incl. zero eligible are counted. Cost contingency kicks in before dispatch only.
 remaining=left()
 reserve=17*60
 rate=per*1.06+.10
 budget=remaining-reserve
 n=max(i for i in range(0,385,2)if sum(x['kept']for x in r[:i])*rate<=budget)
 assert n>0
 entries=[[v['i'],j]for v in r[:n]for j in range(v['kept'])]
 z=dict(at=now(),deadline=LIMIT,reason='user requires every reached encounter except final defeat; maximum balanced donor prefix by measured cost. No natural comparison.',
   parent=fh(Q/'effective.json'),script=fh(HERE/'deepcase.py'),available=remaining,hold=reserve,measured=per,perEntry=rate,maximum=n,entries=len(entries),
   totalAvailable=sum(x['kept']for x in r),reserved=384,order='original alternating P,L donor indices, then original j. No outcome feedback from research arms. Conditional on donor survival.',
   runout='Only if a pause or slowdown endangers cutoff, use maximal completed even donor prefix with no partial ancestor. Record every unfinished job.',
   statistic='uniform over complete eligible entrances per donor, equal donors within P/L, fixed equal P/L weights; no eligible donors listed, no imputation',
   eligibility=fh(Q/'all-eligible.gz'),map=put(Q/'fight-map.gz',entries),tiers=spec['chosen'])
 assert z['map']==put(X/'fight-map.gz',entries)
 assert put(Q/'battle-order.json',z)==put(X/'battle-order.json',z)
 print('battle prefix',z)
def devpanel(tag):return [read(Q/'dev'/tag/'index'/f'{i}.gz')for i in range(80)]
@lru_cache(1)
def mapping():return read(Q/'fight-map.gz')
@lru_cache(1)
def origin(i):
 r=reader.lookup('supplyfight',i)
 return r,reader.armfile('supplyfight',r['arms'][r['donor']])
def supplier(role,unit):
 assert role=='fight'
 i,j=mapping()[unit]
 r,a=origin(i);b=poentry.encounter(a,j)
 assert b['expected']['win']and r['seed']==b['seed']
 return r,a,b
def save(i,base):
 # Freeze each episode independently. Reuse identical validation evidence only
 # when the physical prefix, supplied key, exact tape and boundary requests all match.
 spec=reader.lock();r,a,b=supplier('fight',i);arms={};checks={};p=polab.base;waivers=[]
 for name in dev.order(w.ARMS,i):
  check(base)
  cfg=spec['arms'][name];f=p/'traces'/str(i)/(name+'.br')
  if f.is_file():v=dev.unpack(f)
  else:
   v=poentry.battle(b,cfg)
   dev.compact(f,v)
  assert v['seed']==r['seed']
  if not v['verified']:
   arms[name]=dict(status=v['status'],artifact=bind(f,p));continue
  m=dev.met(v,cfg,len(b['prefix']),True)
  if r['donor']=='P'and name=='P':assert poentry.parity(a,b['idx'],v)
  z=v['world'];events=[e for e in z['por'].get('decisions',[])if 'decision'in e]
  cert=[]
  import deepcert
  for e in events:
   tape=z['tape'][:e['step']]
   content=raw([tape,e['public'],e['depth'],[[x.get(t)for t in ('j','h','key','tape','status','cs','hp','after','win')]for x in e['rows']]])
   if content not in checks:
    y=deepcert.inspect(b,tape,e);checks[content]=dict(y,arm=name)
    cert.append(checks[content])
   else:cert.append(dict(checks[content],cached=True,wall=0,host=0))
  sacrifices=[e['step']for e in events if (e.get('certificate')or{}).get('waived')]
  waivers+=[dict(i=i,arm=name,step=t,first=j==0,eval=16)for j,t in enumerate(sacrifices)]
  arms[name]=dict(m,status='ok',result=w.outcome(v),proof=cert,artifact=bind(f,p))
 return dict(i=i,ancestor=mapping()[i][0],seed=r['seed'],donor=r['donor'],j=b['idx'],entry=b['hash'],role='fight',room=b['room'],act=b['act'],enc=b['enc'],
   arms=arms,status='ok',waivers=waivers)
def entry(i):
 if left()<22*60:return dict(deferred=True,arms={})
 gc.disable();p=polab.base;f=p/'index'/f'{i}.gz'
 if f.exists():return w.material(f)
 t=clock()
 try:x=save(i,reader.lock()['reserve']['fight'])
 except RuntimeError:
  reason=traceback.format_exc()
  if not polab.detach(reason):raise
  put(p/'exceptions'/f'{i}.txt',reason)
  x=dict(i=i,ancestor=mapping()[i][0],status='native',arms={})
 x['wallTotal']=clock()-t
 if i%13==0:gc.collect()
 put(f,x);return x
def cases(n):
 rows=[]
 for i in range(n):rows.extend(reader.lookup('fight',i).get('waivers',[]))
 return rows
def run(action,*args):
 if action=="v2":
  import deepstrata
  return deepstrata.run(*args)
 if action=='value':return runvalue()
 if action=='freeze':return freeze()
 spec=current();z=read(Q/'battle-order.json')
 assert z['script']==fh(HERE/'deepcase.py') and z['map']==fh(Q/'fight-map.gz')
 if action=='fight':
  dev.loop('fight','d1',list(range(z['entries'])),entry,8,False,'runs',spec['reserve']['fight'])
  exists={int(f.stem)for f in (Q/'runs/fight/index').glob('*.gz')}
  count=next((j for j in range(z['entries'])if j not in exists),z['entries'])
  roster0=read(Q/'all-eligible.gz')
  prefix=max(i for i in range(0,z['maximum']+1,2)if sum(v['kept']for v in roster0[:i])<=count)
  admitted=sum(v['kept']for v in roster0[:prefix])
  done=dict(at=now(),n=prefix,total=admitted,ordered=z['entries'],recorded=len(exists),safety=1320,
         reason='all locked' if prefix==z['maximum'] else 'time protection, contiguous balanced donors only')
  assert put(Q/'complete-fight.json',done)==put(X/'complete-fight.json',done)
  print(done);return
 if action=='risk':
  assert (Q/'runs/fight/done.json').is_file()
  todo=cases(read(Q/'complete-fight.json')['total']);put(Q/'risk-list.gz',todo)
  jobs=[[i,'risk','fight',v,spec['reserve']['risk']]for i,v in enumerate(todo)]
  return dev.loop('risk','d1',jobs,rescue,8,True,'runs',spec['reserve']['risk'])
 raise ValueError(action)
def rescue(job):
 w.supplier=supplier
 return w.production(job)
