"""Longitudinal readout of developmental contrasts only. Keep repeated ancestors separate."""
from pobase import *
from statistics import fmean
from postats import rows,result
from porows import aggregate
from poresults import write_csv
def curves():
 pilots=[]
 for a in read(X/'probe.json'):
  pilots.append(dict(mode=a['mode'],**aggregate(a['data'])))
 write_csv('probe',pilots)
 agg=[];aggregate_table=[]
 for tag in ('equal','effort','targets'):
  g=read(Q/'diag'/tag/'rows.gz')
  for label in sorted({a['label']for a in g}):
   x=[e for e in g if e['label']==label];z=Counter()
   for y in x:z.update({k:(y[k]or 0)for k in ['generation','root','solve','transition','copy','encode','forward','actor','cap','bad','count','unique','novel','unpriced','best_found','path_found','old_missing','better','worse','paired','diff','barriers','dupes']})
   agg.append(dict(tag=tag,label=label,seeds=len(set(y['seed']for y in x)),roots=len(x),**z,teacher=sum(y.get('teacher_ns',0)for y in x),
     change=z['diff']/max(1,z['paired']),newCoverage=sum(y['old_missing']and not y['unpriced']for y in x),
     lostCoverage=sum(not y['old_missing']and y['unpriced']for y in x)))
 w=Counter()
 for x in read(Q/'diag/edges/rows.gz'):w.update({k:v for k,v in x.items()if k!='seed'})
 write_csv('closed-paths',[dict(w)])
 write_csv('candidate-summary',agg)
 groups=[['scout'],['duel','separate','pricing','curve'],['field'],['crossL','aim'],['crossD'],['scale'],['factor','ablate']]
 details=[]
 for tags in groups:
  g=[];arms={}
  for tag in tags:
   curr=rows(tag);a=read(Q/'plans'/(tag+'.json'))
   for k in a['arms']:
    assert k not in arms;arms[k]=tag
   g.extend(curr)
  for k,tag in arms.items():
   x=[u for u in g if u['arm']==k];y=[u for u in x if u['ok']]
   perf=aggregate(y)
   b=result(g,k,draws=999)
   summary=dict(tag=tag,reference=arms['L'],arm=k,count=len(x),actual=len(y),failed=len(x)-len(y),seeds=len(set(z['seed']for z in y)),
       pairs=b['n'],ctrl=b['ctrl'],wins=b['wins'],gain=b['gain'],harm=b['harm'],deltaHP=b['hp'][0],deltaWin=b['win'][0],deltaPot=b['potions'][0])
   summary.update({i:perf.get(i)for i in 'battle branch branchwork branchsec fwd enc solve noPlan fallback empty policy gen cpu service hp roots fights choices cHead cRows dSubmitted dChange anchors'.split()})
   aggregate_table.append(summary)
  if 'aim'in tags:contrasts=[('Aim','DPB'),('Focus','Aim'),('Contest','Focus'),('Wide','Contest')]
  elif 'factor'in tags:contrasts=[('Wide','Aim192'),('Focus96','Swift'),('Wide','Focus96'),('Wide','NoReveal'),('NoReveal','NoExtra'),('Wide','NoExtra')]
  else:contrasts=[]
  for k,m in contrasts:
   z=result(g,k,ref=m,draws=4999)
   details.append(dict(contrast=tags[-1],arm=k,base=m,valid=z['n'],same=z['tape'],gain=z['gain'],loss=z['harm'],win=z['win'],hp=z['hp'],potions=z['potions']))
 write_csv('development',aggregate_table)
 write_csv('component-check',details)
 mech=[]
 for tag in ['crossL','crossD','aim']:
  o=read(Q/'mechanism'/(tag+'.gz'))
  for k in sorted(set(x['arm']for x in o)):
   for name in sorted(set(x['enc']for x in o)):
    a=[r for r in o if r['enc']==name and r['arm']==k]
    b=[r['metric1']for r in a if r['metric1']is not None]
    c=[r['metric2']for r in a if r['metric2']is not None]
    mech.append(dict(tag=tag,arm=k,enemy=name,n=len(a),wins=sum(x['won']for x in a),HP=fmean(x['hp']for x in a),n1=len(b),sum1=sum(b),
      n2=len(c),sum2=sum(c),value1=fmean(b)if b else None,value2=fmean(c)if c else None))
 write_csv('mechanisms',mech)
 print(now(),len(aggregate_table),dict(w))
if __name__=='__main__':curves()
