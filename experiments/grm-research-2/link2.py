"""Do first-copy effects transfer when pre-existing enablers or payoffs are present? Development only."""
from base2 import *
from opportunities2 import offers
from pilot2 import result
from readout2 import ci
sources={'Break','Taunt','Dominate','Thunderclap','Uppercut'}
payoffs={'MoltenFist','Bully','Dismantle','Dominate'}
def diff(rows,k):
 n,d=[],[]
 for x in rows:
  a=x['L'+k];b=x['C'+k]
  if '?'not in [a,b]:(d if x['more']else n).append(b-a)
 if not n or not d:return {}
 v=rng('link',k)
 def draw(a):
  u,w=np.unique(a,return_counts=True)
  return v.multinomial(len(a),w/w.sum(),20000)@u/len(a)
 l,h=np.quantile(draw(d)-draw(n),[.025,.975])
 return dict(interaction=np.mean(d)-np.mean(n),il=l,ih=h)
def run():
 lock('alternatives')
 z=offers();p={v['s']:v for v in z}
 v=list(result('alternatives'));l={r[0]:(r,u)for r,u in result('opportunities')}
 a=read(U/'alternatives.gz');b=read(U/'singles.gz')
 assert len(a)==len(v)
 rows=[]
 def row(cat,s,cards,stage,gate,idx,tag):
  y=v[idx][1];t=a[idx];base=l[s][1];assert y['seed']==s==t['s']
  x=dict(kind=cat,seed=s,step=t['step'],deck='|'.join(cards),stage=stage,gate=gate,more=tag)
  for k in ('clear1','reach2','clear2'):
   x['L'+k]=base['metrics'][k];x['C'+k]=y['metrics'][k]
  rows.append(x)
 for r in b:
  if r['base']==r['target']:continue
  s=r['s'];o=next(y for y in p[s]['offers']if y['t']==r['step'])
  c=[u.rstrip('+')for u in o['deck']]
  row('T',s,c,o['f'],r['gate'],r['record'],bool(set(c)&sources))
 for j,t in enumerate(a):
  if t['exp']not in ('wide2','more')or t['info']['card'][t['pick']].rstrip('+')!='Dominate':continue
  s=t['s'];u=l[s][0];assert fh(U/u[2])==u[3]
  w=read(U/u[2])['world'];q=next(x for x in w['rows']if x['step']==t['step'])
  c=[x['kind']for x in q['ov_pre']['deck']]
  row('D',s,c,16,None,j,'Tremble'in c)
 tab('link-worlds',rows);agg=[]
 for typ in ('T','D'):
  g=[v for v in rows if v['kind']==typ]
  assert len(set(x['seed']for x in g))==len(g)
  bins=dict(all=g,extra=[v for v in g if v['more']],other=[v for v in g if not v['more']])
  if typ=='T':
   bins.update(gate=[v for v in g if v['gate']],rest=[v for v in g if not v['gate']])
   for yes in (True,False):
    bins['payoff'+str(yes)]=[dict(v,more=yes)for v in g if bool(set(v['deck'].split('|'))&payoffs)==yes]
  for k in ['clear1','reach2','clear2']:
   for name,f in bins.items():
    a0=ci([x['L'+k]for x in f],[x['C'+k]for x in f],typ+k+name)
    if not a0['n']:continue
    if name=='all':a0.update(diff(g,k))
    if name=='payoffTrue':a0.update(diff(f+bins['payoffFalse'],k))
    agg.append(dict(kind=typ,group=name,outcome=k,**a0))
 tab('link',agg)
 print([(x['kind'],x['group'],x['n'],x['saved'],x['lost'])for x in agg if x['outcome']=='clear2'])
if __name__=='__main__':
 with job():run()
