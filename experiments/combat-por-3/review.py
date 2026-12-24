"""Raw receipt reader. Never calls a policy or consumes a producer's decisions as labels.
Inherited quote checks and dials from POR1/POR2, plus an independent physical ledger."""
from spec import *
import poread
def dials(w,z):
 p=w['por'];ct=Counter()
 steps={t['step']:t for t in w['search_log']}
 for j,t in steps.items():
  q=t['stats'];ct['physical']+=q['steps'];ct['dup']+=q['duplicates']
  assert q['steps']<=max(96,p.get('cap',0)) or p['mode']==0
  ends=set();reveals=set()
  for x in t['options']:
   path=tuple(x['actions']);ends.add(path)
   if x['end'].get('terminal'):ct['realEnd']+=1
   else:
    assert x['end']['phase']=='PlayerTurnStart'
    ct['C']+=1
  for x in t['prefixes']:
   if 'event' not in x:continue
   path=tuple(x['prefix']+[x['reveal_action']])
   assert path not in ends
   reveals.add(path)
   ct['deep' if len(path)>1 else 'instant']+=1
   ct[x['event']]+=1
  for path in ends:
   assert all(path[:b] not in reveals for b in range(1,len(path)+1))
  ct['roots']+=1;ct['roomsWithEvents']+=int(bool(reveals))
  ct['reference']+=int(t['has_reference']);ct['noOptions']+=int(not t['count'])
  ct['eligibleMenu']+=int(t['legal']>1)
  ct['physicalBudget']+=int(q['steps']==p['cap'])
  ct['errors']+=q['invalid']
  ct['known']+=q['known_draws']
  if 'co'in t:ct['hard']+=1
  if 'scores'in t:
   ct['scored']+=len(t['scores']);ct['lists']+=1
 for k in ['b','c']:
  for r in z[k+'_receipts']:
   ct[k+'Invoked']+=1;ct[k+'Applied']+=int(r['applied'])
   for v in r['samples']:
    ct[k+'Physical']+=v['physical']
 for d in p.get('additional',[]):
  j=d['step'];lane='contest'if 'option'in d else 'free'
  duel=lane=='contest'
  ct[lane+'Calls']+=1;ct[lane+'Menu']+=d['width']
  ct[lane+'Admit']+=len(d['actions'])-int(duel)
  ct[lane+'Priced']+=sum(y is not None for y in d['values'][int(duel):])
  changed=d['chosen']!=d['actions'][0]
  ct[lane+'Changed']+=changed
  if changed:
   assert w['tape'][j]==d['chosen']
   ct[lane+'Played']+=1;ct[lane+'Reopen']+=int(j+1 in steps)
  if duel:ct[lane+'Reveal']+=len(d['actions'])-1
  else:
   actions={o['reveal_action']for o in steps[j]['prefixes']if 'event'in o and not o['prefix']}
   ct[lane+'Reveal']+=len(actions.intersection(d['actions']))
  for batch in d['samples'][int(duel):]:
   for v in batch:ct[lane+'Physical']+=v['physical']
 return ct

RT='proposed now maybeDeep rejected linkedSteps shared side ranks observed missing phase identity power numeric illegal cost backup linked clean shorter reveal budget admitted pendingProxy'.split()
G='root primary plan extra credit fallback rescue wide light held clones supported boundary reserved omitted approx stop forks cut alt'.split()
RM='step nanos gen legal tried open class reason upgrade light protected cEnds bids wins direct deep known actual first triggers'.split()
def routes(w):
 for t,b,g in zip(w['search_log'],w['por']['roots'],w['por']['light']['routes'],strict=True):
  s=t['stats'];ends=[x['end']for x in t['options']]
  direct=deep=0
  for x in t['prefixes']:
   if 'event'in x:
    if x['prefix']:deep+=1
    else:direct+=1
  wins=sum(bool(x.get('terminal') and x['hp']>0)for x in ends)
  yield [t['step'],t['elapsed3'],t['generation_ns'],t['legal'],s['root_tried'],s['steps'],g['class'],g['reason'],g['upgrade'],g['light'],g['rescue'],sum(not x.get('terminal')for x in ends),len(t.get('scores',[])),wins,direct,deep,s['known_draws'],len(commit(t,w)),w['tape'][t['step']],s['chance']]
def calc(q):
 w=q['world'];z=q['result'];p=w['por'];f,=w['settled'];e,=w['ov_fights'];pr=q['proof'];np=z['native_profile']
 assert np['actor_calls']==np['actor_encoding_ns']==np['actor_forward_ns']==0
 d=dials(w,z);log=w['search_log'];gates=p['light']['routes'];v=Counter()
 for b,g,t in zip(p['roots'],gates,log,strict=True):
  v.update({k:g[k]for k in G});v.update({'rt_'+k:x for k,x in zip(RT,g['rt'],strict=True)})
  v.update({'class'+str(g['class']):1,'up'+str(g['upgrade']):1,'reason'+str(g['reason']):1})
  v.update(projectNs=g['ns'][0],dfsNs=g['ns'][1],rankNs=g['ns'][2],initNs=b[1][0],cloneNs=b[1][1],advanceNs=b[1][2],freeNs=b[1][3],contestNs=b[1][6],
   short=int(t['stats']['steps']<g['nominal']),tried=t['stats']['root_tried'],legal=t['legal'],rescued=int(g['rescue']>0),fallbackRoot=int(g['class']==3 or g['rescue']>0),
   elapsedNs=t['elapsed3'],genNs=t['generation_ns'],submittedMenu=t['count'],terminal=t['stats']['terminal'])
 cond=sum(d[k+'Physical']for k in ('b','c','free','contest'))
 calls=p['cHead'];host=z['host'];ct=Counter()
 for r in host['C_score'].values():ct.update(r)
 v.update(d);v.update(open=z['search_steps'],cond=cond,cRows=sum(x for k,x in calls.items()if k.endswith('/batch')),cBatch=sum(x for k,x in calls.items()if k.endswith('/calls')),
   cForward=ct['c_forward_ns'],cEncode=ct['c_encode_pack_other_ns'],cpu=q['cpu']*1e-9,policy=q['policy_ns']*1e-9,service=q['service_s'],play=q['wall'],
   proveS=q['service_s']-q['wall'],priceS=sum(y['price_sec']for y in p['additional']),DproofS=pr['extra']['seconds'],
   BproofS=pr['b_proof_s'],CproofS=pr['c_proof_s'],CinlineS=z['c_inline_proof_s'],hostDecode=host['decode_ns'],pipeNs=host['pipe_read_and_native_ns'],
   prefixNs=np['prefix_ns'],physicsNs=np['physics_ns'],steps=w['steps'],prefix=q['offset'],replayTape=pr['boundary']['steps']*2,
   realPlusCond=z['search_steps']+cond+w['steps'],rounds=len(f['cs']),fullSigns=int(bool(pr['settlement'])))
 assert v['open']==d['physical']==sum(v[k]for k in ('root','primary','plan','extra','fallback','rescue','wide'))
 board=w['audit_root_public']['board'];h=f['hp']if f['win']else 0
 return dict(ok=True,entry=f['entry'],maxhp=board['max_hp'],hp=h,win=int(f['win']),potions=f['potions'],room=f['room'],enc=f['enc'],act=e['entry']['act'],
    targets=sum(int(a['hp']>0)for a in board['enemies']),entrance=sig(w['audit_root_public']),tape=sig(w['tape']),**v)
def index(p,i,k,plan,h):
 r=read(p/'row'/f'{i}-{k}.json');obj=unpack(p/'private'/f'{i}-{k}.br',r['digest'])
 assert obj['plan']==r['plan']==h and obj['arm']==k==r['arm'] and obj['i']==i==r['i'] and obj['seed']==r['seed']==plan['seeds'][i-plan['ids'][0]]
 assert all(r[j]==v for j,v in obj['row'].items()) and r['units']==len(obj['data'])
 assert r['size']==(p/'private'/f'{i}-{k}.br').stat().st_size
 return obj
def task(arg):
 gc.disable();tag,g,s,pooln=arg;p=Q/'runs'/tag;plan=read(p/'plan.json');h=fh(p/'plan.json')
 base=plan['base'];k,arr=plan['groups'][g];isfight=base not in ('root','fight')
 b=read(p/'blocks'/f'{g}.json')
 assert b['plan']==h and [b['arm'],b['ids']]==[k,arr]
 out=[]
 for i in arr[s::pooln]:
  tm=time.process_time();tick=clock();obj=index(p,i,k,plan,h)
  cfg=plan['cfgs'][k if isfight else obj['role']]
  rows=[];batch=[];proof=Counter();tapes=[];counts=Counter();j=0
  for q,c in zip(obj['data'],obj['configs'],strict=True):
   assert q['seed']==obj['seed']and c==dict(cfg,**({'tx_force':c['tx_force']} if base=='Droot'else{}))
   if not q['verified']:
    assert q['status']in ['native','ActionLimit'];rows.append(dict(ok=False,status=q['status']))
    counts['bad']+=1;tapes.append([q['status']]);batch.append([]);continue
   ck=checkall(q,c,isfight);proof.update(ck)
   w=q['world'];f=w['settled'];j+=len(f)
   counts.update(ok=1,roots=len(w['search_log']),steps=len(w['tape']),cpu=q['cpu'],open=ck['actions'])
   tapes.append([w['status']if q['status']!='ActionLimit'else q['status'],sig(w['tape']),f[-1]['hp']if f else None,sum(m['potions']for m in f),ck['roots'],q['cpu']])
   if isfight:
    rows.append(calc(q));batch.append(list(routes(w)))
   else:rows.append(dict(ok=True,rooms=len(f),cpu=q['cpu']*1e-9,roots=ck['roots'],steps=len(w['tape'])))
  r=obj['row']
  assert r['observer']==sig(tapes) and r['counts']==counts and r['fights']==j
  out.append(dict(i=i,arm=k,role=r['role'],seed=r['seed'],sample=r['sample'],units=r['units'],fights=j,rows=rows,rm=batch,check=proof,
    readCpu=time.process_time()-tm,reader=clock()-tick))
 return out
def unpacked(tag):
 p=Q/'review'/tag;stats=read(p/'done.json')
 for i in range(len(stats['blocks'])):yield from read(p/f'{i}.gz')
def run(tag,workers='8',*args):
 gc.disable();check();start=clock();p=Q/'runs'/tag;plan=read(p/'plan.json');d=Q/'review'/tag
 x=read(p/'done.json');h=fh(p/'plan.json');assert h==x['plan'] and not(d/'done.json').exists()
 groups=plan['groups'];w=int(workers)
 # Homogeneous blocks, separately timed including cold start and publication.
 blocks=[];proof=Counter();count=Counter();seen=set()
 with ProcessPoolExecutor(w)as pool:
  list(pool.map(time.sleep,[.06]*w));cold=clock()-start
  for g,(k,arr)in enumerate(groups):
   if paused():return
   if not g%8:check();progress('review',tag=tag,block=g+1,total=len(groups))
   t=clock();path=d/f'{g}.gz'
   parts=list(pool.map(chunk,[(tag,g,s,w)for s in range(min(len(arr),w))]))
   out=sorted((z for batch in parts for z in batch),key=lambda z:z['i'])
   assert [z['i']for z in out]==arr
   for z in out:
    assert (z['i'],k) not in seen;seen.add((z['i'],k))
    count.update(units=z['units'],fights=z['fights'],bad=sum(not r['ok']for r in z['rows']));proof.update(z['check'])
   if path.exists():
    assert [stable(a)for a in out]==[stable(a)for a in read(path)]
   else:put(path,out)
   blocks.append(dict(k=k,duration=clock()-t,cpu=sum(z['readCpu']for z in out),units=sum(z['units']for z in out),n=len(arr),
     bytes=path.stat().st_size,ids=arr))
 assert len(seen)==x['transactions']and all(x[k]==count[k]for k in ['bad','units','fights'])
 report=dict(tag=tag,plan=h,check=proof,totals=count,seconds=clock()-start,cold=cold,blocks=blocks,metrics=RM,at=now())
 put(d/'done.json',report);print(tag,now(),count,round(report['seconds'],2),sum(z['bytes']for z in blocks),proof)
def chunk(params):return task(params)
def stable(r):return {k:v for k,v in r.items()if k not in ('reader','readCpu')}
