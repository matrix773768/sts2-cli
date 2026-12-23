"""Read only. Reconcile the decision claims from portable paired tables using Python's standard library."""
from recount2 import *
def check():
 m=readtable('worlds-tremble');z={r['group']:r for r in readtable('tremble-effects')}
 assert len({u['s']for u in m})==len(m)==2416
 for tag in ['declined','kept','gate','rest']:
  v=[u for u in m if (u['base']==u['target'])==(tag=='kept')and(tag not in ['gate','rest']or (u['gate']=='True')==(tag=='gate'))]
  c=Counter(int(x['T'])-int(x['A'])for x in v if '?'not in (x['T'],x['A']))
  assert [len(v),sum(c.values()),c[1],c[-1]]==[int(z[tag][k])for k in ['assigned','n','saved','lost']]
 print('First Tremble',z['declined']['net'],'in',z['declined']['n'])
 for panel in ['training','dev']:
  t=readtable('contexts-'+panel);assert len({u['seed']for u in t})==len(t)
  expected=readtable('context')
  for name in ['Tremble','StampedeCard']:
   x=[u for u in t if u['case']==name];v=[]
   for a,b in zip(x[::2],x[1::2],strict=True):
    assert a['seq']==b['seq']and a['n']=='0'and int(b['n'])>0 and a['target']==b['target']and a['other']==b['other']
    if any('?'in (u['T'],u['A'])for u in [a,b]):continue
    v.append((int(a['T'])-int(a['A']),int(b['T'])-int(b['A']),int(a['T'])-int(a['L'])+int(b['A'])-int(b['L'])))
   for i,k in enumerate(['first','repeat','first_rule_minus_formal']):
    q=next(z for z in expected if z['panel']==panel and z['card']==name and z['measure']==k)
    assert len(v)==int(q['n']) and sum(item[i]for item in v)==int(q['net'])
   print('One decision',panel,name,len(v),[sum(r[i]for r in v)for i in range(3)])
 t=readtable('worlds-credit')
 for group in ['old','common','new']:
  v=[r for r in t if (r['panel']==group or (group=='common'and r['panel']=='old'and r['common']=='True'))and all(r[q]!='?'for q in 'LSC')]
  terms=[]
  for x,y in ['LS','SC','LC']:
   net=sum(int(z[y])-int(z[x])for z in v)
   assert net==int(next(r for r in readtable('credit')if r['part']==group and r['base']==x and r['treatment']==y)['net'])
   terms.append(net)
  assert terms[0]+terms[1]==terms[2]
  print('Credit',group,len(v),terms)
 stats=readtable('stack');actual=readtable('stack-worlds')
 assert len(actual)==432 and sum(not x['excluded']for x in actual)==430
 for card in ['Tremble','StampedeCard']:
  x=[v for v in actual if v['card']==card and not v['excluded']]
  d=lambda v,k:int(v[k+'T'])-int(v[k+'A'])
  a,b,u=[sum(d(v,k)for v in x)for k in '0tu']
  for k,t in [('0minusT',a-b),('uminusT',u-b)]:
   q=next(y for y in stats if y['card']==card and y['measure']==k)
   assert t/(4*len(x))==float(q['mean'])
  print('Controlled contrasts',card,len(x),(a-b)/(4*len(x)),(u-b)/(4*len(x)))
 worlds=readtable('case-worlds');tests=[]
 assert len(worlds)==60
 for l,r in zip(worlds[::2],worlds[1::2],strict=True):
  assert l['slot']==r['slot']and int(l['direction'])==-int(r['direction'])
  ps=[]
  for v in [l,r]:
   symbols=v['raw_signs'];assert len(symbols)==128
   p=symbols.count('+');q=symbols.count('-')
   assert p+symbols.count('w')==int(v['t_wins'])and q+symbols.count('w')==int(v['a_wins'])
   wins=p if int(v['direction'])>0 else q
   prob=sum(math.comb(p+q,i)for i in range(wins,p+q+1))/(1<<(p+q))
   assert abs(prob-float(v['p']))<1e-12;ps.append(prob)
  tests.append((max(ps),l['slot']))
 last=0
 for j,(v,k)in enumerate(sorted(tests)):
  last=max(last,min(1,v*(len(tests)-j)))
  q=next(r for r in readtable('case-pairs')if r['slot']==k)
  assert abs(float(q['holm'])-last)<1.e-12
  if last<.05:print('Simultaneous',q['seq'],last)
 for v in readtable('stack-actions'):
  assert len(v['signs'])==128 and v['signs'].count('1')==int(v['wins'])
 print('Independent count checks passed')
if __name__=='__main__':
 assert __debug__
 if arch:verify(False)
 check()
