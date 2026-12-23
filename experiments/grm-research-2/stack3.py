"""Matched, controlled native reward additions in the development stream."""
from base2 import *
from brpanel import check_source
import rproof2 as pro
from rproof2 import root
K='stack'
def rawplans(i):
 f=root('random',i,'tasks')
 assert bind(f)==unbind(lock('random-admit')['admit'][i])['file']
 return read(f)
def schedule():
 z=unbind(lock('random-check')['data']);rows=[]
 for i in range(0,len(z),2):
  assert z[i]['copy']==0<z[i+1]['copy']and z[i]['seq']==z[i+1]['seq']
  rows.append([i,i+1,16384+2*i,4])
 h=[i for i,d in enumerate(z)if d['seq']==928]
 assert len(h)==2
 for i in [0,1]:rows.append([h[i],h[1-i],20000+128*i,128])
 tag('stack-check',dict(at=now(),source=fh(X/'random-admit.json'),rows=rows,files=files('stack2.py rproof2.py STACK.md')))
def plan(job):
 import bv,public8
 j,(i,h,offset,n)=job;guard()
 o=rawplans(i);d=rawplans(h);p=o['summary']['source'];r=d['summary']['source']
 v=o['summary']['view'];w=d['summary']['view'];s=v['pre']
 assert s['act']==w['pre']['act']and r['seq']==p['seq'] and p['t']!=p['a']
 assert p['menu'][p['t']]==r['menu'][r['t']]and p['menu'][p['a']]==r['menu'][r['a']]
 reason=None;assert len(o['groups'])==len(d['groups'])==1
 def added(view,ii):return view['states'][ii]['deck'][len(view['pre']['deck']):]
 for key in ['t','a']:
  if added(v,p[key])!=added(w,r[key]):reason='different target facts'
 base=o['groups'][0]['styles'][0]['base'];donor=d['groups'][0]['styles'][0]['base']
 assert base['origin']==p['seed'] and donor['origin']==r['seed']
 u=next(t for t in range(3)if t not in [p['t'],p['a']])
 first={'0':3,'t':p['t'],'u':u};second={'t':r['t'],'a':r['a']}
 cases=[(k+l,aa,bb)for k,aa in first.items()for l,bb in second.items()]
 if n>4:
  assert r['seq']==928
  for q in range(3):
   if q not in second.values():cases.append((r['menu'][q],3,q))
 styles=[]
 for name,a,b in cases:
  steps=[dict(step=p['step'],act=s['act'],gap=[],pick=a),dict(step=r['step'],act=s['act'],gap=donor['prefix'],pick=b)]
  fs=dict(base,rp6=dict(domain='bv8',adjacent=True,donor=r['seed'],items=steps))
  st=dict(s,deck=s['deck']+added(v,a)+added(w,b))
  styles.append(dict(name=name,state=st,base=fs))
 tg=[dict(enc=s['boss'],hp='actual',key=pair('dev',offset+q))for q in range(n)]
 obj=dict(summary=dict(source=p,donor=r,view=v,U=p['menu'][u]),groups=[]if reason else [dict(styles=styles,targets=tg)])
 rec=[]
 for g,num,req,state,names in pro.specs(obj):
  assert req['origin']==p['seed']and req['rp6']['donor']==r['seed']
  z=pro.single.enter(req);m=z['fields']['trace']['source'];check_source(state,m)
  uid=m['instances'];assert len(m['deck'])==len(uid)
  orig=z['fields']['trace']['draft']['base']
  assert orig['deck']==s['deck'] and uid[:len(s['deck'])]==orig['instances']
  assert uid==orig['instances']+[k['checks'][k['pick']]['uid']for k in z['fields']['trace']['draft']['audit']if k['pick']!=3]
  assert z['entry']['instances']==uid
  assert z['fields']['trace']['encounter']==s['boss']and state['hp']==s['hp']
  a0,b0=z['fields']['trace']['draft']['audit']
  assert a0['pick']==req['rp6']['items'][0]['pick']and b0['pick']==req['rp6']['items'][1]['pick']
  assert m['deck']==s['deck']+[k['checks'][k['pick']]['stored']for k in (a0,b0)if k['pick']!=3]
  rec.append([sig(req),sig(z['entry']),sig(z['opening']),sig(uid),z['opening']['hp']])
 f=root(K,j,'tasks');put(f,obj)
 xp=root(K,j,'pre');put(xp,dict(file=bind(f),receipts=rec,exclude=reason))
 return bind(xp),len(rec),reason
def fit():
 if not (X/'stack-uid.json').exists():tag('stack-uid',dict(at=now(),source=fh(X/'stack-check.json'),files=files('stack3.py'),reason='native master deck UID labels can repeat, compare full ordered base, replayed adjacent add receipts, card facts and entry identities exactly'))
 a=lock('stack-check')['rows'];t=time.monotonic();q=[];total=0;omits=Counter()
 with ProcessPoolExecutor(3,initializer=pro.boots)as pp:
  for j,(r,n,f)in enumerate(pp.map(plan,enumerate(a),chunksize=1)):
   q.append(r);total+=n
   if f:omits[f]+=1
   if j%72==71:update('stack-pre',j+1,len(a),t)
 tag('stack-admit',dict(at=now(),total=total,admit=q,blocked=omits,source=fh(X/'stack-check.json')))
 print(total,omits,now(),left())
def work(n):
 lock('stack-uid');c=lock('stack-admit');assert c['source']==fh(X/'stack-check.json')
 a=c['admit'];count=len(a);t=time.monotonic();total=0
 with ProcessPoolExecutor(n,initializer=pro.boots)as pp,ProcessPoolExecutor(1,initializer=pro.second)as pv:
  for j in range(0,count,12):
   guard();assert left()>3150 and not (X/'confirm-summary.json').exists()
   stop=min(j+12,count)
   for i in range(j,stop):assert unbind(a[i])['file']==bind(root(K,i,'tasks'))
   tasks={pp.submit(pro.produce,K,i):i for i in range(j,stop)};receipts=[]
   for f in as_completed(tasks):receipts.append(pv.submit(pro.compare,K,tasks[f],f.result()))
   total+=sum(r.result()for r in receipts)
   if stop%48==0 or stop in (12,count):update('stack-dev',stop,count,t,total=total)
 assert total==c['total']
 print(now(),total)
if __name__=='__main__':
 with job():
  if sys.argv[1]=='prepare':fit()
  else:work(int(sys.argv[1]))
