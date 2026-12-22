"""Descriptive accounting only, on already submitted arrays."""
from common import *
def run():
 d=defaultdict(Counter);t=time.monotonic()
 for i,c in enumerate(names('main')):
  val=load(path('scores/main',c));z=load(path('pred/main',c))
  arms=z['arms'].tolist();idx=[arms.index('E'+str(i))for i in range(7)]
  counts=val['table'][:,:,2];first=val['table'][:,:,0]
  for L,arm in [('U','B'),('I','H'),('I','D')]:
   grp=val['layer']==LAYERS.index(L)
   ref=[arms.index(arm+str(j)if arm=='D'else arm)for j in range(7)]
   p=first[grp][:,idx];q=first[grp][:,ref]
   for k in K:
    win=(p<=k)&(counts[grp][:,idx]==128)
    alt=(q<=k)&(counts[grp][:,ref]==128)
    damage=alt&~win;bad=(p>0)&(p<=k)&~win
    r=z['route'][grp][:,idx,:k]
    spent=(r>=0).sum(2);f=(r==0).sum(2);h=(r==2).sum(2)
    summary=dict(n=alt.size,gain=(win&~alt).sum(),lost=damage.sum(),lost_to_false_match=(bad&damage).sum(),
      lost_no_match=(damage&~bad).sum(),lost_no_free=(damage&(f==0)).sum(),lost_no_edit=(damage&(h==0)).sum(),
      spent=spent.sum(),spent_free=f.sum(),spent_edit=h.sum(),lost_free=f[damage].sum(),lost_edit=h[damage].sum(),
      lost_baseline_rank=q[damage].sum(),lost_budget=spent[damage].sum())
    d[L,arm,k].update(summary)
  if (i+1)%16==0:progress('cost-diag',i+1,96,t,'opportunities.py')
 table('guard-losses',[dict(layer=l,reference=m,k=k,**v)for (l,m,k),v in d.items()])
if __name__=='__main__':
 codecheck('submission')
 with job('opportunities'):run()
