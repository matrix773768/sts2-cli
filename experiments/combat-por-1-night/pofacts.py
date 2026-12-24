"""Partial summaries computed only by the independent reader from persisted raw evidence."""
from collections import Counter
def details(a):
 w=a['world'];r=a['result'];p=w['por'];d=Counter()
 d.update({f'paid{idx}_{k}':b for idx,group in enumerate(p['paid']) for k,b in zip(('orders','actor','encode','fwd','solve'),group)})
 for i,v in enumerate(('init','copy','step','extra','anchor','sort','contest','other')):
  d['ns_'+v]=sum(z[1][i]for z in p['roots'])
 for k,v in w['profile1'].items():d['profile_'+k]=v
 for k,v in r['host'].items():
  if k=='C_score':
   for lane,items in v.items():
    for pos,c in items.items():d['lane_'+pos]+=c
  else:d['host_'+k]=v
 for k,v in p.get('cHead',{}).items():d['C_'+k]=v
 for k in ('actual_s','outside_s','b_proof_s','c_proof_s'):d['proof_'+k]=a['proof'].get(k,0)
 d['proof_D_s']=a['proof'].get('extra',{}).get('seconds',0)
 for k in ('actor_fallback','b_roots','b_overrides','c_overrides'):d['internal_'+k]=r[k]
 d['d_quoted']=sum('option'not in e for e in p.get('additional',[]))
 d['extra_rows']=sum(e['width']for e in p.get('additional',[]))
 d['coalesced']=p.get('pack',{}).get('items',0)
 d['coalescedBatches']=p.get('pack',{}).get('batches',0)
 d['realSteps']=len(w['tape']);d['tapeMax']=int(len(w['tape'])==2500)
 d['validComplete']=int(w['status']!='Truncated')
 by={v['step']:v for v in w['ov_fights']}
 fins={e['entry_step']:e for e in w['settled']}
 chain=0;maxchain=0
 for t,b in zip(w['search_log'],p['roots'],strict=True):
  m=t['stats'];j=t['step'];f=by[b[0][1]]
  d['stop_'+m['reference_stop']]+=1
  d['hidden_guard']+=m['stops'].get('public_reobserve',0)
  d['zone_guard']+=m['stops'].get('ordered_zone',0)
  d['known']+=m['known_draws']
  d['offers_'+('empty'if t['count']==0 else 'only'if t['count']==1 else 'many')]+=1
  d['ended_'+('plan'if b[3]else 'alternative'if t['actor']!=w['tape'][j]else 'base')]+=1
  d['changed']+=b[4];d['pending']+=t['pending_root']
  d['search_trials']+=m['attempts'];d['duplicates']+=m['duplicates'];d['bad']+=m['invalid']
  d['several']+=int(t['legal']>1)
  d['hardTarget']+=int(f['room']in ('Elite','Boss')and f['entry']['act']==2)
  if 'co'in t:
   d['co_paid']+=sum(t['co']['calls'])
  if any(x['end'].get('terminal')and x['end']['hp']>0 for x in t['options']):
   end=fins.get(f['step'])
   if end is not None:
    # Delaying is descriptive. A replan with a win this same turn is counted as conversion.
    converted=end['win']and not any(at>=j for at,_ in end['cs'])
    d['canFinish']+=1;d['sameTurn']+=int(converted)
    d['endLoss']+=int(not end['win'])
    chain=0 if converted else chain+1;maxchain=max(maxchain,chain)
   d['immediate']+=1;ix=t.get('chance_override',t.get('chosen'))
   if ix is None or not t['options'][ix]['end'].get('terminal')or t['options'][ix]['end']['hp']<=0:d['notPicked']+=1
  else:chain=0
 d['anyDelay']+=int(maxchain>0)
 d['repeatDelay']+=int(maxchain>=3)
 for f in w['settled']:
  m='A'+str(by[f['entry_step']]['entry']['act'])+('_'+f['room']if f['room']in ('Boss','Elite')else '_common')
  d[m+'_n']+=1;d[m+'_hpIn']+=f['entry'];d[m+'_hpOut']+=f['hp'];d[m+'_won']+=f['win']
  d[m+'_drink']+=f['potions'];d[m+'_carry']+=len(by[f['entry_step']]['entry']['potions'])
  d[m+'_actual']+=len(f['actions']);d['all_actual']+=len(f['actions'])
  d['over140']+=len(f['actions'])>140
  d['rounds']+=len(f['cs'])
 return d
