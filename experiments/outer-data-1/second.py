"""Second process reads both raw trajectory and published derivative. No builder imports."""
from foundation import *
def full(a):
 w=a['world'];p=a['proof'];b=p['boundary']
 assert a['arm']=='L' and a['model']is None and a['forced']is None
 assert a['verified']is True and a['verification']=='FULL'and p['actual']is True and p['outside']is True
 assert a['variant']==['Official','off','W']and a['network']=='45c6a9c5f59f9c0257c990f81254a11367d89f509bf22d515e9988f8a10edc96'
 assert a['result']['arm']=='B2-NBC'and a['result']['invalid']==0
 assert w['world']==a['seed'] and len(w['tape'])==b['steps']==w['steps']<=2500
 assert b['end']==w['ov_end'] and b['death']==(a['status']=='Death')
 assert w['status']==('Truncated'if a['status']=='ActionLimit'else a['status'])
 if a['status']=='ActionLimit':assert w['steps']==2500
 else:assert a['status']in ['Death','Boss2Clear']
 for s in ['b','c']:
  c=p['counts'];assert c.get(s+'_submitted',0)==c.get(s+'_passed',0)
 for lane in a['scoring']['adapted']:assert lane in ('2/Elite','2/Boss')
 assert all(tag==26121911 and limit==96 for step,tag,limit,n in w['hard'])
def outcome(a):
 w=a['world'];events=[None]*3
 for ent in w['od_entries']:
  assert w['tape'][ent['step']]==ent['edge']
  if ent['act']==2:
   assert events[1]is None;events[1]=ent['step']*4+2
 wins={}
 for f in w['settled']:
  if f['room']=='Boss'and f['win']:
   i=f['boss'];assert i in [1,2]and i not in wins
   last=f['actions'][-1][0]+1 if f['actions']else f['entry_step']
   assert last==w['act2_milestones'][f'boss{i}']['step']
   wins[i]=last;events[2*(i-1)]=last*4-1
 for i in (1,2):assert bool(w['act2_milestones']['boss'+str(i)])==(i in wins)
 complete=a['status']!='ActionLimit'
 assert (a['status']=='Boss2Clear')==(events[2]!=None)
 y=[1 if x is not None else (0 if complete else None)for x in events]
 assert events[1]is None or events[0]is not None and events[1]>events[0]
 assert events[2]is None or events[1]is not None and events[2]>events[1]
 return y,events+[len(w['tape'])*4]
def check_row(state,src,ledger,w,pair,add=None):
 act,public=pair
 assert src['act']==act
 assert src['boss']==ledger['boss'] and (not src['boss']or src['boss']==public)
 assert state['boss']==public and state['boss_visible']==bool(public)
 assert set(state)==set('deck cap slots relics potions hp max gold floor pos map moves boss phase act region ascension boss_visible'.split())
 assert state['region']==('Hive' if act==2 else src['region'])and state['act']==act and state['ascension']==10
 assert state['map']==ledger['map'] and 0<=state['map']<len(w['maps'])
 assert state['slots']==src['potion_slots']and state['cap']==src['belt']
 assert state['hp']==ledger['hp']
 if ledger['hp']!=src['hp']:assert src['phase']=='Combat'
 for k in ['relics','potions','pos','floor','max']:assert state[k]==src[k]
 cards=[w['cards'][i]for i in state['deck']]
 if add is None:
  assert cards==src['deck'] and state['gold']==src['gold']and state['phase']==src['phase']and state['moves']==src['moves']
 else:
  assert state['phase']=='AfterCardChoice'and state['moves']==[]
  assert cards==src['deck']+add[0]and state['gold']==src['gold']+add[1]
def rebuild(a,v,l,m,y):
 w=a['world'];full(a)
 z,times=outcome(a)
 assert l['events']==times and l['y']==z
 assert w['cards']==v['cards']and v['maps']==w['maps'] and m['changes']==y['changes']
 public={};timemap={step:point for step,point in y['changes']}
 for b in range(w['steps']+1):
  if b in timemap:current=timemap[b]
  public[b]=current
 for f in a['query']:assert f['boss']==public[f['step']][1]
 entries={r['step']:r for r in w['od_entries']}
 for i,e in entries.items():assert public[i]==[e['act'],e['boss']]
 index=[];general=[];picked=[];masks=[];menu=[];sums=Counter();gap=Counter()
 def verify(r,k,n,at,a0,native,actual,addition=None):
  j=len(index);st=v['states'][j];index.append([r['step'],k,n])
  s=r['ov_'+a0]
  check_row(st,s,r[a0],w,public[native],addition)
  if public[native][1]and not s['boss']:gap[str(s['act'])+'/'+('candidate'if k=='card'else k)]+=1
  if k!='card':general.append(j)
  elif actual:picked.append(j)
  if actual and a['status']!='ActionLimit':
   masks.append([z,[int(x is None or x>at)for x in times[:3]]])
  else:masks.append([[None]*3,[0]*3])
 for x,r in zip(y['rows'],w['rows'],strict=True):
  t=x['t'];s=r['ov_pre'];act=s['act'];n=w['tape'][t]
  assert n==r['action']and n!=x['mask']and t==r['step']
  verify(r,'pre',-1,t*4,'pre',t,True)
  sums[f'act{act}/decision']+=1
  physical=[i for i,mv in enumerate(x['actions'])if mv.startswith('PickCardReward {')and x['mask']!=i]
  if physical or s['phase']=='CardReward':
   doc=m['menus'][len(menu)];menu.append(t)
   skip=next((i for i in physical if x['actions'][i].endswith('None }')),None)
   assert [doc[k]for k in ('t','act','legal','skip','chosen','boss')]==[t,act,physical,skip,n,public[t][1]]
   sums[f'act{act}/menu']+=1
   if skip==n:sums[f'act{act}/skip']+=1
   if x['adds']is not None and n in physical:
    assert doc['projection']=='frozen_extended' and r['opts']and r['ov']['kind']=='card'
    assert r['ov']['base']==n
    sums[f'act{act}/projected']+=1
    if skip==n:sums[f'act{act}/skipProjected']+=1
    for i in physical:
     q=x['adds'][i];alt=r['opts'][i];pr=next(vv['projection']for vv in r['ov']['candidates']if vv['id']==i)
     assert [w['cards'][j]for j in alt['deck']]==pr['deck']==s['deck']+q[0]
     assert alt['gold']==pr['gold']==s['gold']+q[1]
     for k,val in r['pre'].items():
      if k not in ['gold','deck','phase','moves']:assert alt[k]==val
     assert alt['phase']=='AfterCardChoice'and not alt['moves']
     for k in ['hp','max','relics','potions','potion_slots','belt']:assert pr[k]==s[k]
     if i==n:assert all(r['ov_post'][k]==val for k,val in pr.items())
     verify(r,'card',i,t*4+1,'pre',t,i==n,q)
   else:assert not r['opts'] and doc['projection']!='frozen_extended'
  if r['post']['hp']!=r['ov_post']['hp']:sums['combatLiveHP']+=1
  if t+1<w['steps']:verify(r,'post',-1,4*(t+1),'post',t+1,True)
 assert len(menu)==len(m['menus'])and sums==m['counts']and gap==m['gap']
 assert len(index)==len(v['states']) and index==l['index']and masks==l['supervision']and picked==l['selected']
 assert sorted(random.Random(int(sig(['general24',a['seed']]),16)).sample(general,min(len(general),24)))==l['common']
 assert len(m['fights'])==len(w['ov_fights'])
 for i,(f,u)in enumerate(zip(w['ov_fights'],m['fights'])):
  t=f['step'];b=w['settled'][i]if i<len(w['settled'])else None
  if b:assert t==b['entry_step']and f['enc']==b['enc']and f['room']==b['room']
  assert u==[t,*public[t],f['floor'],f['room'],f['enc'],b['entry']if b else f['entry']['hp'],b['hp']if b else None,b['win']if b else None]
 return dict(y=z,battles=len(w['settled']),decisions=len(w['rows']),rows=len(index),menus=len(menu),taken=len(picked),projections=len(index)-len(general),events=times)
def audit(ref,old,part):
 import od1_replay as replay
 if ref[2].endswith('.json'):return None
 before=time.process_time_ns()
 p=(V if old else U)/ref[2];assert p.stat().st_size==ref[4]and fh(p)==ref[3]
 a=read(p);assert a['seed']==ref[0]
 y=replay.observe(a);assert part['observed']==sig(y)
 v,l,m=[load(part['files'][k])for k in ['inputs','labels','index']]
 z=rebuild(a,v,l,m,y)
 assert part['rescore'][:2]==[z['taken'],z['projections']]
 return dict(z,cpu=time.process_time_ns()-before)
