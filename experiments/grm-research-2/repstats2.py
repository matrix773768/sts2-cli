"""Cluster contrasts for original development and fresh replication. Binary endpoint only."""
from base2 import *
from pilot2 import result
from effect2 import bounds
from replica2 import K,J
def recount():
 import crosscheck2
 t=time.monotonic()
 for k in (K,J):
  counts=Counter();rows=[];paths=sorted((U/'accepted'/k).glob('*.gz'))
  for i,p in enumerate(paths):
   c,v=crosscheck2.revive(p);counts.update(c);rows.extend(v)
   if (i+1)%16==0 or i+1==len(paths):update('raw-'+k,i+1,len(paths),t)
  expected=ids('dev')[:lock(K)['n']]if k==K else [u['s']for u in unbind(lock(J)['data'])]
  assert [v[0]for v in rows]==expected
  tab('worlds-'+k,[dict(seed=s,win=y,status=b,hash=h)for s,y,b,h in rows])
  put(X/('audit-'+k+'.json'),dict(cost=counts,n=len(rows),digest=sig(rows)))
def summarize(panel):
 first=panel=='training'
 if first:
  t=readtab('worlds-copy');a=read(U/'alternatives.gz')
  offers=[r for r in a if r['exp']=='dose']
  assert len(t)==len(offers)
  idx={u['s']:u for i in range(96)for u in read(U/f'menus/{i:04d}.gz')}
  baseline={int(r['seed']):r['L']for r in t}
  data=[r['change']for r in t]
 else:
  offers=unbind(lock(J)['data'])
  baseline={int(r['seed']):r['win']for r in readtab('worlds-'+K)}
  data=[r['win']for r in readtab('worlds-'+J)]
  idx={u['s']:u for i in range(80)for u in read(U/f'rep-menus/{i:04d}.gz')}
 rows=[];groups=defaultdict(list)
 for o,c in zip(offers,data,strict=True):
  m=o['info'];s=o['s'];p=next(v for v in idx[s]['offers']if v['t']==m['step'])
  assert p['base']==m['b']and p['hash']==o['pre']and p['card']+['~']==m['menu']
  i=m['target'];j=m['other'];a=p['prob']
  assert {m['b'],o['pick']}=={i,j}
  odds=lambda j:math.log(max(a[j],1.e-7)/max(1-a[j],1.e-7))
  g=odds(i)-odds(j)
  if not first:assert abs(g-o['score'])<1.e-10
  took=m['b']==i;l=baseline[s]
  rows.append(dict(panel=panel,seq=o['seq'],seed=s,step=m['step'],act=m['a'],floor=m['f'],n=m['n'],target=m['menu'][i],other=m['menu'][j],case=m['case'],L=l,forced=c,A=c if took else l,T=l if took else c,chosen=int(took),gap=g,menu='|'.join(sorted(m['menu']))))
 tab('contexts-'+panel,rows)
 for p,q in zip(rows[::2],rows[1::2],strict=True):
  assert p['seq']==q['seq']and p['n']==0<q['n']and p['act']==q['act'] and abs(p['floor']-q['floor'])<=4
  assert p['target']==q['target']and p['other']==q['other']
  groups[p['case']].append((p,q))
 summary=[]
 for k,pairs in groups.items():
  c=[(a,b)for a,b in pairs if all('?'not in [v['T'],v['A']]for v in (a,b))]
  assert c
  miss=len(pairs)-len(c);scores=defaultdict(list)
  for p,q in c:
   a,b=[int(v['T'])-int(v['A'])for v in [p,q]]
   own=int(p['L'])+int(q['L']);base=int(p['A'])+int(q['A'])
   h=1 if p['gap']>q['gap']else 0 if p['gap']==q['gap']else -1
   scores['contrast'].append(a-b);scores['first'].append(a);scores['repeat'].append(b)
   scores['first_rule_minus_formal'].append(a+base-own)
   scores['twice_quota_gain_vs_random'].append(h*(a-b))
   if p['chosen']!=q['chosen']:scores['formal_minus_swapped'].append((a-b)*(1 if p['chosen']else -1))
   if p['chosen']==0:scores['change_when_declined_first'].append(a)
   if q['chosen']==1:scores['change_when_took_repeat'].append(-b)
  for measure,d in scores.items():
   l,h=bounds(d,panel+k+measure)
   z=dict(panel=panel,card=k,measure=measure,complete=len(c),unresolved=miss,n=len(d),net=sum(d),mean=np.mean(d),lo=l,hi=h,positive=sum(v>0 for v in d),negative=sum(v<0 for v in d),tie=d.count(0),first_take=sum(a['chosen']for a,b in c),repeat_take=sum(b['chosen']for a,b in c),higher=sum(a['gap']>b['gap']for a,b in c))
   if measure=='contrast':z.update(all_low=(sum(d)-2*miss)/len(pairs),all_high=(sum(d)+2*miss)/len(pairs))
   summary.append(z)
   if measure=='contrast':print(panel,k,len(c),sum(d),round(np.mean(d),4),round(l,4),round(h,4))
 return summary
if __name__=='__main__':
 with job():
  recount()
  tab('context',summarize('training')+summarize('dev'))
