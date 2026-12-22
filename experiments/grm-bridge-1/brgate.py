"""Bounded readiness wait; stages have independent resume identities."""
from brbase import *
def ready(condition):
 if condition=='bind':return (U/'design/fit.gz').exists()and (U/'data/spare.json').exists()
 if condition=='tensors':return all((U/k).exists()for k in ['data/fit.json','data/development.json','library/fit.gz','design/fitGrowth.json'])and all(len(list((U/'proof'/k).glob('*.gz')))==m for k,m in [('fit',2048),('fitGrowth',512)])
 raise ValueError(condition)
if __name__=='__main__':
 k=sys.argv[1];end=time.monotonic()+3600*float(sys.argv[2])
 while not ready(k):
  guard();assert time.monotonic()<end;time.sleep(10)
 lock('protocol');print('ready',k,now())
