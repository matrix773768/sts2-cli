"""Primary natural confirmation is the original Official-compatible game binary in all arms.
Technical failures may be re-proved on v2 only as supplemental evidence.
"""
from brbase import *
from brplay import result,block,produce,independent,launch,boot,replay
from brv2 import init as patched
def register():
 assert not (U/'natural').exists()
 tag('natural-runtime',dict(cut=now(),history=fh(X/'anchor-fit-2021131487.json'),order=fh(X/'combat.json'),main=read(V/'build.json')['binary'],override='The v2 public-order fix diverged on a historic prefix. For final four-arm natural comparisons use original arm-independent P2 collector in all arms. No substitution in primary. Original native planning failures receive ? bounds. v2 only for supplemental replay of a failure. Synthetic protocols stay v2. Same identities, budget and tied choices.',files=files('brstrict.py brnatural.py')))
def secondary(j):
 folder=U/'secondary';flag=folder/f'{j[1]}-{j[2]}.json'
 if not flag.exists():
  put(flag,dict(job=j,reason='original native planning failure; no primary outcome',role='sensitivity only'))
 assert read(flag)['job']==j
 with ProcessPoolExecutor(1,initializer=patched,initargs=('fit',))as p:
  return p.submit(launch,j).result()
def run(n=7):
 from brlive import live
 cfg=lock('confirm');assert cfg['n']==1024 and lock('natural-runtime')['main']==read(U/'build.json')['binary']
 jobs=[['natural',s,a,None]for s in ids('natural')for a in ARMS]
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
  if sys.argv[1]=='register':register()
  else:run(int(sys.argv[1]))
