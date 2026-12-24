"""Derive root coverage and frozen case references from the completed common panel."""
from pobase import *
import statistics
def aggregate():
 data=read(Q/'panel/all.gz')
 sums=[];totals=[]
 for k in ['Safe','I','II','IL','IIL','Safe@384']:
  for kind in ['all','enumerated','known']:
   r=[v for v in data if v['arm']==k and (kind=='all'or v['reference']==kind)]
   if not r:continue
   c=Counter()
   for a in r:
    c.update({n:b for n,b in a.items()if isinstance(b,int)and n not in ['seed','idx','entry','first','proposed']})
   sums.append(dict(arm=k,ref=kind,n=len(r),hasScore=sum(v['scoreGap']is not None for v in r),
      gap=statistics.mean(v['scoreGap']for v in r if v['scoreGap']is not None),**c))
   if kind=='all':totals.append(sums[-1])
 for v in totals:
  print(v['arm'],[v[x]for x in 'n complete high comparable hasScore pure pureHigh offered changed instant instantMiss deep deepMiss deepAdded'.split()])
 table(X/'roots.csv',sums);put(X/'roots.json',sums);put(X/'root-data.gz',data)
 items=read(Q/'panel/sample.gz')
 print(Counter(u['kind']for u in items),read(Q/'panel/missing.json')[:15])
 out=[]
 for kind in ['new','deep','immediate','price','boss']:
  options=[v for v in items if v['kind']==kind]
  if not options:continue
  def priority(z):
   if kind=='new':return z['detail']['C']-z['detail']['prior']
   if kind=='deep':return (z['detail']['binding']['kind']=='card',-len(z['detail']['prefix']))
   if kind=='price':return (z['arm']=='IL',z['first']['IL']!=z['first']['I'])
   if kind=='boss':return (not z['detail']['win'],z['detail']['route'][16]>0)
   return 0
  z=max(options,key=priority)
  i,j=map(int,z['id'].split('.'))
  src=Q/'runs/AP'
  extra={}
  for r in read(src/'rows'/f'{i}.gz'):
   k=r['arm'];a=read(resolve(r['artifact'],src))['entries'][j];w=a['world'];p=w['por']
   t=w['search_log'][0];end=w['settled'][0]
   extra[k]=dict(artifact=r['artifact'],actions=[x[2]for x in end['actions'][:7]],
      enc=end['enc'],act=r['items'][j]['act'],turns=len(end['cs']),potions=end['potions'],
      attack=[e['attack']for e in w['audit_root_public']['board']['enemies']],
      initial=t['count'],chosen=t.get('chosen'),references=t['has_reference'],energy=w['audit_root_public']['board']['energy'],
      direct=sum(len(q.get('prefix',[]))==0 for q in t['prefixes']),route=p['light']['route'])
   if kind=='new'and k=='II':
    record=next(x for x in t['options']if x['actions']==list(z['detail']['path']))
    extra[k]['endDigest']=sig(record['end'])
    extra[k]['executed']=w['tape'][:len(record['actions'])]==record['actions']
   del w,p,a
  z.update(trace=extra);out.append(z)
  print(z['kind'],z['id'],z['seed'],extra['II']['enc'],str(z['detail'])[:201],z['first'],z['post'])
 put(X/'case-data.json',dict(records=out,counts=Counter(u['kind']for u in items),missing=read(Q/'panel/missing.json')))
if __name__=='__main__':
 import gc
 gc.disable();aggregate()
