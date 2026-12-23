"""Development follow-up. Orthogonal two-deck, two-exterior score contrasts. Only the scores are spliced."""
from base2 import *
from matched2 import act
from effect2 import bounds
from menus2 import cn
def loadoffer(panel,p):
 import bv,public8
 group='opportunities'if panel=='training'else 'replicate'
 s=int(p['seed']);t=int(p['step'])
 w=read(U/'race'/group/f'{s}-L.gz')
 assert w['seed']==s and w['verification']=='FULL'and w['verified']and not w['model']
 z=next(m for m in w['query']if m['step']==t);q=public8.query(w['world'],next(u for u in w['world']['rows']if u['step']==t),z)
 assert z['hash']==sig(q)
 return q
def gap(q,other,p):
 v=q['decision'];cs=[cn(x['projection']['deck'][-1])for x in v['candidates'][:3]]+['~']
 l,y=act(q,other)
 assert sorted(cs)==sorted(p['menu'].split('|'))
 i,j=cs.index(p['target']),cs.index(p['other'])
 if not other:assert l==cs[v['base']]==cs[i if int(p['chosen'])else j]
 logit=lambda j:math.log(max(y[j],1.e-7)/max(1-y[j],1.e-7))
 return logit(i)-logit(j)
def run():
 t=time.monotonic();out=[];j=0
 for panel in ['training','dev']:
  rows=readtab('contexts-'+panel)
  for a,b in zip(rows[::2],rows[1::2],strict=True):
   assert a['seq']==b['seq']
   if a['case']not in ['StampedeCard','Tremble']:continue
   if '?'in (a['T'],a['A'],b['T'],b['A']):continue
   j+=1
   if j%32==0:guard()
   p,q=[loadoffer(panel,r)for r in [a,b]]
   aa=gap(p,None,a);bb=gap(q,None,b);ab=gap(p,q,a);ba=gap(q,p,b)
   z=aa-bb;v=ab-ba;n=(z+v)/2;d=(z-v)/2
   out.append(dict(panel=panel,seq=a['seq'],name=a['case'],first=a['seed'],second=b['seed'],actual=z,swap=v,deck=d,outside=n,margin0=float(a['gap'])-float(b['gap']),first_gain=int(a['T'])-int(a['A']),second_gain=int(b['T'])-int(b['A'])))
   if j%160==0:print(j,time.monotonic()-t,flush=True)
 tab('deck-exchange',out)
def summary():
 data=readtab('deck-exchange');g=defaultdict(list)
 sign=lambda a:int(a>0)-int(a<0)
 for p in data:
  g[p['panel'],p['name']].append(p)
 results=[]
 for (panel,name),vs in g.items():
  u=np.array([int(z['first_gain'])-int(z['second_gain'])for z in vs])
  pred={k:np.array([sign(float(z[k]))for z in vs])for k in ['actual','swap','deck','outside','margin0']}
  assert np.all(pred['actual']==pred['margin0'])
  for k in ['actual','swap','deck','outside','increment']:
   w=pred[k]if k!='increment'else pred['actual']-pred['outside']
   d=w*u
   l,h=bounds(d,panel+name+k)
   results.append(dict(panel=panel,card=name,method=k,pairs=len(vs),first=int(sum(w>0)),tie=int(sum(w==0)),gain_pair=d.mean()/2,lo=l/2,hi=h/2,gain_world=d.mean()/4,lower=l/4,upper=h/4,signed=int(sum(d))))
 tab('deck-components',results)
 print([(x['panel'],x['card'],x['method'],x['signed'],x['pairs'])for x in results if x['method']in ['actual','increment']])
if __name__=='__main__':
 with job():
  if not (X/'tables/deck-exchange.csv').exists():run()
  summary()
