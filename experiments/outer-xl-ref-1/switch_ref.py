"""Post-hoc decomposition on already frozen scores. No thresholds or selection."""
from refbase import *
def run():
 a=read(X/'A8192-roots.gz');b=read(X/'B-roots.gz')
 sample=[r for r in a['rows']if r['eligible']];assert [v['root']for v in sample]==b['order']
 legacy=next(n for n in b['models']if n.startswith('B-XL'))
 results=[]
 for tag in ('last','matched','dev_min'):
  for seed0 in ('s0','s1','s2','mean'):
   primary=f'R1.32768.{seed0}.{tag}'
   for model in ('R1','R2','R3'):
    challenger=f'{model}.32768.{seed0}.{tag}'
    for control in ([legacy]if model=='R1'else [legacy,primary]):
     u=np.argmax(b['models'][control],axis=1);v=np.argmax(b['models'][challenger],axis=1)
     for outcome in (1,2):
      y=np.array([r['y'+str(outcome)]for r in sample]);z=np.arange(len(sample))
      mask={'same':u==v,'take_to_skip':(u!=3)&(v==3),'skip_to_take':(u==3)&(v!=3),'change_card':(u!=v)&(v!=3)&(u!=3)}
      assert np.all(np.sum(list(mask.values()),axis=0)==1)
      for k,m in mask.items():
       d=(y[z,v]-y[z,u])[m]
       results.append(dict(target=outcome,model=challenger,control=control,transition=k,n=len(d),rescued=(d>0).sum(),lost=(d<0).sum(),delta=d.sum()))
 table(X/'tables/transitions.csv',results)
 for z in results:
  if '.mean.last'in z['model']and z['control'].startswith('R1.'):print(z['target'],z['model'],z['transition'],z['n'],z['rescued'],z['lost'],z['delta'])
if __name__=='__main__':run()
