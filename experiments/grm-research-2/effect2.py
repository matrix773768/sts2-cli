"""Paired, signed contrasts. Replacement opportunities are enriched and do not determine natural incidence."""
from base2 import *
from pilot2 import result
from copy2 import NEG,POS
from readout2 import ci
def count(x):
 return dict(n=len(x),better=x.count(1),worse=x.count(-1),ties=x.count(0),net=sum(x))
def bounds(y,name):
 y=np.asarray(y,dtype=np.int64);levels,n=np.unique(y,return_counts=True)
 b=rng('interaction',name).multinomial(len(y),n/n.sum(),30000)@levels/len(y)
 return list(np.quantile(b,[.025,.975]))
def resolved(s,v,fields):
 keep=[r for r in v if '?'not in (r['T'],r['A'])]
 assert len(keep)==len(v)
 return ci([r[fields[0]]for r in v],[r[fields[1]]for r in v],s)
def effects(rows):
 g=defaultdict(list)
 for p,q in zip(rows[::2],rows[1::2],strict=True):
  assert p['seq']==q['seq']and p['other']==q['other']and p['target']==q['target'] and p['copies']==0<q['copies']
  k=p['case'];same=p['menu']==q['menu'];a=p['act']
  for key in ('all',k,'decrease'if k in NEG else 'increase','act'+str(a),'identical'if same else 'different'):
   g[key].append((p,q))
 stats=[]
 for part,z in g.items():
  ok=[(p,q)for p,q in z if '?'not in (p['T'],p['A'],q['T'],q['A'])]
  if not ok:continue
  d=lambda r:r['T']-r['A']
  signed=[(1 if p['case']in NEG else -1)*(d(p)-d(q))for p,q in ok]
  endorse=[p['advice']+q['advice']-p['L']-q['L']for p,q in ok]
  b=bounds(signed,part+'signed');c=bounds(endorse,part+'advice');norm=2*len(ok)
  lo=(sum(signed)-2*(len(z)-len(ok)))/len(z);hi=(sum(signed)+2*(len(z)-len(ok)))/len(z)
  t=dict(group=part,assigned=len(z),pairs=len(ok),miss=len(z)-len(ok),contrast=sum(signed)/len(ok),lower=b[0],upper=b[1],all_low=lo,all_high=hi,
    advice=sum(endorse)/norm,advice_l=c[0]/2,advice_h=c[1]/2,net=sum(endorse),rescues=sum(r['advice']>r['L']for pair in ok for r in pair),losses=sum(r['advice']<r['L']for pair in ok for r in pair))
  for j,key in [(0,'first'),(1,'repeat')]:
   v=[u[j]for u in ok];s=resolved(part+key,v,('A','T'))
   t.update({key+'_'+k:s[k]for k in ['delta','l','h','net','saved','lost']})
   t[key+'_baseline_take']=sum(x['take']for x in v)/len(v)
  stats.append(t)
 tab('copy-effects',stats)
 for x in stats:print(x['group'],x['pairs'],*[round(x[k],4)for k in ('first_delta','repeat_delta','contrast','lower','upper','advice')])
def analyze():
 a=unbind(lock('alternatives')['data']);refs=list(result('alternatives'));base={v['seed']:v for _,v in result('opportunities')}
 from tremble2 import analyze as quantify
 quantify(base,a,refs)
 effectsrows=[];other=[];alt={}
 for r,(ref,d)in zip(a,refs,strict=True):
  s=r['s'];v=base[s];assert s==d['seed']
  if r['exp']=='single':continue
  b=r['info'];l=v['metrics']['clear2'];y=d['metrics']['clear2']
  detail=dict(seed=s,step=r['step'],L=l,change=y,statusL=v['status'],statusC=d['status'],hashL=v['hash'],hashC=d['hash'])
  if r['exp']=='dose':
   take=int(b['target']==b['b']);T,A=(l,y)if take else (y,l)
   advice=T if ((b['case']in NEG)==(b['n']==0))else A
   effectsrows.append(dict(**detail,seq=r['seq'],act=b['a'],floor=b['f'],deck=b['size'],hp=b['hp'],case=b['case'],copies=b['n'],menu='|'.join(sorted(b['menu'])),target=b['menu'][b['target']],other=b['menu'][b['other']],take=take,T=T,A=A,advice=advice))
  else:
   opts=b['card']+['~'];kind=opts[r['pick']].rstrip('+')
   other.append(dict(**detail,part=r['exp'],group=r.get('group','more'),menu='|'.join(opts),old=opts[b['base']],new=opts[r['pick']],card=kind))
   alt[r['exp'],s]=y
 tab('worlds-copy',effectsrows);tab('worlds-rare2',other);effects(effectsrows)
 sets=defaultdict(list)
 for x in other:
  sel=['all-Dominate']if x['card']=='Dominate'else []
  if x['part']=='wide2':sel.extend(('all-wide',x['group'],x['card']))
  else:sel.append('other-Dominate')
  for k in sel:sets[k].append(x)
 z=[]
 for k,ls in sets.items():
  assert len(set(x['seed']for x in ls))==len(ls)
  y={x['seed']:x['change']for x in ls}
  part=ci([r['L']for r in ls],[r['change']for r in ls],k)
  pop=ci([v['metrics']['clear2']for v in base.values()],[y.get(s,v['metrics']['clear2'])for s,v in base.items()],k+'pop')
  z.append(dict(group=k,**part,full=pop['delta'],full_l=pop['l'],full_h=pop['h'],full_n=pop['n']))
 tab('rare-recheck',z)
 print('rare',[(k['group'],k['n'],k['saved'],k['lost'])for k in z])
if __name__=='__main__':analyze()
