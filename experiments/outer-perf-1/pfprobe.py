"""Cold reverse order official entrance. These elapsed times never count as production."""
from pfbase import *
def formal(seed,base,tag):
 import bv
 from OuterRoute import Official
 beg=clock()
 with Official()as session:w,r=session.actual(seed,trace=True)
 rawfile=base/f'pilot/{seed}-L.gz'
 a=read(rawfile)
 assert r['verified'] and r['signature']==a['signature'] and r['verification']==a['verification']=='FULL'
 assert r['model_requests']==[x for x in a['model_requests']if x['kind']!='card']
 fields=['ov_fights','ov_end','tape','rows','od_entries','act2_milestones','maps','settled','cards','hash','steps','world','status']
 for name in fields:assert w[name]==a['world'][name],(seed,name)
 assert r['proof']['counts']==a['proof']['counts'] and r['proof']['boundary']==a['proof']['boundary']
 for k in 'bc':
  v=[s for row in r[k+'_receipts'] for s in row['samples']]
  from pfquotes import account
  good,blocked=account(r[k+'_receipts'],k,r['proof']['counts'])
  assert len(v)==good+blocked
 score={}
 if tag!='initial':
  from pfsem import require,receipt_core
  from od1_replay import observe
  playback=observe(a,True)
  e=read(base/f'receipts/{seed}.gz')
  v=receipt_core(e)
  for k,obj in [('search',w['search_log']),('b',r['b_receipts']),('c',r['c_receipts'])]:
   require(v[k],receipt_core(dict(e,**{k:obj}))[k],[seed,k])
  changes=[]
  for f in w['settled']:
   for (_,x,*_),(step,y,*_)in zip(f['cs'],f['cs'][1:]):
    if not x.get('bag')and not x.get('top')and not x.get('bottom')and y.get('bag')and len(x['discard'])>len(y['discard']):
     changes.append(step)
  score=dict(hands=len(playback['hands']),hand_digest=sig(playback['hands']),search=len(v['search']),actor_fallback=r['actor_fallback'],
    other_card=sum(m['kind']=='card'and m['reason']!='candidate' for m in a['model_requests']),empty_to_bag=changes,
    rooms=Counter(f"{f['entry']['act']}/{f['room']}" for f in w['ov_fights']),potions=sum('DrinkPotion'in row[7]for row in playback['hands']))
 out=Q/'official'/tag/f'{seed}.gz'
 put(out,dict(w=w,r=r))
 return dict(seed=seed,match=fields,trace=bind(out,Q),signature=a['signature'],seconds=clock()-beg,coverage=score,steps=w['steps'],battles=len(w['ov_fights']),counts=r['proof']['counts'])
def run(tag):
 verify()
 if tag=='initial':seeds=plans()['smoke'][:2];base=U
 else:
  from pfhost import affinity
  affinity(m=255)
  base=run_path('steady' if tag=='rejected'else tag)
  if tag=='rejected':
   import pfquotes
   tests=pfquotes.negatives()
   seeds=[v['seed']for v in read(Q/'audits/steady.gz')['worlds']if v.get('b_rejected')or v.get('c_rejected')]
   assert len(seeds)==3
   put(Q/'tests/quote-negatives.json',dict(tests=tests,code=fh(HERE/'pfquotes.py'),old=bind(E/'outer-replay-4/rp_check4.py',W)))
  else:seeds=read(base/'start.json')['keys'][:8]
  assert (base/'done.json').is_file()
 print('official',tag,seeds[::-1],now())
 result=[formal(s,base,tag)for s in reversed(seeds)]
 put(Q/'official'/tag/'review.json',result)
 print(now(),len(result),sum(x['battles'] for x in result))
