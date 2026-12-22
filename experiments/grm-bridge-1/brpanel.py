"""Select before branching. Each opportunity stream stays inside its own ancestor."""
from brbase import *
from brold import query
def source(r):
 p=(V if r['parent']=='V'else U)/r['path']
 assert fh(p)==r['source'];return read(p)
def public(q):
 import public8 as pub
 from od_models import qualify
 assert qualify(q)=='candidate'
 d=q['decision'];p=pub.visible(q)
 assert [x['id']for x in d['candidates']]==[0,1,2,3]
 assert d['candidates'][3]['action'].endswith('None }')
 return dict(pre=p,states=pub.builds(p,d['candidates']),seen=q['seen'],progress=pub.progress(p,q['nodes']))
def context(r):
 a=source(r);q=query(a,r['step']);assert sig(q)==r['query']
 return public(q)
def target(v,scope,j,k,grow=False):
 import public8 as pub
 p=v['pre'];route=(j*2+k//2)%3 if not grow else j%3
 u=rng('target',scope,j,k,int(grow));mt=pub.targets(p)
 if route==0:
  law=pub.first_mixture(p,v['seen'])
  enc=str(u.choice([s for s,f in law],p=[f for s,f in law]))
 elif route==1:enc=mt[1+int(u.integers(3))]
 else:enc=mt[-1]
 return dict(room=['ordinary','elite','boss'][route],enc=enc,hp=('actual' if grow or k%2==0 else 'full'),key=pair(scope,(9000 if scope=='fit'else 640 if scope=='pilot'else 128 if scope=='discovery'else 0)+8*j+k if grow else 4*j+k))
def prefix(a,steps,indices):
 items=[];w=a['world'];last=steps[0]
 for t,i in zip(steps,indices,strict=True):
  q=query(a,t)
  items.append(dict(step=t,act=q['public']['act'],gap=w['tape'][last:t],pick=i))
  last=t
 assert len(set(x['act']for x in items))==1
 return dict(origin=a['seed'],prefix=w['tape'][:steps[0]],rp6=dict(domain='bv8',adjacent=True,items=items))
def request(base,t):
 return dict(base,bv8=True,seed=t['key'][0],key=t['key'][1],enc=t['enc'],hp=t['hp'],act2_standard=base['rp6']['items'][0]['act']==2)
def check_source(p,a,instances=False):
 for k in ('region','act','floor','ascension','monster_visits','elite_visits','deck','native_counters','relics','potions','potion_slots','hp','max','belt','gold'):
  assert p[k]==a[k],k
 if instances:assert p['instances']==a['instances']
 assert a['boss']in (None,p['boss'])
def panel_task(r,j,ks=4):
 a=source(r);t=r['step'];q=query(a,t);v=public(q)
 assert sig(q)==r['query']and r['base']==q['decision']['base']
 cond=[target(v,r['section'],j,k)for k in range(ks)]
 styles=[dict(name=str(i),state=d,base=prefix(a,[t],[i]))for i,d in enumerate(v['states'])]
 return dict(summary=dict(source=r,view=v),groups=[dict(targets=cond,styles=styles)])
def helper():
 from multiprocessing.util import Finalize
 x=lock('helper');p=U/x['binary']['path'];assert fh(p)==x['binary']['hash']
 z=read(R/'configs/rep-battle-official.json')['outside']
 for k in ('outside','outside_metadata'):assert fh(A/z[k]['path'])==z[k]['sha256']
 pr=subprocess.Popen([p,'stream',R/'experiments',(A/z['outside']['path']).parent],cwd=R,stdout=subprocess.PIPE,stdin=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
 def close():
  pr.stdin.close();pr.stdout.close();pr.wait(timeout=30)
 Finalize(None,close,exitpriority=18)
 def call(j):
  pr.stdin.write(raw(j)+b'\n');pr.stdin.flush()
  line=pr.stdout.readline();assert line,'legacy helper stopped'
  return orjson.loads(line)
 return call
def supported(v):
 p=v['pre'];n=len(p['deck'])
 for i,x in enumerate(v['states']):
  if x['deck'][:n]!=p['deck']or len(x['deck'])!=n+int(i!=3):return 'deck_hook'
  if any(x[k]!=p[k]for k in ('gold','hp','max','relics','potions','potion_slots','belt','native_counters')):return 'resource_hook'
 return None
@lru_cache(None)
def scorer():
 import bv,od_live
 n=od_live.nv.p.native
 ref=read(R/'configs/rep-battle-official.json')['outside']['card_rewards']
 assert ref['step']==32000 and fh(A/ref['path'])==ref['sha256']
 model=n.model_from(A/ref['path'],'cpu')
 def score(v,a,t):
  w=a['world'];r=next(x for x in w['rows']if x['step']==t)
  template=r['opts'][3]
  cards=[];ids={};states=[]
  for p in v['states']:
   deck=[]
   for c in p['deck']:
    k=sig(c)
    if k not in ids:ids[k]=len(cards);cards.append(c)
    deck.append(ids[k])
   states.append(dict(template,deck=deck,gold=p['gold'],hp=p['hp'],max=p['max']))
  fam=n.learning.Family(cards,w['maps'][:template['map']+1])
  st=[fam.state(s)for s in states];fam.finish()
  y=n.learning.probability(model,[(fam,s)for s in st],'cpu')
  return dict(pick=int(np.argmax(y)),scores=y.tolist())
 return score
def parity(scope='pilot'):
 import bv,public8
 call=helper();total=[];ex=Counter()
 for r in read(U/f'design/{scope}.gz'):
  a=source(r)
  for row in public8.candidates(a):
   t=row['step'];q=query(a,t);v=public(q)
   if reason:=supported(v):ex[reason]+=1;continue
   out=call(prefix(a,[t],[3]))
   assert 'failure'not in out,(t,out)
   check_source(v['pre'],out['pre'],True)
   assert [c['stored']for c in out['audit'][0]['checks']][:3]==[s['deck'][-1]for s in v['states'][:3]]
   total.append([r['seed'],t,q['decision']['base'],(pred:=scorer()(v,a,t))['pick'],pred['scores']])
   if total[-1][2]!=total[-1][3]:print('mismatch',total[-1]);break
  if len(total)>=100 or total[-1][2]!=total[-1][3]:break
 assert all(x[2]==x[3]for x in total)
 put(U/'helper/test.gz',total)
 print(len(total),ex)
if __name__=='__main__':
 with job():parity()
