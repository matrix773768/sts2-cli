"""Second reader: direct raw tapes and value receipts. No collector or policy imports."""
from pobase import *
from statistics import fmean
import numpy as np
def sample(seed,j,tag,i):
 args=('conditional-sample',f'{seed}:{j}',tag,i)
 b=hashlib.blake2b(repr(args).encode(),person=b'REP18_CHANCE0',digest_size=16).digest()
 return int.from_bytes(b[:8],'little')>>1
def decode_quotes(a,offset,opened):
 w=a['world'];run=a['result'];p=a['proof'];cc=p['counts'];seed=a['seed'];tape=w['tape']
 out=Counter()
 def group(rows,step,tag,first):
  vals=[]
  for i,y in enumerate(rows):
   assert y['key']==sample(seed,offset+step,tag,i) and y['search']==0
   out['samples']+=1
   if not y['verified']:
    assert y.get('failure')and not y.get('proof')
    if y['failure']=='ConditionalPublicMismatch':assert not y['physical']and not y['actions'] and y['rejected_public_fields']
    out['rejected']+=1;continue
   assert len(y['actions'])==y['physical'] and y['actions'][0][1]==first and not y.get('failure')
   assert math.isfinite(y['quote'])and y['proof']['status'].startswith('verified')
   assert len(y['proof']['sha256'])==64
   if y['status']=='FirstC':
    assert y['first_c']['step']==y['physical']-1 and y['first_c']['board']['phase']=='PlayerTurnStart'
   else:assert y['terminal']['hp']==y['hp']==y['quote']
   vals.append(y['quote']);out['submitted']+=1
  return fmean(vals)if vals and len(vals)==len(rows)else None
 for k in 'bc':
  quotes=run[k+'_receipts'];assert len(quotes)==cc.get(k+'_quotes',0)
  n=out['submitted']
  for u in quotes:
   j=u['step'];z=opened[j]
   assert u['actor']==z['actor']
   if k=='b':
    assert not z['has_reference']and u['chosen']<z['count']and len(u['samples'])==2
    v=group(u['samples'],j,'actual-intervention',u['actor'])
    assert u['quote']==v
    assert u['applied']==(v is not None and z['scores'][u['chosen']]-v>1)==('chance_override'in z)
    if u['applied']:
     assert u['path']==z['options'][z['chance_override']]['actions']
     assert tape[j:j+len(u['path'])]==u['path'][:len(tape)-j]
   else:
    assert z['count']==0 and len(u['samples'])==2*len(u['candidates'])and len(u['candidates'])<=4
    vals={};by={}
    for m in u['candidates']:
     name=m['id'];by[name]=m['path'][0]
     block=[r for r in u['samples'] if r['candidate']==name]
     assert [r['i']for r in block]==[0,1]
     v=group(block,j,'rep18-chance2-online-C',by[name])
     if v is not None:vals[name]=v
    assert by['F']==z['actor'] and vals==u['estimates']
    best=max(vals,key=vals.get)if 'F'in vals else 'F'
    if best!='F'and vals[best]-vals['F']<=1:best='F'
    assert tape[j]==u['chosen']==by[best] and u['applied']==(best!='F')
  assert out['submitted']-n==cc.get(k+'_submitted',0)==cc.get(k+'_passed',0)
  out[k+'Passed']=out['submitted']-n
 n=out['submitted'];extra=p.get('extra',{});m=out['rejected']
 for u in w['por'].get('additional',[]):
  j=u['step'];z=opened[j]
  assert u['chosen']==tape[j] and not any(k in z for k in ['chance_override','first_override'])
  vals=[]
  duel='option'in u
  if duel:
   ix=u['option']
   if 'co'in z:assert [u['preNear'],ix]==z['co']['local'][:2]
   else:assert u['preNear']==ix
   assert z['has_reference']and u['actions'][0]==z['options'][ix]['actions'][0]
   assert not any(o['end'].get('terminal')and o['end']['hp']>0 for o in z['options'])
   assert not u['samples'][0]
   vals.append(z['scores'][ix])
   revealed={o['reveal_action']for o in z['prefixes']if o.get('event') and not o['prefix'] and o['binding']['kind']in ('potion','card')}
   assert set(u['actions'][1:])<=revealed
   if u['chosen']==u['actions'][0]:assert z['chosen']==ix
   else:assert z['por_replaced']==z['score_only']==ix and 'chosen'not in z and z['por_decision']==u['chosen']
   out['duels']+=1
   out['displaced']+=int(u['chosen']!=u['actions'][0])
  else:
   assert u['actions'][0]==z['actor'] and u['chosen']==z['por_decision']and 'chosen'not in z
  assert 2<=len(u['actions'])==len(set(u['actions']))<=8
  for i,batch in zip(u['actions'][int(duel):],u['samples'][int(duel):],strict=True):
   assert [s['key']for s in batch]==u['keys']
   vals.append(group(batch,j,'rep18-chance2-por-contest-v1'if duel else 'rep18-chance2-por-open-v1',i))
  assert vals==u['values']
  b=0
  if vals[0]is not None:
   for i,v in enumerate(vals):
    if v is not None and v>vals[b]:b=i
   if vals[b]-vals[0]<=u['margin']:b=0
  assert u['actions'][b]==u['chosen']
  out['additional']+=1;out['override']+=int(b!=0)
 assert out['submitted']-n==extra.get('submitted',0)==extra.get('passed',0)
 assert out['rejected']-m==extra.get('rejected',0)
 out['dPassed']=out['submitted']-n
 return out
def one(a,cfg,offset=0,encounter=False):
 w=a['world'];r=a['result'];p=a['proof'];h=w['por'];c=p['boundary']
 assert a['verified']and a['verification']=='FULL'and not r['invalid'] and p['actual']and p['outside']
 assert w['world']==a['seed'] and w['tape']==r['tape']and w['steps']==len(w['tape'])
 assert c['steps']==offset+w['steps']<=2500 and c['end']==w['ov_end']and c['death']==(a['status']=='Death')
 assert w['status']==('Truncated'if a['status']=='ActionLimit'else a['status'])
 if encounter:
  assert a['offset']==offset and len(w['settled'])==1
  assert p['trace']['settlements'][-1]==[c['steps']-1,w['settled'][0]['hp']]
  assert w['audit_root_public']['board']['hp']==w['settled'][0]['entry']
 else:
  assert c['milestones']==w['act2_milestones']
  assert a['network']=='45c6a9c5f59f9c0257c990f81254a11367d89f509bf22d515e9988f8a10edc96'
  assert a['status']in ('Boss2Clear','Death','ActionLimit')
  if a['status']=='ActionLimit':assert c['steps']==2500
 for f,e in zip(w['settled'],w['ov_fights']):
  assert f['entry_step']==e['step']and f['room']==e['room']and f['enc']==e['enc']
  assert all(w['tape'][j]==i for j,i,_ in f['actions'])
  assert (f['hp']>0)==f['win']
 for z in w['rows']:
  if 'ov'in z:
   assert w['tape'][z['step']]==z['action']!=z['mask'] and 0<=z['action']<len(z['menu'])
 by={e['step']:e['entry']['act']==2 and e['room'] in ('Boss','Elite') for e in w['ov_fights']}
 paid=h['paid'];mode=cfg['mode']
 assert h['mode']==mode and h['cap']==cfg.get('cap',0)and h['variant']==cfg.get('variant',0)
 assert h['counts']==[sum(x[1]for x in paid[1:]),paid[0][1]]
 assert paid[0][1]+paid[1][1]+paid[2][1]+paid[7][1]==w['profile1']['actor_calls']
 if mode==2:
  assert not h['counts'][0] and not any(x[2]or x[3]for x in paid[1:])
 opened={};calls=Counter()
 for t,b in zip(w['search_log'],h['roots'],strict=True):
  j=t['step'];assert j not in opened and b[0][0]==j and (b[0][1] in by)
  opened[j]=t
  hard=by[b[0][1]];stats=t['stats'];cap=cfg.get('cap')or 96
  if cfg.get('tier'):
   n,targets,energy=t['por_limit']
   want=cap if targets>=2 and t['legal']>=6 and energy>=1 else min(cap,144)if t['legal']>=10 and energy>=3 else 64 if cfg['tier']==2 and t['legal']<=5 and energy<=1 else min(96,cap)
   assert 0<stats['steps']<=n==want
   if h['public']:
    board=h['public'][len(opened)-1]['board']
    assert sum(e['hp']>0 for e in board['enemies'])==targets and board['energy']==energy
   calls['cap'+str(n)]+=1
  else:assert 'por_limit'not in t
  assert 0<stats['steps']<=cap and not stats['invalid']
  assert ('co'in t)==hard
  if hard:
   assert t['co']['actor']==(0 if cfg.get('identity')else 26121911)
   assert t['co']['limit']==(cap if cfg.get('identity')else 96)
   if mode==2:assert not any(t['co']['calls'])
  opts=t['options'];n=t['count']
  assert len(opts)==n and all(x['actions']for x in opts)
  assert stats['has_reference']==t['has_reference']==any(o['reference']for o in opts)
  if n>=2:
   assert len(t['scores'])==n and all(math.isfinite(x)for x in t['scores'])
  ix=t.get('chance_override',t.get('chosen'))
  if 'deep_pick'in t:
   assert 'chosen'in t and cfg['live'] and not any(v['step']==j for v in h['additional'])
   ix=t['deep_pick'];assert 0<=ix<n and t['has_reference']
  if ix is not None:
   actions=opts[ix]['actions']
   assert w['tape'][j:j+len(actions)]==actions[:w['steps']-j]
   calls['executed']+=1
  else:
   pick=t.get('por_decision',t.get('first_override',t['actor']))
   assert w['tape'][j]==pick
   calls['replans']+=1
  assert b[3]==(ix is not None)
  calls['actions']+=stats['steps'];calls['branches']+=b[2][1]
  calls['uniqueDepth']+=b[2][0];calls['menus']+=n;calls['unpriced']+=int(n<2)
  calls['fallback']+=int(ix is None and 'first_override'not in t and 'por_decision'not in t)
  calls['frontier']+=stats['budget_frontiers'];calls['barriers']+=stats['chance']
  calls['generation']+=t['generation_ns']
 assert len(opened)==len(w['search_log'])==paid[1][0]
 assert calls['actions']==r['search_steps'] and calls['branches']==paid[3][1]+paid[4][1]
 assert calls['uniqueDepth']==paid[3][0]+paid[4][0]
 if mode==0:assert calls['branches']==calls['uniqueDepth']
 calls.update(decode_quotes(a,offset,opened))
 for z in h.get('anchors',[]):
  q=opened[z['step']]
  assert z['tick']<q['stats']['steps'] and 2<=z['price']<=20
  assert [q['options'][i]['actions'] for i in z['indices']]==z['paths']
  assert len(z['indices'])==len(z['values'])
  if cfg.get('anchor')==4:
   v=z['values'];r=max(v)
   assert z['extra']==[round(85*max(0.,min(1.,(b-r+min((r-min(v))/2,4.))/4.)))for b in v]
   calls['feedback']+=1
   calls['feedbackRows']+=len(v)
   calls['feedbackChanged']+=int(max(z['extra'])>0)
   calls['feedbackClock']+=z['cost']
 calls.update(raw=1,roots=len(opened),combat=h['counts'][0],outside=h['counts'][1],fights=len(w['ov_fights']),drinks=sum(f['potions']for f in w['settled']))
 return calls
