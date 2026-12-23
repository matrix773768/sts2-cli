"""First view of L-only boss relationships. Descriptive, no test claims."""
from estimate2 import *
def scan():
 z=[x for i in range(64)for x in read(U/f'entrances/{i:04d}.gz')]
 assert len(z)==8192 and all(x['group']=='L'for x in z)
 ov={}
 for a in (1,2):
  xx=[(x,u['group'])for u in z for x in u['entries']if x['a']==a]
  ov[a]=learn(xx,11.)
 put(U/'earlyfit.json',ov)
def inspect():
 fit=read(U/'earlyfit.json');tab1=lock('constant')['prefs'];rows=[]
 for x in readtab('single-menus'):
  if x['act']!='2'or x['duplicate']!='-1'or not x.get('n')or int(x['n'])<200:continue
  c=x['card'];n=int(x['n']);v2=fit['2'];w=v2['weights'];y=coeff(w,c)
  rows.append(dict(c=c,offers=n,used=round(int(x['base'])/n,3),rep1=tab1['1'].get(c),rep2=tab1['2'].get(c),oldDelta=x['diff'],n2=x['forks'],boss1=coeff(fit['1']['weights'],c),boss2=y,dup2=coeff(w,c,1),n=v2['support'].get('C:'+c,0),residual=y-2.2*tab1['2'].get(c,0)))
 tab('earlyfit',rows)
 for t in sorted(rows,key=lambda t:t['residual'],reverse=True):
  print('%-16s %4d %4.0f %+.2f %+.2f %+.2f %+.2f %4d'%(t['c'],t['offers'],100*t['used'],t['rep2']or 0,t['boss1'],t['boss2'],t['dup2'],t['n']))
if __name__=='__main__':
 with job():
  scan()
  inspect()
