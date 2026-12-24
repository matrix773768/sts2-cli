"""Second reader for original records. No strategy process, no rollout calls, no production summaries for scores."""
from pobase import *
import gc,statistics,brotli,deepread,multiprocessing
sys.path.append(str(E/'combat-order-1'))
import order_co
from statistics import fmean
def identity(*a):return int(sig(['DEEP1',ZIPHASH,*a])[:15],16)
def unpack(ref,root):return orjson.loads(brotli.decompress(resolve(ref,root).read_bytes()))
@lru_cache(None)
def lock():return read(X/'effective.json')
@lru_cache(None)
def registry():return read(X/'roster.gz')['worlds']
def lookup(label,i):return read(Q/'runs'/label/'index'/f'{i}.gz')
def armfile(label,v):return unpack(v['artifact'],Q/'runs'/label)
def rerank(book,opt,means):
 # Rebuild the lane decision from the recorded public pool and measured cells.
 p=book['parent'];base=book['base'];ranking=book['order'];items=book['pool']
 def leader(ids):
  return sorted(ids,key=lambda i:(-means[i],int(i!=p),ranking.index(i)))[0]
 if len(means)==1:return p
 eligible=[i for i in means if items[i]['ix']!=None]
 a=base
 if eligible:
  best=leader(eligible)
  if book['mode']!='B'or means[best]>means[a]+1:
   a=best
   if book['hard']and not book['pending']:
    prices=[-1e15]*len(opt);assoc={}
    for i in eligible:
     ix=items[i]['ix'];prices[ix]=means[i];assoc[ix]=i
    f=dict(book['feature'])
    winner,_=order_co.select('RL',opt,prices,items[a]['ix'],False,lambda ii,end:[f[t] for t in ii])
    a=assoc[winner]
 if not eligible or a==base or book['mode']=='ref':
  tests=[i for i in means if items[i]['ix']==None]
  if tests:
   alt=leader(tests)
   if means[alt]>means[a]+1:a=alt
 if book['wins']:
  due=leader(book['wins'])
  if means[due]>=means[a]:a=due
 return a
def mask(book,opts,table,memo):
 order=memo['order'];p=book['parent'];m=len(order);must=memo['must'];k=memo['k'];k0=memo['k0'];d=memo['depth']-1
 front=min(m,max(len(must),2,math.ceil(m/5)))
 q=m*k0+front*(k-k0)
 assert q==memo['q'] and p==must[0] and set(book['must'])<=set(must)<=set(order)
 assert len(set(order))==m and order==[v for v in book['order']if v in order]
 mode=memo['mode'];seen=[]
 if mode=='Sync':ids=order
 else:
  size=front if mode=='Race'else q//k
  if mode=='Race':
   seen=[[i,h]for h in range(k0)for i in order]
   initial={i:fmean(table[i,h][d]for h in range(k0))for i in order}
   assert initial==dict(memo['first'])
   ranked=sorted(order,key=lambda i:(initial[p]-initial[i],i!=p,order.index(i)))
  else:ranked=order;assert mode=='Top'
  chosen=set(must)
  for i in ranked:
   if len(chosen)<size:chosen.add(i)
  ids=[i for i in order if i in chosen]
 seen.extend([i,h]for h in range(k0 if mode=='Race'else 0,k)for i in ids)
 assert ids==memo['kept'] and seen==memo['paid'] and len({tuple(x)for x in seen})==len(seen)
 values={i:fmean(table[i,h][d]for h in range(k))for i in ids}
 assert values==dict(memo['values'])
 assert rerank(book,opts,values)==memo['j']
def matrix(q,t,obs,tape,enc,act,room,floor,verification):
 b=q['book'];p=b['parent'];opts=t['options'];a=b['pool']
 assert q['public']==sig(['DEEP-public-1',enc,act,room,floor,obs,tape])
 assert q['kid']==(1<<32)+identity('inner-P',q['public'])
 assert [v['id']for v in a]==list(range(len(a))) and len({tuple(v['path'])for v in a})==len(a)
 assert b['order']==sorted(range(len(a)),key=lambda j:(-a[j]['prior'],j!=p,j))
 assert all(v['path']for v in a) and b['original']==len(opts)
 assert b['must'][0]==p and set(b['wins'])<=set(b['must'])
 for i,v in enumerate(a):
  if v['ix']==None:
   if b['mode']!='single':assert len(v['path'])==1
  else:
   assert opts[v['ix']]['actions']==v['path'] and t['scores'][v['ix']]==v['prior']
   e=opts[v['ix']]['end'];assert (e.get('terminal')and e['hp']>0 or False)==(i in b['wins'])
   if i in b['wins']:assert v['win']==e['hp']
 if b['mode']in ('ref','B'):assert set(tuple(v['actions'])for v in opts)<={tuple(v['path'])for v in a}
 table={};c=Counter();seconds=0.
 for row in q['rows']:
  j,h=row['j'],row['h'];m=a[j];scores=row['score'];path=m['path']
  assert (j,h)not in table and len(scores)==2 and all(math.isfinite(x)for x in scores)
  table[j,h]=scores;assert row['tape'][:len(path)]==path
  if row['status']=='Certified':
   end=opts[m['ix']]['end'];assert end['terminal']and scores==[end['hp']]*2
   c['exact']+=1;continue
  assert row['key']==identity('outer-K',q['public'],h)
  if m['ix']!=None:assert scores[0]==m['prior']and row['cs'][0][1]==sig(opts[m['ix']]['end'])
  if 'hp'in row:
   assert row['hp']>=0 and row['win']==bool(row['hp'])
   assert scores[min(2,len(row['cs'])):]==[row['hp']]*max(0,2-len(row['cs']))
  else:assert row['status']=='DeepLeaf' and len(row['cs'])>=2
  c['leaves']+=len(set(x[0]for x in row['cs'][:2]))+int('hp'in row)
  c['transitions']+=row['charge'].get('moves',0);c['physical']+=row['charge']['physical']
  for name in ['B','C','D','segments','candidates','generation_ns','prefix','rejected']:c['inner'+name]+=row['charge'].get(name,0)
  assert row['charge'].get('segments',0)==len(row['plan'])<=32
  for n,step,keys,chosen,values in row['lanes']:
   labels=[['actual-intervention'],['rep18-chance2-online-C'],['rep18-chance2-por-open-v1','rep18-chance2-por-contest-v1']]
   assert len(set(keys))==2 and any(keys==[deepread.sample(q['kid'],step+verification['offset'],kind,y)for y in range(2)]for kind in labels[n])
   assert len(values)%2==0
  seconds+=row['elapsed']+row['leaf_s']
  c['sim']+=1
 assert c['exact']==verification.get('exact',0) and c['leaves']==verification['requests']
 if not q['stop']:
  assert c['sim']==q['calls'].get('launched',0)
  if 'decision'in q:
   y=q['decision'];mask(b,opts,table,y)
   assert set(table)=={tuple(v)for v in y['paid']} and y['j']==q['chosen']
   assert a[q['chosen']]['ix']==q['index']==t.get('deep_pick',t['chosen'])
   if q['carry']is not None:assert q['carry']in y['must']
  elif len(a)>1:
   assert set(table)=={(i,h)for i in range(len(a))for h in range(q['rankings']['Sync']['k'])}
   for name,y in q['rankings'].items():
    mask(b,opts,table,y);assert y['j']==q['choice'][name]
   full=dict(q['rankings']['Sync']['values'])
   for name in ('Race','Top','Small','Race4','Top4'):
    subset={j:full[j]for j in q['rankings'][name]['kept']}
    assert q['choice'][name+'S']==rerank(b,opts,subset)
   assert q['choice']['Pre']==rerank(b,opts,{j:full[j]for j in q['rankings']['Race4']['order']})
   for n in (1,2,4,8,16):
    ids=list(dict.fromkeys(b['must']+b['order'][:n]))
    assert q['choice']['m'+str(n)]==rerank(b,opts,{j:full[j]for j in ids})
  else:assert set(q['choice'].values())=={p}
 if q.get('certificate'):
  cert=q['certificate'];assert cert['cert']in b['wins'] and cert['deadline']==t['turn']
  if cert['waived']:
   k=q.get('chosen');y=q.get('decision')
   if k is None:k=q['choice']['Sync'];y=q['rankings']['Sync']
   assert k not in b['wins']and cert['expected']==dict(y['values'])[k]>cert['hp']
 c['logical']=len(table);c['stopped']=int(bool(q['stop']));c['micros']=round(seconds*1e6)
 return c
def outcome(a):
 w=a['world'];f,=w['settled'];end=w['ov_end'];p=a['proof']
 assert f['hp']==p['settlement']['hp']==p['trace']['settlements'][-1][1]
 assert p['settlement']['status']=='verified' and f['win']==p['settlement']['win']==bool(f['hp'])
 assert [q[2]for q in f['actions']]==p['settlement']['actions']and f['cs']==p['settlement']['cs']
 assert f['potions']==sum(q[2].startswith('DrinkPotion')for q in f['actions'])
 return dict(hp=f['hp'],win=int(f['win']),potions=f['potions'],turns=len(f['cs']),actions=len(f['actions']),entry=f['entry'],
    signature=sig(w['tape']),counters=end['native_counters'],actor=w['por']['counts'][0],limit=0)
def validate(a,cfg,fight=False):
 w=a['world'];c=deepread.one(a,cfg,a.get('offset',0),fight)
 if cfg['mode']==2:assert not c['combat']
 for t in w['search_log']:
  assert t['stats']['steps']<=cfg.get('cap',96)
  for o in t['options']:assert o['end'].get('terminal')or o['end']['phase']=='PlayerTurnStart'
 return Counter(records=1,roots=c['roots'],branches=c['actions'],b=c['bPassed'],c=c['cPassed'],d=c['dPassed'],
    actor=c['combat'],worlds=not fight,outside=c['outside'],rejected=c['rejected'])
@lru_cache(1)
def extensions():return read(X/'root-extra.gz')
@lru_cache(1)
def v2():return read(X/'battle-order.json')
@lru_cache(1)
def roomdata():return read(X/'all-eligible.gz')
def checksupply(tag,i,r):
 role=tag[6:];s=registry()[role][i]['seed'];donor='L'if role=='fight'and i%2 else'P'
 assert (r['i'],r['donor'],r['seed'])==(i,donor,s)
 a=armfile(tag,r['arms'][donor]);assert a['seed']==s
 c=validate(a,lock()['arms']['P']if donor=='P'else dict(mode=0))
 w=a['world'];ts=[]
 if role=='fight':ts=[[j,None,None]for j in range(len(w['settled']))]
 else:
  for k,t in enumerate(w['search_log']):
   for j,f in enumerate(w['settled']):
    n=t['step']-f['entry_step']
    if 0<=n<len(f['actions']):ts.append([j,k,n]);break
 key=identity('uniform-ticket',role,i,s)
 assert r['ticket']==dict(n=len(ts),key=key,pick=random.Random(key).choice(ts)if ts else None)
 if role=='fight':
  donorrow=roomdata()[i];n=len(ts)
  assert donorrow['seed']==s and donorrow['reached']==n and donorrow['donor']==donor
  assert donorrow['rooms']==[str(e['entry']['act'])+'.'+f['room']for e,f in zip(w['ov_fights'],w['settled'])]
  assert [bool(f['win'])for f in w['settled']]==[True]*donorrow['kept']+[False]*donorrow['lost']
  assert donorrow['lost']==int(a['status']=='Death')
 elif i in v2()['groups']:
  remain=[t for t in ts if t!=r['ticket']['pick']];j=r['ticket']['pick'][0]
  same=[t for t in remain if t[0]==j];rng=random.Random(identity('v2','extra',i,s))
  chosen=[rng.choice(same)] if same else []
  others=sorted({t[0]for t in remain}-{j})
  if others:
   j2=rng.choice(others);pool=[t for t in remain if t[0]==j2]
   chosen+=rng.sample(pool,min(2,len(pool)))
  assert chosen==[t for h,t in extensions()if h==i]
 if donor=='L':c['donorActor']=c['actor'];c['actor']=0
 c['noTicket']+=int(not ts)
 return c
def checkroot(label,i,r):
 v=armfile(label,r['arms']['matrix']);a=v['a'];q=v['x'];w=a['world'];t=w['search_log'][v['k']]
 c=validate(a,lock()['arms']['P'],True)
 f,=w['settled'];at=t['step'];n=a['offset'];assert at==r['at']
 h,p=extensions()[i] if label=='more' else (i,lookup('supplyroot',i)['ticket']['pick'])
 s=lookup('supplyroot',h)
 assert a['seed']==r['seed']==s['seed'] and p[::2]==[r['j'],at]
 b=q['book'];path=b['pool'][b['parent']]['path']
 assert w['tape'][at:at+len(path)]==path and q['choice']['P']==b['parent']
 c.update(matrix(q,t,w['depth']['obs'][:at+1],w['tape'][:at],f['enc'],w['ov_fights'][0]['entry']['act'],f['room'],f['floor'],dict(v['proof'],offset=n)))
 return c
@lru_cache(1)
def order():return read(Q/'fight-map.gz')
def checkfight(i,r):
 s=lookup('supplyfight',r['ancestor']);assert s['seed']==r['seed'] and s['donor']==r['donor']
 assert order()[i]==[r['ancestor'],r['j']] and set(r['arms'])==set(lock()['arms'])
 assert r['j']<s['ticket']['n']
 if 'P'in r['arms']and r['donor']=='P'and r['arms']['P']['status']=='ok':assert r['arms']['P']['result']['win']==1
 c=Counter();seen=None
 for name,v in r['arms'].items():
  if v['status']!='ok':c['failed']+=1;continue
  a=armfile('fight',v);w=a['world'];cfg=lock()['arms'][name];c.update(validate(a,cfg,True))
  assert a['seed']==r['seed']and outcome(a)==v['result']and v['policy']==a['policy_ns']/1e9 and v['cpu']==a['cpu']/1e9
  common=[a['offset'],w['audit_root_public'],w['ov_fights'][0]]
  if seen is None:seen=common
  assert seen==common
  ds=w['por'].get('decisions',[]);events=[x for x in ds if 'index'in x]
  assert len(events)==v['depth']==len(v['proof'])<=2
  if name in ('P','Width'):assert not ds;continue
  killed=[]
  for q,receipt in zip(events,v['proof']):
   at=q['step'];t=next(t for t in w['search_log']if t['step']==at)
   assert q['parent']==t['chosen'] and not t['pending_root']and t['has_reference']
   assert not any(x['step']==at for x in w['por']['additional'])
   if q['decision']:
    assert q['decision']['mode']==('Top'if name=='Top'else'Race')
    assert q['decision']['k0']==1 and q['decision']['k']==2
   c.update(matrix(q,t,w['depth']['obs'][:at+1],w['tape'][:at],r['enc'],r['act'],r['room'],w['settled'][0]['floor'],dict(receipt,offset=a['offset'])))
   cert=q['certificate']
   if cert and not cert['waived']:
    assert v['result']['win']and w['settled'][0]['hp']==q['book']['pool'][q['chosen']]['win']
   if name!='Carry':assert not q['plans']and q['carry']==None
   if q['carry']!=None:
    assert any(x.get('child')==[q['public'],q['book']['pool'][q['carry']]['path']]for x in killed)
   killed=[x for x in q['rows']if x['j']==q['chosen']]
 return c
def checkvalue(tag,i,r):
 if tag=='value':
  src,local=('root',i)if i<384 else ('more',i-384)
  assert r['ancestor']==(i if i<384 else extensions()[local][0])
  t=lookup(src,local);x=armfile(src,t['arms']['matrix']);w=x['a']['world'];ev=x['x'];at=ev['step']
  routes={k:ev['book']['pool'][j]['path']for k,j in ev['choice'].items()};domain='evaluation';uid=i
  assert set(routes)==set(lock()['rootArms'])
 else:
  info=r['episode'];t=lookup('fight',info['i']);w=armfile('fight',t['arms'][info['arm']])['world'];at=info['step']
  ev=next(y for y in w['por']['decisions']if y['step']==at)
  routes={'due':ev['certificate']['path'],'risk':ev['book']['pool'][ev['chosen']]['path']}
  domain='waiver-'+str(info['i'])+'-'+str(at);uid=i
 assert r['entry']==t['entry'] if tag=='value'else True
 c=Counter();seen=set();n=16 if tag=='risk' else lock()['K_eval'];keys=set()
 for row in r['arms'].values():
  a=armfile(tag,row);v=a['a'];k=row['k'];key=identity(domain,uid,t['entry'],at,k)
  assert a['key']==row['key']==key and a['path']==row['path'] and a['names']==row['names']
  assert v['seed']==r['seed']==t['seed']
  keys.add(key)
  for name in row['names']:
   assert (name,k)not in seen and routes[name]==a['path']
   seen.add((name,k))
  if row['status']!='ok':c['failed']+=1;continue
  y=v['world'];assert y['depth']['root']==w['depth']['obs'][at]
  assert y['tape'][:at+len(a['path'])]==w['tape'][:at]+a['path']
  assert len(y['search_log'])==0 or y['search_log'][0]['step']==at+len(a['path'])
  assert outcome(v)==row['result']
  if tag=='risk'and 'due'in row['names']:assert row['result']['win']and row['result']['hp']==ev['certificate']['hp']
  c.update(validate(v,lock()['arms']['P'],True))
 assert len(keys)==n and len(seen)==n*len(routes)
 assert keys.isdisjoint({z['key']for z in ev['rows']if 'key'in z})
 return c
def process(task):
 gc.disable()
 label,lo,hi=task;c=Counter();p=Q/'review'/label/f'{lo}.json'
 if p.exists():return read(p)
 for i in range(lo,hi):
  r=lookup(label,i)
  assert i==r['i']
  if r['status']!='ok':c[r['status']]+=1;continue
  if label.startswith('supply'):x=checksupply(label,i,r)
  elif label in ('root','more'):x=checkroot(label,i,r)
  elif label=='fight':x=checkfight(i,r)
  else:x=checkvalue(label,i,r)
  c.update(x);c['units']+=1
 assert not c['actor']
 put(p,c);return c
def run(*labels):
 if not labels:labels=v2()['sequence']
 assert fh(X/'effective.json')==fh(Q/'effective.json')
 for label in labels:
  n=read(Q/'complete-fight.json'if label=='fight'else Q/'runs'/label/'done.json')['total'];c=Counter();check(2e9)
  jobs=[[label,i,min(i+8,n)]for i in range(0,n,8)]
  with ProcessPoolExecutor(6)as pool:
   for q in pool.map(process,jobs):
    c.update(q);check(2e9);progress('review',stage=label,done=sum(c[k]for k in ('units','native','absent')),total=n)
  assert not c['actor']
  put(Q/'review'/label/'done.json',c)
  print(label,dict(c),now())
