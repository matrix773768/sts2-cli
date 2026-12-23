"""One decision experiment. Treatment selection sees only a public menu and original scores."""
from base2 import *
from shadow2 import pick
from readout2 import ci
def nominate(z,rows):
 pk=lock('stable')
 cache={(x['s'],x['step'],x['pick']):j for j,x in enumerate(rows)}
 trials=[]
 for r in z:
  for v in r['offers']:
   if v['a']!=1 or any(c.rstrip('+')=='Tremble'for c in v['deck']):continue
   ix=next((j for j,c in enumerate(v['card'])if c.rstrip('+')=='Tremble'),None)
   if ix is None:continue
   b=v['base'];other=b if ix!=b else max([j for j in range(4)if j!=ix],key=lambda j:v['prob'][j])
   choice=ix if b!=ix else other
   t=v['t'];s=r['s'];m=cache.get((s,t,choice))
   if m is None:
    m=len(rows)
    rows.append(dict(exp='single',s=s,step=t,pick=choice,pre=v['hash'],info=dict(menu=v['card']+['~'],b=b,n=0,case='Tremble',target=ix,other=other)))
   trials.append(dict(s=s,step=t,record=m,target=ix,other=other,base=b,gate=pick(v,pk['plans'],pk['coefficients'])==ix,first=v['f'],name=(v['card']+['~'])[other],card=v['card'][ix],hp=v['h'],deck=len(v['deck'])))
   break
 put(U/'singles.gz',trials)
def analyze(base,a,ref):
 trials=read(U/'singles.gz');data=[];g=defaultdict(list)
 for z in trials:
  s=z['s'];j=z['record'];r=a[j];v=ref[j][1]
  assert s==r['s']==v['seed']and r['step']==z['step']and r['pick']in [z['target'],z['other']]and r['pick']!=z['base']
  y=base[s]['metrics']['clear2'];q=v['metrics']['clear2'];took=z['base']==z['target']
  x=dict(**z,choice=r['pick'],group=r['exp'],L=y,other_run=q,T=y if took else q,A=q if took else y,statusL=base[s]['status'],statusC=v['status'],hashL=base[s]['hash'],hashC=v['hash'])
  for k in ['all','kept'if took else 'declined']:
   g[k].append(x)
  if not took:
   for k in ['gate'if z['gate']else 'rest','vs-'+z['name'].rstrip('+'),'early'if z['first']<=6 else 'late']:g[k].append(x)
  data.append(x)
 tab('worlds-tremble',data)
 summary=[]
 for k,vs in g.items():
  if k.startswith('vs-')and len(vs)<48:continue
  change=ci([x['A']for x in vs],[x['T']for x in vs],k)
  if k in ('declined','gate','rest'):
   d={x['s']:x['T']for x in vs}
   pop=ci([x['metrics']['clear2']for x in base.values()],[d.get(s,v['metrics']['clear2'])for s,v in base.items()],k+'-pop')
   change.update(full=pop['delta'],full_l=pop['l'],full_h=pop['h'],full_n=pop['n'])
  summary.append(dict(group=k,**change))
 tab('tremble-effects',summary)
 print('Tremble',[(x['group'],x['n'],x['saved'],x['lost'])for x in summary[:8]])
