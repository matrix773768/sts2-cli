"""Holdout-bound eligibility and public-only plan identity. No evaluation labels here."""
from db import *
import brpanel as bp,brplay,brdata,brattest
from brpanel import helper,query,public,prefix,check_source,scorer,target,supported,source
from dphysical import root,specs,boots
from brgrowth import draw
def init():
 global call,player
 bp.pair=pair;call=helper();player=None
def view_after(out,v):
 s=out['pre'];p=dict(v['pre'],deck=s['deck'],instances=s['instances'])
 check_source(p,s,True)
 cc=out['audit'][-1]['checks'];assert all(y['adjacent']for y in cc)
 assert cc[3]['stored']is None
 return dict(v,pre=p,states=[dict(p,deck=p['deck']+[y['stored']])for y in cc[:3]]+[p])
def draft(job):
 k,j,r,cont=job
 dest=root(k,j,'tasks')
 if dest.exists():return fh(dest)
 a=source(r);t=r['step'];q=query(a,t);assert sig(q)==r['query']
 v=public(q);assert supported(v)is None
 n=r['take'];moves={};cache={};series=[];off=[]
 def inspect(steps,ix):
  token=sig([steps,ix])
  if token not in cache:
   z=call(prefix(a,steps,[*ix,3]))
   if 'failure'in z:raise ValueError(z)
   u=view_after(z,v)
   cache[token]=(u,sig(z['audit']))
  return cache[token]
 def pick(u,tag):
  key=sig([u,tag])
  if key not in moves:
   if tag=='L':out=scorer()(u,a,t);ch=out['pick']
   else:
    out=player.eval(u,tag);ch=out['choice']
   moves[key]=dict(tag=tag,view=u,scores=out['scores'],choice=ch)
  return moves[key]['choice'],key
 def path(name,steps,first=None,policy='L',second=None):
  ix=[];evidence=[];state=None
  for b in range(len(steps)):
   if b==0:u=v;audit=None
   else:
    u,audit=inspect(steps[:b+1],ix)
    check_source(state,u['pre'])
   force=first if b==0 else second if b==1 else None
   ch,key=(force,None)if force is not None else pick(u,policy)
   ix.append(ch);evidence.append([audit,key]);state=u['states'][ch]
  return dict(name=name,state=state,base=prefix(a,steps,ix),evidence=evidence)
 z=call(prefix(a,[t],[3]));assert 'failure'not in z
 check_source(v['pre'],z['pre'],True)
 assert pick(v,'L')[0]==r['base']
 for m,tail in enumerate(r['suffixes']):
  steps=[t,*tail]
  styles=[path('A0',[t],n),path('S0',[t],3),path('Ah',steps,n),path('Sh',steps,3),path('Ar',steps[:2],n,second=r['opportunity'][m]),path('Sr',steps[:2],3,second=r['opportunity'][m])]
  if m==0 and cont:styles.extend(path(policy,steps,policy=policy)for policy in ARMS)
  for z in styles:
   if len(z['evidence'])>1 and z['base']['rp6']['items'][1]['pick']!=3:
    assert len(z['state']['deck'])>len(v['pre']['deck'])
  ts=[target(v,r['section'],j,m*2+i,True)for i in range(2)]
  series.append(dict(styles=styles,targets=ts))
 put(dest,dict(summary=dict(source=r,view=v),groups=series,moves=moves))
 return fh(dest)

def freeze():
 v=lock('protocol');meta=lock('models');snap0=read(X/'baseline.json');s=snap()
 assert s['head']==HEAD and s['pins']==snap0['pins']
 assert old.lock('interim')['menuCount']==480 and old.lock('confirm')['no_outcome_updates']
 assert len(old.ids('menu'))>=480
 for t in meta['index'].values():assert bind(U/t['path'])==t
 for a in read(U/'retrain/paired/index.json'):
  for t in a['snapshots']:assert bind(U/t['path'])==t
 assert not (U/'tasks/menu').exists() and not (U/'tasks/growth').exists()
 code='db.py dmodel.py dfeature.py dplan.py dscore.py dlocal.py dphysical.py drun.py dmeasure.py'
 tag('holdout',dict(at=now(),files=files(code+' protocol.json streams.json early.json auto.json models.json'),test=v['test'],parentIdentity=old.lock('confirm')['identity'],order=old.ids('menu')[:480],role='parent menuIn prefix reallocated once for diagnostic only. Retire all slots and associated suffixes. No swaps.',status='frozen-before-qualification'))
 print('sealed',now(),fh(X/'holdout.json'))
def roster():
 a=lock('holdout');rows=[];history={int(v['seed'])for v in readtab('parents')}
 assert not history.intersection(a['order']) and len(set(a['order']))==480
 assert not set(a['order']).intersection(old.ids('growth')+old.ids('natural'))
 for i,(r,t)in enumerate(brplay.result('menuIn-0000')):
  s=a['order'][i];assert r[:2]==[s,'L']and t['verification']=='FULL' and t['seed']==s
  assert r[2]==f'menuIn/{s}-L.gz'and r[3]==fh(P/r[2])
  z=read(P/r[2]);brattest.proof(z);assert z['seed']==s
  k='menu'if i<352 else 'growth';j=i if k=='menu'else i-352
  rows.append(dict(seed=s,section=k,index=j,position=i,parent='U',old=None,path=r[2],source=r[3]))
 assert len(rows)==480
 tag('allocated',dict(rows=rows,at=now(),holdout=fh(X/'holdout.json')))
def plan(r):
 import bv
 j=r['index'];k=r['section'];dest=root(k,j,'tasks')
 if dest.exists():return bind(dest)
 if k=='menu':
  a=brdata.choose_parent(r)
  if a.get('blocked'):o=dict(summary=dict(source=a),blocked=a['blocked'],groups=[])
  else:
   o=bp.panel_task(a,j)
   if reason:=supported(o['summary']['view']):o.update(blocked=reason,groups=[])
 else:
  a=draw(r,j)
  if a is None:o=dict(summary=dict(source=r),blocked='insufficient same-act suffixes',groups=[])
  else:
   draft((k,j,a,False));return bind(dest)
 put(dest,o);return bind(dest)
def check(item):
 import single
 path=U/item['path'];assert bind(path)==item
 o=read(path);q0=o['summary']['source'];k=q0['section'];i=q0['index'];out=[]
 for g,j,q,s,n in specs(o):
  z=single.enter(q);a=z['fields']['trace']['source'];check_source(s,a)
  assert q['origin']==q0['seed']and a['ascension']==10 and q['bv8']
  assert q['act2_standard']==(a['act']==2)
  assert [q['seed'],q['key']]==pair(k,i*4+j if k=='menu'else i*8+2*g+j)
  assert q['hp']==('actual'if k=='growth' or j%2==0 else 'full')
  t=o['groups'][g]['targets'][j];assert t==target_checked(o['summary']['view'],k,i,g,j)
  if k=='growth':
   for key in ['hp','max','gold','relics','native_counters','belt','potions','potion_slots']:assert s[key]==o['summary']['view']['pre'][key]
   for name in n:
    it=q['rp6']['items'];assert it[0]['pick']==(q0['take']if name[0]=='A'else 3)
    if name[1]=='r':assert len(it)==2 and it[1]['pick']==q0['opportunity'][g]
    if name[1]=='h':assert [a0['step']for a0 in it][1:]==q0['suffixes'][g]
  out.append([sig(q),sig(z['entry']),sig(z['opening']),q['enc'],q['hp'],a['hp'],a['max']])
 p=root(k,i,'admission');put(p,dict(plan=item,receipts=out))
 return bind(p)
def target_checked(v,k,i,g,j):
 bp.pair=pair
 return target(v,k,i,j if k=='menu'else 2*g+j,k=='growth')
def batch(phase):
 lock('holdout');t=time.monotonic()
 if phase=='plan':
  a=lock('allocated')['rows'];start=init;f=plan
 else:
  a=lock('plan')['items'];start=boots;f=check
 checked=[]
 with ProcessPoolExecutor(4,initializer=start)as pp:
  for i,r in enumerate(pp.map(f,a,chunksize=2),1):
   checked.append(r)
   if i%48==0:update(phase,i,len(a),t)
 summary=[];logical=0
 for r in lock('allocated')['rows']:
  o=read(root(r['section'],r['index'],'tasks'));s=o['summary']['source']
  assert s['seed']==r['seed']
  m=sum(len(g['styles'])*len(g['targets'])for g in o['groups']);logical+=m
  summary.append(dict(slot=r['position'],seed=r['seed'],k=r['section'],idx=r['index'],step=s.get('step'),reason=o.get('blocked',''),suffixes=s.get('distinct'),take=s.get('take'),n=m,plan=fh(root(r['section'],r['index'],'tasks'))))
 if phase=='plan':tab('roster',summary)
 tag(phase,dict(at=now(),items=checked,n=logical,holdout=fh(X/'holdout.json')))
 print(phase,logical,Counter((r['k'],r['reason'])for r in summary),time.monotonic()-t)
if __name__=='__main__':
 with job():
  stage=sys.argv[1]
  if stage=='freeze':freeze()
  elif stage=='roster':roster()
  else:batch(stage)
