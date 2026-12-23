"""Aggregate audit of already closed blocks. Fractions are by ancestor; no fitting."""
from foundation import *
from reader import Dataset
def outcomes(name,allrows):
 cnt=Counter(r['status']for r in allrows)
 known=Counter(''.join(str(k)for k in r['y'])for r in allrows if r['ok'])
 n=len(allrows);q=sum(known.values())
 assert set(known)<={'000','100','110','111'}and cnt['Boss2Clear']==known['111']
 d=dict(group=name,assigned=n,complete=q,unresolved=n-q,caps=cnt['ActionLimit'],native=cnt['NativeFailure'],**{'n'+k:known[k]for k in ('000','100','110','111')})
 for j,k in enumerate(['clear1','reach2','clear2']):
  pos=sum(r['y'][j]==1 for r in allrows);unknown=sum(r['y'][j]is None for r in allrows)
  d.update({k+'_known':pos,k+'_unknown':unknown,k+'_min':pos/n,k+'_max':(pos+unknown)/n,k+'_complete':sum(r['ok']and r['y'][j]==1 for r in allrows)/q if q else None})
 return d
def summarize(p):
 b=read(p);role=b['role'];src=V if role in ('legacy','development')else U
 panel=defaultdict(Counter);rooms=defaultdict(Counter);filters=Counter();statuses=[];stats=defaultdict(Counter);per=[];timing=Counter()
 for j,item in enumerate(b['records']):
  ref=item['ref'];s=item['seed'];q=item['read'];ok=item['ok']
  scope='qualified'if ok else'unresolved';z=stats[scope]
  assert s==q['seed']==ref[0] and q['hash']==ref[3] and q['path']==ref[2]
  assert item['status']==q['status'] and item['y']==[None if q['metrics'][h]=='?'else q['metrics'][h]for h in ('clear1','reach2','clear2')]
  statuses.append(dict(seed=s,y=item['y'],ok=ok,status=item['status']))
  z['assigned']+=1;z['raw_bytes']+=ref[4]
  if q['status']=='NativeFailure':
   error=load(dict(path=ref[2],size=ref[4],hash=ref[3]))
   assert error['id']==s and error['phase']==role and error['status']=='NativeFailure'
   resolve(error['stderr']);assert not ok and item['y']==[None]*3
   continue
  a=load(dict(path=ref[2],size=ref[4],hash=ref[3]),src)
  assert a['seed']==s and a['signature']==q['signature'] and a['status']==q['status']
  import second
  second.full(a)
  target,ts=second.outcome(a);assert target==item['y']
  w=a['world'];part=item['part'];audit=item['audit']
  m=load(part['files']['index']);l=load(part['files']['labels']);v=load(part['files']['inputs'])
  assert ts==l['events']==audit['events']and target==l['y']==audit['y']
  for (t,k,id),state,(vals,mask)in zip(l['index'],v['states'],l['supervision'],strict=True):
   pos=4*t+dict(pre=0,post=4,card=1)[k]
   assert pos<ts[-1]
   chosen=k!='card'or w['tape'][t]==id
   if ok and chosen:
    assert vals==target and mask==[int(e is None or e>pos)for e in ts[:3]]
    z['active_rows']+=1
    for h,take in enumerate(mask):z[f'mask{h+1}']+=take
   else:assert mask==[0,0,0]and vals==[None]*3
   z['rows']+=1
   if k=='card':z['projected_options']+=1
   if k=='card'and not chosen:z['masked_options']+=1
  assert len(l['common'])==min(24,sum(k!='card'for t,k,i in l['index']))
  assert len(l['selected'])==part['rescore'][0]==audit['taken']
  z['observed']+=1;z['steps']+=w['steps'];z['settled']+=len(w['settled']);z['starts']+=len(w['ov_fights'])
  z['decisions']+=len(w['rows']);z['menus']+=len(m['menus']);z['supported']+=audit['taken']
  z['zero_projected']+=int(audit['taken']==0);z['zero_menu']+=int(not m['menus']);z['view_bytes']+=sum(r['size']for r in part['files'].values())
  z['raw_hp_gap']+=m['counts'].get('combatLiveHP',0);z['p2_verified']+=sum(q['calls'].get(k,0)for k in ('route','rest'))
  z['bxl_verified']+=part['rescore'][0];z['bxl_rechecked_alone']+=part['rescore'][2]
  z.update(a['proof']['counts'])
  z['raw_engine_cpu_ns']+=ref[6];z['replay_python_ns']+=q['reader_cpu']+part['cpu']+audit['cpu']
  z['hard_steps']+=len(w['hard'])
  for ent in w['od_entries']:
   board=panel[scope,ent['act'],ent['boss']]
   board['entered']+=1
   board['won']+=int(bool(w['act2_milestones']['boss'+str(ent['act'])]))
  for m0 in m['menus']:
   t=m0['t'];a0=m0['act'];why=m0['projection']
   board=panel[scope,a0,m0['boss']or'unknown']
   board['menus']+=1;board['legal_choices']+=len(m0['legal'])
   board['skip_legal']+=int(m0['skip']is not None);board['skips']+=int(m0['skip']==m0['chosen'])
   board['projectable']+=int(why=='frozen_extended')
   board['projectable_skip']+=int(why=='frozen_extended'and m0['skip']==m0['chosen'])
   filters[scope,a0,'menu',why]+=1
  for row in w['rows']:
   k=row['ov']['kind']
   if k=='fixed':filters[scope,row['ov_pre']['act'],'fixed',row['ov'].get('reason','missing')]+=1
   for key,t in [('pre',row['step']),('post',row['step']+1)]:
    act,boss=next(r for i,r in m['changes'][::-1]if i<=t)
    board=panel[scope,act,boss or'unknown']
    board[key]+=1
    if boss and not row[key]['boss']:board['legacy_empty_'+key]+=1
    if key=='pre':
     if boss and not row[key]['boss']and row['opts']:
      board['legacy_empty_chosen']+=1
      board['legacy_empty_candidate']+=sum(x.startswith('PickCardReward')and j!=row['mask']for j,x in enumerate(row['menu']))
   if row['ov_pre']['phase']=='CardReward':
    filters[scope,row['ov_pre']['act'],'physical',row['menu'][row['action']].split(' {')[0]]+=1
  for query in a['model_requests']:
   act,boss=next(r for i,r in m['changes'][::-1]if i<=query['step'])
   filters[scope,act,query['kind'],query.get('reason','none')]+=1
  for t,act,boss,fl,room,enc,hp,end,win in m['fights']:
   card=rooms[scope,act,boss or'unknown',room]
   card['first_frame']+=1;card['entry_hp']+=hp
   if end is not None:
    card['settlements']+=1;card['win']+=int(win);card['exit_hp']+=end
  for key,num in m['gap'].items():z['legacy_empty_'+key.replace('/','_')]+=num
  for key,num in m['counts'].items():
   if key.endswith('/skip'):z['skips']+=num
   if key.endswith('/skipProjected'):z['projectable_skips']+=num
  per.append([s,ref[3],audit['menus'],audit['taken'],audit['projections'],len(m['fights']),a['signature'],q['counts'],audit['events'],m['changes']])
 return dict(block=bind(p),role=role,offset=b['offset'],summary=stats,dispositions=statuses,worldEvidence=per,
             panel=[[*k,v]for k,v in panel.items()],rooms=[[*k,v]for k,v in rooms.items()],calls=[[*k,v]for k,v in filters.items()])
def cache(p):
 target=X/'tmp'/'published'/fh(HERE/'od1_stats.py')[:12]/p.parent.name/p.name
 if not target.exists():put(target,summarize(p))
 row=read(target);assert row['block']==bind(p)
 return row
def check_all(workers=3):
 files=sorted((U/'blocks').glob('*/*.gz'))
 with ProcessPoolExecutor(workers)as pool:
  rows=list(pool.map(cache,files))
 return rows
if __name__=='__main__':
 rows=check_all(int(sys.argv[1]))
 print(len(rows),sum(len(x['dispositions'])for x in rows),now())
