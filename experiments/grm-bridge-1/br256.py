"""User-authorized interim stop. The full roster is retained, without reading later cases."""
from brbase import *
from brstrict import block,launch,result,boot,replay,secondary,independent
from brsafe import recover
def run(n=7):
 from brlive import live
 cfg=lock('confirm');assert cfg['n']==1024 and lock('natural-runtime')['main']==read(U/'build.json')['binary']
 jobs=[['natural',s,a,None]for s in ids('natural')[:256]for a in ARMS]
 assert len(jobs)==1024 and lock("interim")["roster"]==sig(ids("natural")[:256])
 start=time.monotonic();seen=0
 # Mixed failures do not weaken verification of other assigned games.
 for j in range(0,len(jobs),512):
  with ProcessPoolExecutor(n,initializer=boot,initargs=('fit',))as p,ProcessPoolExecutor(2,initializer=replay,initargs=('fit',))as r:
   for i in range(j,j+512,32):
    target=block('natural',i//32);ts=time.monotonic();h=guard();a=jobs[i:i+32]
    if target.exists():
     v=read(target);assert a==v['tasks']and v['mode']=='fit'and all(fh(U/q[2])==q[3]for q in v['refs'])
     continue
    future={p.submit(launch,z):ix for ix,z in enumerate(a)if not (U/f'secondary/{z[1]}-{z[2]}.json').exists()}
    refs=[None]*len(a);readers=refs.copy()
    for f in as_completed(future):
     ix=future[f]
     try:ref=f.result()
     except RuntimeError as e:
      if 'collect.rs:'not in str(e)or 'panicked'not in str(e):raise
      continue
     refs[ix]=ref;readers[ix]=r.submit(independent,ref)
    for ix,z in enumerate(a):
     if refs[ix]is None:
      ref=secondary(z);refs[ix]=ref;readers[ix]=r.submit(independent,ref)
    mid=time.monotonic();verified=[x.result()for x in readers]
    put(target,dict(tasks=a,refs=refs,reads=verified,mode='fit',h=h,seconds=mid-ts,extra=time.monotonic()-mid))
    seen+=len(refs)
    update('natural',i+32,len(jobs),start,battles=sum(z['battles']for z in verified),new=seen)
 print('verified',len(list(result('natural'))),now())

if __name__=='__main__':
 with job():
  recover()
  for j in range(4):
   try:run(8);break
   except OSError:
    recover();guard()
  else:raise RuntimeError('persistent stream failure')
