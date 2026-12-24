"""Second reader. Reload raw bindings, full step proofs, chance keys, segment memory and committed paths."""
from pobase import *
import tgtrial as tr,tgmetrics as m,poread,gc
def row(i,j,arm,z):
 a=z['record']; cfg=z['cfg']
 assert z['i']==i and z['j']==j
 status=a['status']
 out=dict(i=i,j=j,arm=arm,s=z['seed'],entry=z['entry'],status=status,ok=int(a['verified']))
 if not a['verified']:
  assert status in ('native','ActionLimit')
  return out
 w=a['world'];t=w['tg'];f=w['settled'][0];u=w['por']
 assert m.auditsteps(w,cfg)
 q=poread.one(a,cfg,z['offset'],True)
 assert q==z['count'] and not q['combat'] and not q['outside']
 assert all((k,r['ix'],r['menu'][r['ix']])==tuple(v)for k,(r,v) in enumerate(zip(t,f['actions'],strict=True)))
 assert w['audit_root_public']['board']==t[0]['b']
 assert all(r['event'] in ('C','deterministic','terminal','mechanism_rng','unknown_draw')for r in t)
 assert f['potions']==sum(r['menu'][r['ix']].startswith('DrinkPotion')for r in t)
 assert a['seed']==z['seed'] and a['service_s']>=a['wall']>=0
 calls=Counter()
 for h in w['search_log']:
  b=t[h['step']];u0=h['target'];n=u0['count']
  assert u0['root']==b['prior'] and h['actor']==h['order'][0]
  assert len(h['order'])==len(set(h['order']))==h['legal']
  assert n[7]==len(h['options']) and n[4]==h['legal']
  assert h['stats']['admitted']==h['legal']
  if cfg['detail_target']:assert len(u0['edges'])==h['stats']['steps'] and len(u0['labels'])==n[7]
  if cfg.get('changes')is not None:assert n[8+cfg['changes']]==0
  assert h['order']==list(dict.fromkeys(h['order'])) and b['ix']in h['order']
  available=set(range(len(b['menu'])))-{b['mask']}
  assert set(h['order'])<=available
  if 'changes'not in cfg:assert available==set(h['order'])
  if 'fixed'not in cfg:
   for k in available-set(h['order']):
    a0=m.action(b,k);mem=b['prior']['n']
    assert a0['kind']=='ordinary'and str(mem['id'])in a0['legal'] and str(mem['id'])!=a0['target'] and mem['used']==cfg['changes']
  info=h['stats'];lead=[l for l in h['prefixes']if not l['prefix']]
  pos=[l['actions'][0]for l in h['options']]
  calls.update(dict(physicalMenu=len(available),retained=h['legal'],att=n[0],narrow=n[1],blocked=n[2],rankNodes=n[3],triedAtt=n[5],triedNarrow=n[6],oneShift=n[8],twoShifts=n[9],
   rootsTried=info['root_tried'],optionHeads=len(set(pos)),attempts=info['attempts'],combatDup=info['duplicates'],known=info['known_draws'],
   cLeaves=sum(not o['end'].get('terminal')for o in h['options']),term=info['terminal'],firstReveals=len(lead),hasFirst=int(bool(lead)),fullBudget=int(info['steps']==cfg['cap']),
   fallbackOnly=int(m.code(h)=='fallback'),co=int('co'in h)))
  if cfg['detail_target']:
   ends=[sig(o['end']) for o in h['options']if not o['end'].get('terminal')]
   calls['publicC']+=len(set(ends))
  calls['real'+m.code(h)]+=1
  wins=[o['actions']for o in h['options']if o['end'].get('terminal')and o['end']['hp']>0]
  if wins:
   calls['couldWin']+=1
   if m.decision(w,h)['commit']not in wins:calls['delayWin']+=1
 for name in 'bc':
  l=a['result'][name+'_receipts']
  calls[name+'Applied']+=sum(bool(e['applied'])for e in l)
  calls[name+'Quotes']+=len(l)
 calls['head']=sum(v for k,v in u['cHead'].items()if k.endswith('/batch'))
 calls['legalMulti']=sum(any(len(m.action(r,k).get('legal',[]))>1 for k in range(len(r['menu']))if k!=r['mask'])for r in t)
 calls['shift']=sum(r['post']['n']['used']-r['prior']['n']['used']for r in t)
 calls['forced']=sum(r['post']['n']['forced']-r['prior']['n']['forced']for r in t)
 calls['newEnemy']=int(not set(x for r in t for x in r['ids'][1])<=set(t[0]['ids'][1]))
 names=[x['kind']for x in t[0]['b']['enemies']]
 calls['sameName']=int(len(set(names))<len(names))
 assert bool(f['hp'])==f['win']
 out.update(q);out.update(calls)
 out.update(hp=max(0,f['hp']),win=int(f['win']),room=f['room'],enc=f['enc'],hp0=f['entry'],act=w['ov_fights'][0]['entry']['act'],tape=sig(w['tape']),steps=w['steps'],
            service=a['service_s'],wall=a['wall'],cpu=1e-9*a['cpu'],proof=sig(a['proof']),open=sig(w['audit_root_public']))
 return out
def bundle(arg):
 gc.disable()
 tag,v=arg;p=Q/'trials'/tag
 slot,i,js,origin,arms,detail=v
 r=read(p/'index'/f'{i}.gz')
 assert len(r)==len(js)*len(arms)
 assert [(x[1],x[2]) for x in r]==[(j,k)for j in js for k in tr.schedule(slot,j,arms)]
 a=tr.source(i,origin);ans=[]
 for j in js:
  g=[v for v in r if v[1]==j];b=tr.poentry.encounter(a,j);worlds={};starts=set()
  for d,y,k,s,status,ref in g:
   assert d==i and y==j and s==a['seed']
   rec=read(resolve(ref,p))
   assert rec['seed']==s and rec['cfg']==tr.policy(k,detail)and rec['record']['status']==status and rec['origin']==origin
   assert rec['offset']==len(b['prefix'])and rec['entry']==b['hash']
   o=row(i,j,k,rec)
   if o['ok']:
    w=rec['record']['world'];assert w['ov_fights'][0]['entry']==b['public']
    starts.add(o['open'])
    worlds[k]=w
    if tag=='pilot'and k=='P':tr.checkold(b,rec['cfg'],rec['record'],i,j)
   ans.append(o)
  assert len(starts)<=1
  for k,w in worlds.items():
   if k not in ('P','F1','F'):continue
   par='P'if 'P'in worlds else 'F1'
   x=worlds[par]
   for a1,b1 in zip(w['tg'],x['tg']):
    assert a1['b']==b1['b']and a1['menu']==b1['menu']and a1['ids']==b1['ids']
    if a1['ix']!=b1['ix']:break
    assert a1['effects']==b1['effects'] and a1['event']==b1['event']
 return ans
def run(tag,workers='6'):
 p=Q/'trials'/tag;g=read(p/'done.json');t=clock();v=read(p/'start.json')['desc'];a=[];n=0
 assert len(v)==g['anc']
 with ProcessPoolExecutor(int(workers))as pool:
  for n,items in enumerate(pool.map(bundle,[(tag,u)for u in v]),1):
   a+=items
   if n%20==0:check();progress('second reader',tag=tag,anc=n,total=len(v),seconds=clock()-t)
 assert len(a)==g['n'] and Counter(o['status']for o in a)==g['status']
 put(Q/'read'/f'{tag}.gz',a)
 s=Counter(o['ok']for o in a)
 put(X/f'check-{tag}.json',dict(raw=bind(p/'done.json',Q),index=bind(Q/'read'/f'{tag}.gz',Q),rows=len(a),anc=len(v),passed=s[1],unresolved=s[0],reader=fh(HERE/'tgread.py')))
 print(now(),tag,n,len(a),s,round(clock()-t,1))
