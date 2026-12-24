"""Pre-release integrity checks derived from POR reader. No independent proof implied."""
from common import *
import math, spec
from statistics import fmean
def sample(seed,j,tag,i):
 args=('conditional-sample',f'{seed}:{j}',tag,i)
 b=hashlib.blake2b(repr(args).encode(),person=b'REP18_CHANCE0',digest_size=16).digest()
 return int.from_bytes(b[:8],'little')>>1
def decode_quotes(a,offset,opened):
 w=a['world'];run=a['result'];seed=a['seed'];tape=w['tape']
 out=Counter()
 def group(rows,step,tag,first):
  vals=[]
  for i,y in enumerate(rows):
   assert y['key']==sample(seed,offset+step,tag,i) and y['search']==0
   out['samples']+=1
   if y.get('failure'):
    assert y.get('failure')and not y.get('proof')
    if y['failure']=='ConditionalPublicMismatch':assert not y['physical']and not y['actions'] and y['rejected_public_fields']
    out['rejected']+=1;continue
   assert len(y['actions'])==y['physical'] and y['actions'][0][1]==first and not y.get('failure')
   assert math.isfinite(y['quote'])
   assert [u[0] for u in y['actions']]==list(range(y['physical']))
   if y['status']=='FirstC':
    assert y['first_c']['step']==y['physical']-1 and y['first_c']['board']['phase']=='PlayerTurnStart'
   else:assert y['terminal']['hp']==y['hp']==y['quote']
   vals.append(y['quote']);out['submitted']+=1
  return fmean(vals)if vals and len(vals)==len(rows)else None
 for k in 'bc':
  quotes=run[k+'_receipts']
  n=out['submitted']
  for u in quotes:
   j=u['step'];z=opened[j]
   assert u['entry']==max(e['step'] for e in w['ov_fights'] if e['step']<=j) and u['room']==next(e['room'] for e in w['ov_fights'] if e['step']==u['entry'])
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

  out[k+'Passed']=out['submitted']-n
 n=out['submitted'];m=out['rejected']
 for u in w.get('por',{}).get('additional',[]):
  j=u['step'];z=opened[j]
  assert u['entry']==max(e['step'] for e in w['ov_fights'] if e['step']<=j) and u['room']==next(e['room'] for e in w['ov_fights'] if e['step']==u['entry'])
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
   assert len(batch)==2 and [s['key']for s in batch]==u['keys']
   vals.append(group(batch,j,'rep18-chance2-por-contest-v1'if duel else 'rep18-chance2-por-open-v1',i))
  assert vals==u['values']
  b=0
  if vals[0]is not None:
   for i,v in enumerate(vals):
    if v is not None and v>vals[b]:b=i
   if vals[b]-vals[0]<=u['margin']:b=0
  assert u['actions'][b]==u['chosen']
  out['additional']+=1;out['override']+=int(b!=0)

 out['dPassed']=out['submitted']-n
 return out

def actual(a,tr):
    w=a['world']
    assert tr['hash']==w['hash'] and tr['steps']==w['steps']
    assert tr['end']==w['ov_end'] and tr['death']==(w['status']=='Death')
    assert tr['milestones']==w['act2_milestones']
    for f,g,e in zip(w['settled'],tr['settled'],w['ov_fights'],strict=True):
        assert g['permanent']==e['entry']
        expected=dict(f,deck=[w['cards'][i] for i in f['deck']])
        assert expected=={k:v for k,v in g.items() if k!='permanent'},[k for k in expected if g[k]!=expected[k]]
    for x,y in zip(w['rows'],tr['outside'],strict=True):
        assert all(x[k]==y[k] for k in ('step','menu','mask'))
        assert x['ov_pre']==y['pre'] and x['ov_post']==y['post']

def online(a,seed,b):
    w=a['world'];r=a['result'];t=w['tape'];n=len(t)
    assert seed==w['world']==a['seed'] and n==r['steps']==w['steps'] and t==r['tape']
    assert not r['invalid'] and r['arm']=='B2-NBC' and not w.get('attempted_tape')
    assert w['status']==a['status'] and w['status'] in ('BattleVictory','Boss1Clear','Boss2Clear','Death')
    offset=a.get('offset',0)
    assert 0<n<=2500-offset
    fp=0
    for v in t:
        assert type(v)==int and v>=0
        fp=(((fp<<7)&((1<<64)-1)) | (fp>>57))^v
    assert fp==w['hash']
    if b:
        assert b['hash']==sig([seed,b['prefix']]) and offset==len(b['prefix'])
        assert b['public']==w['ov_fights'][0]['entry'] and w['audit_root_public']['deck']==b['public']['deck']
        f,=w['settled']
        assert f['entry_step']==0 and f['before']==b['expected']['before']
        assert w['audit_root_public']['board']['hp']==b['entry'] and all(f[k]==b[k] for k in ('floor','enc','room','boss','entry'))
        assert not w['por']['counts'][0] and w['por']['cap']==192 and w['por']['variant']==6
        assert not r['native_profile']['actor_calls']
        cfg=spec.config('P')
        for z,g in zip(w['search_log'],w['por']['light']['routes'],strict=True):spec.checkgate(z,g,cfg)
    else:
        assert a['network']=='45c6a9c5f59f9c0257c990f81254a11367d89f509bf22d515e9988f8a10edc96'
        assert a['status'] in ('Death','Boss2Clear')
        assert bool(w['act2_milestones']['boss2'])==(w['status']=='Boss2Clear')
        assert len(a['inputs'])==len(a['model_requests'])
        for q,m in zip(a['inputs'],a['model_requests']):
            assert m['step']==q['step'] and m['choice']==t[m['step']] and m['base']==q['decision']['base']
    steps=[]
    for x in w['rows']:
        j=x['step'];steps.append(j)
        assert t[j]==x['action']!=x['mask'] and 0<=t[j]<len(x['menu'])
    by={}
    for f,e in zip(w['settled'],w['ov_fights'],strict=True):
        j=f['entry_step']
        assert e['step']==j==f['actions'][0][0] and all(f[k]==e[k] for k in ('enc','room','floor'))
        assert f['win']==(f['hp']>0)
        for i,(step,action,name) in enumerate(f['actions']):
            assert step==j+i and t[step]==action and name
            by[step]=e
            steps.append(step)
        assert f['potions']==sum(x[2].startswith('DrinkPotion') for x in f['actions'])
        assert all(x[0] in by and x[1]['phase']=='PlayerTurnStart' for x in f['cs'])
    assert sorted(steps)==list(range(n))
    assert (a['status']=='Death')==(not w['settled'][-1]['win'])
    opened={};covered=[]
    for z in w['search_log']:
        j=z['step'];e=by[j]
        assert j not in opened and z['legal']>0 and z['count']==len(z['options'])
        opened[j]=z
        hard=e['entry']['act']==2 and e['room'] in ('Boss','Elite')
        cap=192 if b else 96
        assert 0<z['stats']['steps']<=cap and not z['stats']['invalid'] and hard==('co' in z)
        if hard:assert z['co']['limit']==cap and z['co']['actor']==(0 if b else 26121911)
        if z['count']>=2:assert z['count']==len(z['scores']) and all(map(math.isfinite,z['scores']))
        path=spec.commit(z,w)
        if not ('chosen' in z or 'chance_override' in z):
            assert t[j]==z.get('por_decision',z.get('first_override',z['actor']))
        assert t[j:j+len(path)]==path
        covered.extend(range(j,j+len(path)))
    assert covered==sorted(by)
    assert r['search_steps']==sum(z['stats']['steps'] for z in opened.values())
    assert r['b_roots']==len(r['b_receipts']) and r['b_conditional_samples']==2*r['b_roots']
    assert r['b_overrides']==sum(v['applied'] for v in r['b_receipts'])
    assert r['c_overrides']==sum(v['applied'] for v in r['c_receipts'])
    ct=decode_quotes(a,offset,opened)
    for group in [r['b_receipts'],r['c_receipts'],w.get('por',{}).get('additional',[])]:
        assert len(set(z['step'] for z in group))==len(group)
    return ct

def without(d,*names):
    return {k:v for k,v in d.items() if k not in names}
def samples(rows):
    return [without(r,'verified','proof','native_profile') for r in rows]
def signatures(a):
    """Domain-separated hashes. Keep order in every action/menu/quote array."""
    w=a['world'];r=a['result']
    q={k:[dict(v,samples=samples(v['samples'])) for v in r[k+'_receipts']] for k in 'bc'}
    p=w.get('por',{})
    q['d']=[dict(without(v,'price_sec'),samples=[samples(g) for g in v['samples']]) for v in p.get('additional',[])]
    z=[without(v,'elapsed3','generation_ns') for v in w['search_log']]
    # Arrays paid[4] and roots[1], roots[2][4] are elapsed nanoseconds.
    gate=dict(routes=[without(g,'ns') for g in p.get('light',{}).get('routes',[])],
              roots=[[x[0],x[2][:4],*x[3:]] for x in p.get('roots',[])],paid=[x[:4] for x in p.get('paid',[])])
    fields=dict(actual=without(w,'por','search_log','inference_ns','restore_us','profile1'),
        search=z,inputs=[a.get('inputs'),a.get('model_requests'),a.get('network'),a['lanes']],
        pricing=q,gate=gate,ledger=without(r,'b_receipts','c_receipts','host','native_profile','verified','wall_s','c_inline_proof_s'))
    return {k:sig(v) for k,v in fields.items()}
def labels(w):
    return [dict(step=f['entry_step'],entry=f['entry'],hp=f['hp'],loss=f['entry']-f['hp'],
                 win=f['win'],potions=f['potions'],after=f['after']) for f in w['settled']]
