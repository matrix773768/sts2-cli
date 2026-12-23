"""Separate natural comparison sample for predictive diagnostics, within development."""
from boss2 import *
if __name__=='__main__':
 with job():
  a=sources()[:3584];t=time.monotonic()
  for i in range(0,len(a),128):
   p=U/f'compare/{i//128:04d}.gz'
   if not p.exists():put(p,[one(['L',r['seed'],'outer-bv-8/main/'+r['path'],r['source']])for r in a[i:i+128]])
   if i%1024==0:update('compare',i+128,len(a),t)
  update('compare',len(a),len(a),t)
